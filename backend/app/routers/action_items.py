from typing import List, Optional
from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from sqlalchemy.orm import selectinload
from backend.app.database import get_db
from backend.app.models import ActionItem, Meeting, Participant, User, WorkspaceMember, SummaryVersion
from backend.app.schemas import ActionItemResponse, ActionItemCreate, ActionItemUpdate
from backend.app.dependencies import get_current_user, require_permission, get_default_workspace
from backend.app.services.audit_service import AuditService

router = APIRouter(prefix="", tags=["Action Items"])

@router.get("/meetings/{id}/action-items", response_model=List[ActionItemResponse])
async def get_meeting_action_items(
    id: str,
    status_filter: Optional[str] = Query(None, alias="status"),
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
        if not meeting.allow_participant_action_items:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Action-item access is restricted for this meeting.")
        invited_result = await db.execute(
            select(Participant).where(
                Participant.meeting_id == id,
                (Participant.user_id == current_user.id) | (Participant.email == current_user.email)
            )
        )
        if meeting.visibility != "workspace" and not invited_result.scalars().first():
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="You are not authorized to view this meeting.")

    query = select(ActionItem).where(ActionItem.meeting_id == id)
    if status_filter:
        query = query.where(ActionItem.status == status_filter)
    
    # Participant only sees their assigned action items unless organizer/admin/reviewer
    if current_user.role == "participant":
        query = query.where(
            (ActionItem.assigned_to_user_id == current_user.id) | 
            (ActionItem.assigned_to_name.ilike(current_user.full_name))
        )

    query = query.order_by(ActionItem.created_at.desc())
    res = await db.execute(query)
    items = res.scalars().all()
    return [ActionItemResponse.model_validate(i) for i in items]

@router.get("/action-items", response_model=List[ActionItemResponse])
async def list_all_action_items(
    status_filter: Optional[str] = Query(None, alias="status"),
    assigned_to_me: Optional[bool] = Query(False),
    current_user: User = Depends(get_current_user),
    workspace = Depends(get_default_workspace),
    db: AsyncSession = Depends(get_db)
):
    query = select(ActionItem).join(Meeting, Meeting.id == ActionItem.meeting_id).where(
        Meeting.workspace_id == workspace.id
    )
    if status_filter:
        query = query.where(ActionItem.status == status_filter)
    
    if current_user.role == "participant":
        query = query.where(Meeting.allow_participant_action_items.is_(True))
    if assigned_to_me or current_user.role == "participant":
        query = query.where(
            (ActionItem.assigned_to_user_id == current_user.id) | 
            (ActionItem.assigned_to_name.ilike(current_user.full_name))
        )

    query = query.order_by(ActionItem.created_at.desc())
    res = await db.execute(query)
    items = res.scalars().all()
    return [ActionItemResponse.model_validate(i) for i in items]

@router.post("/meetings/{id}/action-items", response_model=ActionItemResponse, status_code=status.HTTP_201_CREATED)
async def create_manual_action_item(
    id: str,
    req: ActionItemCreate,
    current_user: User = Depends(require_permission("manage_action_items")),
    workspace = Depends(get_default_workspace),
    db: AsyncSession = Depends(get_db)
):
    res_m = await db.execute(
        select(Meeting).where(Meeting.id == id, Meeting.workspace_id == workspace.id)
    )
    meeting = res_m.scalars().first()
    if not meeting:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Meeting not found")

    # Find latest summary version or create a dummy version reference
    res_v = await db.execute(
        select(SummaryVersion)
        .where(SummaryVersion.meeting_id == id)
        .order_by(SummaryVersion.version_number.desc())
        .limit(1)
    )
    sv = res_v.scalars().first()
    if not sv:
        # Create initial draft version
        sv = SummaryVersion(
            meeting_id=id,
            version_number=1,
            overview="Initial meeting summary draft",
            status="draft",
            generated_by=current_user.id
        )
        db.add(sv)
        await db.flush()

    item = ActionItem(
        summary_version_id=sv.id,
        meeting_id=id,
        task=req.task,
        description=req.description,
        assigned_to_name=req.assigned_to_name,
        assigned_to_user_id=req.assigned_to_user_id,
        due_date=req.due_date,
        priority=req.priority or "medium",
        status=req.status or "pending",
        source_evidence=req.source_evidence,
        timestamp_str=req.timestamp_str,
        segment_id=req.segment_id,
        is_ai_generated=False,
        is_human_edited=True,
        review_status="approved",  # Manually created by human reviewer/organizer
        reviewed_by=current_user.id,
        reviewed_at=datetime.utcnow()
    )
    db.add(item)
    await db.commit()
    await db.refresh(item)

    await AuditService.log_event(
        db=db,
        action="action_item_created",
        resource_type="action_item",
        resource_id=item.id,
        workspace_id=meeting.workspace_id,
        user_id=current_user.id,
        details={"task": item.task, "assigned_to": item.assigned_to_name}
    )

    return ActionItemResponse.model_validate(item)

@router.patch("/action-items/{id}", response_model=ActionItemResponse)
async def update_action_item(
    id: str,
    req: ActionItemUpdate,
    current_user: User = Depends(require_permission("manage_action_items", allow_participants=True)),
    workspace = Depends(get_default_workspace),
    db: AsyncSession = Depends(get_db)
):
    res = await db.execute(
        select(ActionItem)
        .join(Meeting, Meeting.id == ActionItem.meeting_id)
        .where(ActionItem.id == id, Meeting.workspace_id == workspace.id)
        .options(selectinload(ActionItem.meeting))
    )
    item = res.scalars().first()
    if not item:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Action item not found")

    # Participants can only update their own status
    if current_user.role == "participant":
        allowed_keys = {"status"}
        req_keys = set(req.model_dump(exclude_unset=True).keys())
        if not req_keys.issubset(allowed_keys):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Participants can only update the status of their assigned tasks."
            )
        if item.assigned_to_user_id != current_user.id:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="You can only update your own assigned tasks.")
        if not item.meeting.allow_participant_action_items:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Action-item access is restricted for this meeting.")

    for field, val in req.model_dump(exclude_unset=True).items():
        setattr(item, field, val)

    # If any detail was modified by reviewer/organizer/admin
    if current_user.role in ["admin", "organizer", "reviewer"]:
        item.is_human_edited = True
        if req.review_status:
            item.reviewed_by = current_user.id
            item.reviewed_at = datetime.utcnow()

    item.updated_at = datetime.utcnow()
    await db.commit()
    await db.refresh(item)

    await AuditService.log_event(
        db=db,
        action="action_item_updated",
        resource_type="action_item",
        resource_id=item.id,
        workspace_id=item.meeting.workspace_id,
        user_id=current_user.id,
        details={"updated_fields": list(req.model_dump(exclude_unset=True).keys()), "status": item.status}
    )

    return ActionItemResponse.model_validate(item)

@router.delete("/action-items/{id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_action_item(
    id: str,
    current_user: User = Depends(require_permission("manage_action_items")),
    workspace = Depends(get_default_workspace),
    db: AsyncSession = Depends(get_db)
):
    res = await db.execute(
        select(ActionItem)
        .join(Meeting, Meeting.id == ActionItem.meeting_id)
        .where(ActionItem.id == id, Meeting.workspace_id == workspace.id)
        .options(selectinload(ActionItem.meeting))
    )
    item = res.scalars().first()
    if not item:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Action item not found")

    meeting_id = item.meeting_id
    meeting_result = await db.execute(select(Meeting).where(Meeting.id == meeting_id))
    meeting = meeting_result.scalars().first()
    await db.delete(item)
    await db.commit()
    if meeting:
        await AuditService.log_event(
            db=db,
            action="action_item_deleted",
            resource_type="action_item",
            resource_id=id,
            workspace_id=meeting.workspace_id,
            user_id=current_user.id,
            details={"task": item.task}
        )
