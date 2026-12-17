from typing import List, Optional
from datetime import datetime, date
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from sqlalchemy.orm import selectinload
from backend.app.database import get_db
from backend.app.models import Meeting, Participant, Agenda, User, WorkspaceMember, TranscriptFile, SummaryVersion, ActionItem, Decision
from backend.app.schemas import (
    MeetingCreate, MeetingUpdate, MeetingResponse, MeetingDetailResponse,
    SummaryVersionDetailResponse, DecisionResponse, ActionItemResponse
)
from backend.app.dependencies import get_current_user, require_permission, require_roles, get_default_workspace
from backend.app.services.audit_service import AuditService

router = APIRouter(prefix="/meetings", tags=["Meetings"])

@router.get("", response_model=List[MeetingResponse])
async def list_meetings(
    status_filter: Optional[str] = Query(None, alias="status"),
    search: Optional[str] = None,
    current_user: User = Depends(get_current_user),
    workspace = Depends(get_default_workspace),
    db: AsyncSession = Depends(get_db)
):
    query = select(Meeting).where(Meeting.workspace_id == workspace.id).options(selectinload(Meeting.organizer))

    if status_filter:
        query = query.where(Meeting.status == status_filter)
    if search:
        query = query.where(Meeting.title.ilike(f"%{search}%"))

    # RBAC: participants only see meetings they are invited to or organized, unless admin/reviewer
    if current_user.role == "participant":
        query = query.outerjoin(Participant, Participant.meeting_id == Meeting.id).where(
            (Meeting.visibility == "workspace")
            | (Meeting.organizer_id == current_user.id)
            | (Participant.user_id == current_user.id)
            | (Participant.email == current_user.email)
        ).distinct()

    query = query.order_by(Meeting.scheduled_date.desc(), Meeting.scheduled_time.desc())
    result = await db.execute(query)
    meetings = result.scalars().all()
    return [MeetingResponse.model_validate(m) for m in meetings]

@router.post("", response_model=MeetingResponse, status_code=status.HTTP_201_CREATED)
async def create_meeting(
    req: MeetingCreate,
    current_user: User = Depends(require_roles(["admin"])),
    workspace = Depends(get_default_workspace),
    db: AsyncSession = Depends(get_db)
):
    participant_ids = list(dict.fromkeys(
        participant.user_id
        for participant in (req.participants or [])
        if participant.user_id != current_user.id
    ))
    workspace_users_result = await db.execute(
        select(User)
        .join(WorkspaceMember, WorkspaceMember.user_id == User.id)
        .where(
            WorkspaceMember.workspace_id == workspace.id,
            User.id.in_(participant_ids),
            User.is_active.is_(True)
        )
    )
    workspace_users = {user.id: user for user in workspace_users_result.scalars().all()}
    if len(workspace_users) != len(participant_ids):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Select active participants from this workspace."
        )

    meeting = Meeting(
        workspace_id=workspace.id,
        title=req.title,
        description=req.description,
        agenda=req.agenda,
        scheduled_date=req.scheduled_date,
        scheduled_time=req.scheduled_time,
        duration_minutes=req.duration_minutes,
        location=req.location or "Virtual",
        status="scheduled",
        organizer_id=current_user.id
    )
    db.add(meeting)
    await db.flush()

    # Add organizer as default participant
    organizer_participant = Participant(
        meeting_id=meeting.id,
        user_id=current_user.id,
        name=current_user.full_name,
        email=current_user.email,
        role="organizer",
        attendance_status="attended"
    )
    db.add(organizer_participant)

    # Add additional participants
    if participant_ids:
        for participant_id in participant_ids:
            participant_user = workspace_users[participant_id]
            part = Participant(
                meeting_id=meeting.id,
                user_id=participant_user.id,
                name=participant_user.full_name,
                email=participant_user.email,
                role="participant",
                attendance_status="invited"
            )
            db.add(part)

    # Add agendas if specified
    if req.agendas:
        for a in req.agendas:
            agenda_item = Agenda(
                meeting_id=meeting.id,
                item_order=a.item_order,
                title=a.title,
                description=a.description,
                duration_minutes=a.duration_minutes or 15
            )
            db.add(agenda_item)

    await db.commit()
    await db.refresh(meeting)

    await AuditService.log_event(
        db=db,
        action="meeting_created",
        resource_type="meeting",
        resource_id=meeting.id,
        workspace_id=workspace.id,
        user_id=current_user.id,
        details={"title": meeting.title, "scheduled_date": str(meeting.scheduled_date)}
    )

    # Reload with organizer
    res = await db.execute(select(Meeting).options(selectinload(Meeting.organizer)).where(Meeting.id == meeting.id))
    return MeetingResponse.model_validate(res.scalars().first())

@router.get("/{id}", response_model=MeetingDetailResponse)
async def get_meeting_details(
    id: str,
    current_user: User = Depends(get_current_user),
    workspace = Depends(get_default_workspace),
    db: AsyncSession = Depends(get_db)
):
    query = (
        select(Meeting)
        .where(Meeting.id == id, Meeting.workspace_id == workspace.id)
        .options(
            selectinload(Meeting.organizer),
            selectinload(Meeting.participants),
            selectinload(Meeting.agendas),
            selectinload(Meeting.transcript_files),
            selectinload(Meeting.summary_versions),
            selectinload(Meeting.action_items)
        )
    )
    res = await db.execute(query)
    meeting = res.scalars().first()
    if not meeting:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Meeting not found")

    # RBAC access check
    if current_user.role == "participant":
        membership_result = await db.execute(
            select(WorkspaceMember).where(
                WorkspaceMember.workspace_id == meeting.workspace_id,
                WorkspaceMember.user_id == current_user.id
            )
        )
        is_workspace_member = membership_result.scalars().first() is not None
        user_is_part = any(
            p.user_id == current_user.id or (p.email and p.email.lower() == current_user.email.lower())
            for p in meeting.participants
        )
        if not is_workspace_member or (
            meeting.visibility != "workspace"
            and not user_is_part
            and meeting.organizer_id != current_user.id
        ):
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="You are not authorized to view this meeting.")

    # Fetch latest summary version details (decisions + action items)
    current_summary = None
    if meeting.summary_versions:
        # If participant, check if there is an approved version
        approved_version = (
            next((sv for sv in meeting.summary_versions if sv.status == "approved"), None)
            if meeting.allow_participant_summaries else None
        )
        target_version = approved_version if current_user.role == "participant" else meeting.summary_versions[0]

        if target_version:
            # Load decisions and action items for target version
            dec_res = await db.execute(select(Decision).where(Decision.summary_version_id == target_version.id))
            decisions = dec_res.scalars().all()
            
            act_res = await db.execute(select(ActionItem).where(ActionItem.summary_version_id == target_version.id))
            action_items = act_res.scalars().all()

            visible_actions = action_items
            if current_user.role == "participant" and not meeting.allow_participant_action_items:
                visible_actions = []
            elif current_user.role == "participant":
                visible_actions = [
                    action for action in action_items
                    if action.assigned_to_user_id == current_user.id
                    or (action.assigned_to_name and action.assigned_to_name.lower() == current_user.full_name.lower())
                ]

            current_summary = SummaryVersionDetailResponse(
                id=target_version.id,
                meeting_id=target_version.meeting_id,
                version_number=target_version.version_number,
                overview=target_version.overview,
                main_purpose=target_version.main_purpose,
                discussion_points=target_version.discussion_points or [],
                unresolved_questions=target_version.unresolved_questions or [],
                risks=target_version.risks or [],
                status=target_version.status,
                generated_by=target_version.generated_by,
                approved_by=target_version.approved_by,
                approved_at=target_version.approved_at,
                approval_notes=target_version.approval_notes,
                created_at=target_version.created_at,
                updated_at=target_version.updated_at,
                decisions=[DecisionResponse.model_validate(d) for d in decisions],
                action_items=[ActionItemResponse.model_validate(a) for a in visible_actions]
            )

    resp = MeetingDetailResponse(
        id=meeting.id,
        workspace_id=meeting.workspace_id,
        title=meeting.title,
        description=meeting.description,
        agenda=meeting.agenda,
        scheduled_date=meeting.scheduled_date,
        scheduled_time=meeting.scheduled_time,
        duration_minutes=meeting.duration_minutes,
        location=meeting.location,
        status=meeting.status,
        organizer_id=meeting.organizer_id,
        created_at=meeting.created_at,
        updated_at=meeting.updated_at,
        organizer=meeting.organizer,
        participants=meeting.participants,
        agendas=meeting.agendas,
        transcript_files=(
            meeting.transcript_files
            if current_user.role != "participant" or meeting.allow_participant_transcripts
            else []
        ),
        summary_versions=(
            meeting.summary_versions
            if current_user.role != "participant"
            else [v for v in meeting.summary_versions if v.status == "approved"]
            if meeting.allow_participant_summaries
            else []
        ),
        current_summary=current_summary,
        action_items=[
            ActionItemResponse.model_validate(a)
            for a in meeting.action_items
            if current_user.role != "participant"
            or meeting.allow_participant_action_items
            and (
                a.assigned_to_user_id == current_user.id
                or (a.assigned_to_name and a.assigned_to_name.lower() == current_user.full_name.lower())
            )
        ]
    )
    return resp

@router.patch("/{id}", response_model=MeetingResponse)
async def update_meeting(
    id: str,
    req: MeetingUpdate,
    current_user: User = Depends(require_permission("edit_meeting")),
    workspace = Depends(get_default_workspace),
    db: AsyncSession = Depends(get_db)
):
    res = await db.execute(
        select(Meeting)
        .options(selectinload(Meeting.organizer))
        .where(Meeting.id == id, Meeting.workspace_id == workspace.id)
    )
    meeting = res.scalars().first()
    if not meeting:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Meeting not found")

    if current_user.role == "organizer" and meeting.organizer_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="You can only edit meetings you organized.")

    for field, val in req.model_dump(exclude_unset=True).items():
        setattr(meeting, field, val)

    await db.commit()
    await db.refresh(meeting)
    return MeetingResponse.model_validate(meeting)

@router.delete("/{id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_meeting(
    id: str,
    current_user: User = Depends(require_permission("delete_meeting")),
    workspace = Depends(get_default_workspace),
    db: AsyncSession = Depends(get_db)
):
    res = await db.execute(
        select(Meeting).where(Meeting.id == id, Meeting.workspace_id == workspace.id)
    )
    meeting = res.scalars().first()
    if not meeting:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Meeting not found")

    if current_user.role == "organizer" and meeting.organizer_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="You can only delete meetings you organized.")

    await db.delete(meeting)
    await db.commit()
