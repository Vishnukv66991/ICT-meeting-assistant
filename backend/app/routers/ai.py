from datetime import datetime
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from sqlalchemy.orm import selectinload
from backend.app.database import get_db
from backend.app.models import Meeting, Participant, TranscriptFile, TranscriptSegment, SummaryVersion, Decision, ActionItem, User
from backend.app.schemas import GenerateSummaryRequest, SummaryVersionDetailResponse, DecisionResponse, ActionItemResponse
from backend.app.dependencies import get_current_user, require_permission, get_default_workspace
from backend.app.services.ai_service import AIService
from backend.app.services.audit_service import AuditService

router = APIRouter(prefix="", tags=["AI Summary"])

@router.post("/meetings/{id}/generate", response_model=SummaryVersionDetailResponse, status_code=status.HTTP_201_CREATED)
async def generate_meeting_summary(
    id: str,
    req: GenerateSummaryRequest = GenerateSummaryRequest(),
    current_user: User = Depends(require_permission("generate_ai_summary")),
    workspace = Depends(get_default_workspace),
    db: AsyncSession = Depends(get_db)
):
    # Retrieve meeting
    res_m = await db.execute(
        select(Meeting).where(Meeting.id == id, Meeting.workspace_id == workspace.id)
    )
    meeting = res_m.scalars().first()
    if not meeting:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Meeting not found")
    if current_user.role == "organizer" and meeting.organizer_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="You can only generate summaries for meetings you organized.")

    # Retrieve transcript
    t_query = select(TranscriptFile).where(TranscriptFile.meeting_id == id).options(selectinload(TranscriptFile.segments))
    if req.transcript_file_id:
        t_query = t_query.where(TranscriptFile.id == req.transcript_file_id)
    t_query = t_query.order_by(TranscriptFile.uploaded_at.desc())

    t_res = await db.execute(t_query)
    transcript_file = t_res.scalars().first()

    if not transcript_file:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No transcript found for this meeting. Please upload a transcript first."
        )

    segments_list = [
        {
            "id": s.id,
            "segment_order": s.segment_order,
            "speaker": s.speaker,
            "start_time": s.start_time,
            "end_time": s.end_time,
            "timestamp_str": s.timestamp_str,
            "content": s.content
        }
        for s in transcript_file.segments
    ]

    # Generate structured AI output
    try:
        ai_data = await AIService.generate_summary(
            transcript_text=transcript_file.raw_text,
            segments=segments_list,
            custom_instructions=req.custom_instructions
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"AI generation encountered an unexpected error: {str(e)}"
        )

    # Compute next version number to preserve historical versions
    v_res = await db.execute(
        select(SummaryVersion.version_number)
        .where(SummaryVersion.meeting_id == id)
        .order_by(SummaryVersion.version_number.desc())
        .limit(1)
    )
    last_v = v_res.scalars().first()
    next_v = (last_v + 1) if last_v else 1

    summary_version = SummaryVersion(
        meeting_id=id,
        version_number=next_v,
        overview=ai_data.get("overview", "Meeting overview"),
        main_purpose=ai_data.get("main_purpose"),
        discussion_points=ai_data.get("discussion_points", []),
        unresolved_questions=ai_data.get("unresolved_questions", []),
        risks=ai_data.get("risks", []),
        status="draft",
        generated_by=current_user.id,
        raw_ai_response=ai_data
    )
    db.add(summary_version)
    await db.flush()

    # Link transcript segment IDs if matching
    seg_by_time = {s["timestamp_str"]: s["id"] for s in segments_list if s.get("timestamp_str")}

    # Create Decision records
    created_decisions = []
    for d in ai_data.get("decisions", []):
        t_str = d.get("timestamp_str")
        matched_seg_id = d.get("segment_id") or seg_by_time.get(t_str)
        dec = Decision(
            summary_version_id=summary_version.id,
            meeting_id=id,
            decision_text=d.get("decision_text", ""),
            made_by=d.get("made_by"),
            context=d.get("context"),
            transcript_evidence=d.get("transcript_evidence"),
            timestamp_str=t_str,
            segment_id=matched_seg_id
        )
        db.add(dec)
        created_decisions.append(dec)

    # Create ActionItem records
    created_actions = []
    for a in ai_data.get("action_items", []):
        t_str = a.get("timestamp_str")
        matched_seg_id = a.get("segment_id") or seg_by_time.get(t_str)
        
        # Parse due date if possible
        due_date_val = None
        raw_due = a.get("due_date")
        if raw_due:
            try:
                # Try YYYY-MM-DD
                due_date_val = datetime.strptime(raw_due[:10], "%Y-%m-%d").date()
            except Exception:
                due_date_val = None

        act = ActionItem(
            summary_version_id=summary_version.id,
            meeting_id=id,
            task=a.get("task", "Action item"),
            description=a.get("description"),
            assigned_to_name=a.get("assigned_to_name"),
            due_date=due_date_val,
            priority=a.get("priority", "medium").lower(),
            status="pending",
            source_evidence=a.get("source_evidence"),
            timestamp_str=t_str,
            segment_id=matched_seg_id,
            is_ai_generated=True,
            is_human_edited=False,
            review_status="pending"
        )
        db.add(act)
        created_actions.append(act)

    await db.commit()
    await db.refresh(summary_version)

    await AuditService.log_event(
        db=db,
        action="ai_summary_generated",
        resource_type="summary_version",
        resource_id=summary_version.id,
        workspace_id=meeting.workspace_id,
        user_id=current_user.id,
        details={"version_number": next_v, "decisions_count": len(created_decisions), "actions_count": len(created_actions)}
    )

    return SummaryVersionDetailResponse(
        id=summary_version.id,
        meeting_id=summary_version.meeting_id,
        version_number=summary_version.version_number,
        overview=summary_version.overview,
        main_purpose=summary_version.main_purpose,
        discussion_points=summary_version.discussion_points or [],
        unresolved_questions=summary_version.unresolved_questions or [],
        risks=summary_version.risks or [],
        status=summary_version.status,
        generated_by=summary_version.generated_by,
        approved_by=summary_version.approved_by,
        approved_at=summary_version.approved_at,
        approval_notes=summary_version.approval_notes,
        created_at=summary_version.created_at,
        updated_at=summary_version.updated_at,
        decisions=[DecisionResponse.model_validate(d) for d in created_decisions],
        action_items=[ActionItemResponse.model_validate(a) for a in created_actions]
    )

@router.get("/meetings/{id}/summary", response_model=Optional[SummaryVersionDetailResponse])
async def get_meeting_summary(
    id: str,
    version: Optional[int] = None,
    current_user: User = Depends(get_current_user),
    workspace = Depends(get_default_workspace),
    db: AsyncSession = Depends(get_db)
):
    meeting_result = await db.execute(
        select(Meeting).where(Meeting.id == id, Meeting.workspace_id == workspace.id)
    )
    meeting = meeting_result.scalars().first()
    if not meeting:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Meeting not found")
    if current_user.role == "participant":
        if not meeting.allow_participant_summaries:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Summary access is restricted for this meeting.")
        if meeting.visibility != "workspace":
            participant_result = await db.execute(
                select(Participant).where(
                    Participant.meeting_id == id,
                    (Participant.user_id == current_user.id) | (Participant.email == current_user.email)
                )
            )
            if not participant_result.scalars().first() and meeting.organizer_id != current_user.id:
                raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="You are not authorized to view this meeting.")

    query = select(SummaryVersion).where(SummaryVersion.meeting_id == id)
    if current_user.role == "participant":
        query = query.where(SummaryVersion.status == "approved")
    if version:
        query = query.where(SummaryVersion.version_number == version)
    else:
        query = query.order_by(SummaryVersion.version_number.desc())

    res = await db.execute(query.limit(1))
    sv = res.scalars().first()
    if not sv:
        return None

    dec_res = await db.execute(select(Decision).where(Decision.summary_version_id == sv.id))
    decisions = dec_res.scalars().all()

    act_res = await db.execute(select(ActionItem).where(ActionItem.summary_version_id == sv.id))
    action_items = act_res.scalars().all()
    if current_user.role == "participant":
        action_items = (
            [
                action for action in action_items
                if action.assigned_to_user_id == current_user.id
                or (action.assigned_to_name and action.assigned_to_name.lower() == current_user.full_name.lower())
            ]
            if meeting.allow_participant_action_items
            else []
        )

    return SummaryVersionDetailResponse(
        id=sv.id,
        meeting_id=sv.meeting_id,
        version_number=sv.version_number,
        overview=sv.overview,
        main_purpose=sv.main_purpose,
        discussion_points=sv.discussion_points or [],
        unresolved_questions=sv.unresolved_questions or [],
        risks=sv.risks or [],
        status=sv.status,
        generated_by=sv.generated_by,
        approved_by=sv.approved_by,
        approved_at=sv.approved_at,
        approval_notes=sv.approval_notes,
        created_at=sv.created_at,
        updated_at=sv.updated_at,
        decisions=[DecisionResponse.model_validate(d) for d in decisions],
        action_items=[ActionItemResponse.model_validate(a) for a in action_items]
    )
