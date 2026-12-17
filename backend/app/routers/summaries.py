from typing import List, Optional
from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from sqlalchemy.orm import selectinload
from backend.app.database import get_db
from backend.app.models import SummaryVersion, Meeting, Participant, User, Review, Decision, ActionItem
from backend.app.schemas import (
    SummaryVersionResponse, SummaryVersionDetailResponse, SummaryEditRequest, 
    SummaryApprovalRequest, ReviewResponse, DecisionResponse, ActionItemResponse
)
from backend.app.dependencies import get_current_user, require_permission, get_default_workspace
from backend.app.services.audit_service import AuditService

router = APIRouter(prefix="", tags=["Summaries & Approvals"])

async def authorize_summary_meeting(
    meeting_id: str,
    current_user: User,
    workspace_id: str,
    db: AsyncSession
) -> Meeting:
    result = await db.execute(
        select(Meeting).where(Meeting.id == meeting_id, Meeting.workspace_id == workspace_id)
    )
    meeting = result.scalars().first()
    if not meeting:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Meeting not found")

    if current_user.role == "participant":
        if not meeting.allow_participant_summaries:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Summary access is restricted for this meeting.")
        if meeting.visibility != "workspace":
            participant_result = await db.execute(
                select(Participant).where(
                    Participant.meeting_id == meeting.id,
                    (Participant.user_id == current_user.id) | (Participant.email == current_user.email)
                )
            )
            if not participant_result.scalars().first() and meeting.organizer_id != current_user.id:
                raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="You are not authorized to view this meeting.")
    return meeting

@router.get("/meetings/{id}/versions", response_model=List[SummaryVersionResponse])
async def get_summary_versions(
    id: str,
    current_user: User = Depends(get_current_user),
    workspace = Depends(get_default_workspace),
    db: AsyncSession = Depends(get_db)
):
    await authorize_summary_meeting(id, current_user, workspace.id, db)
    query = (
        select(SummaryVersion)
        .where(SummaryVersion.meeting_id == id)
        .options(selectinload(SummaryVersion.generator), selectinload(SummaryVersion.approver))
        .order_by(SummaryVersion.version_number.desc())
    )
    if current_user.role == "participant":
        query = query.where(SummaryVersion.status == "approved")

    res = await db.execute(query)
    versions = res.scalars().all()
    return [SummaryVersionResponse.model_validate(v) for v in versions]

@router.get("/summaries/{id}", response_model=SummaryVersionDetailResponse)
async def get_summary_by_id(
    id: str,
    current_user: User = Depends(get_current_user),
    workspace = Depends(get_default_workspace),
    db: AsyncSession = Depends(get_db)
):
    query = (
        select(SummaryVersion)
        .where(SummaryVersion.id == id)
        .options(
            selectinload(SummaryVersion.generator),
            selectinload(SummaryVersion.approver),
            selectinload(SummaryVersion.decisions),
            selectinload(SummaryVersion.action_items)
        )
    )
    res = await db.execute(query)
    sv = res.scalars().first()
    if not sv:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Summary version not found")

    meeting = await authorize_summary_meeting(sv.meeting_id, current_user, workspace.id, db)
    visible_action_items = sv.action_items
    if current_user.role == "participant":
        if sv.status != "approved":
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="This summary is still undergoing review.")
        if not meeting.allow_participant_action_items:
            visible_action_items = []
        else:
            visible_action_items = [
                action for action in sv.action_items
                if action.assigned_to_user_id == current_user.id
                or (action.assigned_to_name and action.assigned_to_name.lower() == current_user.full_name.lower())
            ]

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
        decisions=[DecisionResponse.model_validate(d) for d in sv.decisions],
        action_items=[ActionItemResponse.model_validate(a) for a in visible_action_items]
    )

@router.patch("/summaries/{id}", response_model=SummaryVersionDetailResponse)
async def edit_summary(
    id: str,
    req: SummaryEditRequest,
    current_user: User = Depends(require_permission("edit_summary")),
    workspace = Depends(get_default_workspace),
    db: AsyncSession = Depends(get_db)
):
    query = (
        select(SummaryVersion)
        .where(SummaryVersion.id == id)
        .options(
            selectinload(SummaryVersion.generator),
            selectinload(SummaryVersion.approver),
            selectinload(SummaryVersion.decisions),
            selectinload(SummaryVersion.action_items)
        )
    )
    res = await db.execute(query)
    sv = res.scalars().first()
    if not sv:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Summary version not found")
    meeting = await authorize_summary_meeting(sv.meeting_id, current_user, workspace.id, db)
    if current_user.role == "organizer" and meeting.organizer_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="You can only edit summaries for meetings you organized.")

    for field, val in req.model_dump(exclude_unset=True).items():
        setattr(sv, field, val)

    # If it was draft or rejected, move to under_review
    if sv.status == "draft":
        sv.status = "under_review"

    sv.updated_at = datetime.utcnow()
    await db.commit()
    await db.refresh(sv)
    await AuditService.log_event(
        db=db,
        action="summary_edited",
        resource_type="summary_version",
        resource_id=sv.id,
        workspace_id=meeting.workspace_id,
        user_id=current_user.id,
        details={"version_number": sv.version_number}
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
        decisions=[DecisionResponse.model_validate(d) for d in sv.decisions],
        action_items=[ActionItemResponse.model_validate(a) for a in sv.action_items]
    )

@router.post("/summaries/{id}/approve", response_model=SummaryVersionDetailResponse)
async def approve_summary(
    id: str,
    req: SummaryApprovalRequest,
    current_user: User = Depends(require_permission("approve_summary")),
    workspace = Depends(get_default_workspace),
    db: AsyncSession = Depends(get_db)
):
    query = (
        select(SummaryVersion)
        .where(SummaryVersion.id == id)
        .options(
            selectinload(SummaryVersion.decisions),
            selectinload(SummaryVersion.action_items)
        )
    )
    res = await db.execute(query)
    sv = res.scalars().first()
    if not sv:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Summary version not found")
    meeting = await authorize_summary_meeting(sv.meeting_id, current_user, workspace.id, db)

    now = datetime.utcnow()
    sv.status = "approved"
    sv.approved_by = current_user.id
    sv.approved_at = now
    sv.approval_notes = req.comments

    # Mark associated action items as approved
    for act in sv.action_items:
        if act.review_status == "pending":
            act.review_status = "approved"
            act.reviewed_by = current_user.id
            act.reviewed_at = now

    # Record review entry
    review_entry = Review(
        summary_version_id=sv.id,
        reviewer_id=current_user.id,
        action="approved",
        comments=req.comments or "Summary reviewed and officially approved."
    )
    db.add(review_entry)

    # Fetch meeting for audit event
    await db.commit()
    await db.refresh(sv)

    if meeting:
        await AuditService.log_event(
            db=db,
            action="summary_approved",
            resource_type="summary_version",
            resource_id=sv.id,
            workspace_id=meeting.workspace_id,
            user_id=current_user.id,
            details={"version_number": sv.version_number, "approver": current_user.full_name}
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
        decisions=[DecisionResponse.model_validate(d) for d in sv.decisions],
        action_items=[ActionItemResponse.model_validate(a) for a in sv.action_items]
    )

@router.post("/summaries/{id}/reject", response_model=SummaryVersionDetailResponse)
async def reject_summary(
    id: str,
    req: SummaryApprovalRequest,
    current_user: User = Depends(require_permission("approve_summary")),
    workspace = Depends(get_default_workspace),
    db: AsyncSession = Depends(get_db)
):
    query = (
        select(SummaryVersion)
        .where(SummaryVersion.id == id)
        .options(
            selectinload(SummaryVersion.decisions),
            selectinload(SummaryVersion.action_items)
        )
    )
    res = await db.execute(query)
    sv = res.scalars().first()
    if not sv:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Summary version not found")
    meeting = await authorize_summary_meeting(sv.meeting_id, current_user, workspace.id, db)

    sv.status = "rejected"
    sv.approval_notes = req.comments

    review_entry = Review(
        summary_version_id=sv.id,
        reviewer_id=current_user.id,
        action="rejected",
        comments=req.comments or "Summary rejected or revision requested."
    )
    db.add(review_entry)

    await db.commit()
    await db.refresh(sv)
    await AuditService.log_event(
        db=db,
        action="summary_rejected",
        resource_type="summary_version",
        resource_id=sv.id,
        workspace_id=meeting.workspace_id,
        user_id=current_user.id,
        details={"version_number": sv.version_number, "comments": req.comments}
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
        decisions=[DecisionResponse.model_validate(d) for d in sv.decisions],
        action_items=[ActionItemResponse.model_validate(a) for a in sv.action_items]
    )
