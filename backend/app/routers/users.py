from typing import List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from sqlalchemy.orm import selectinload
from backend.app.database import get_db
from backend.app.models import User, Workspace, WorkspaceMember, AuditEvent
from backend.app.schemas import UserResponse, UserUpdate, WorkspaceMemberResponse, AuditEventResponse
from backend.app.dependencies import get_current_user, require_permission, get_default_workspace
from backend.app.permissions import has_permission
from backend.app.services.audit_service import AuditService

router = APIRouter(prefix="", tags=["Users & Workspace"])

@router.get("/users", response_model=List[UserResponse])
async def list_workspace_users(
    current_user: User = Depends(get_current_user),
    workspace = Depends(get_default_workspace),
    db: AsyncSession = Depends(get_db)
):
    query = (
        select(User)
        .join(WorkspaceMember, WorkspaceMember.user_id == User.id)
        .where(WorkspaceMember.workspace_id == workspace.id)
        .order_by(User.full_name)
    )
    res = await db.execute(query)
    users = res.scalars().all()
    return [UserResponse.model_validate(u) for u in users]

@router.patch("/users/{id}", response_model=UserResponse)
async def update_user(
    id: str,
    req: UserUpdate,
    current_user: User = Depends(get_current_user),
    workspace = Depends(get_default_workspace),
    db: AsyncSession = Depends(get_db)
):
    if current_user.id != id and (
        current_user.role != "admin"
        or not has_permission(current_user.role, workspace.settings or {}, "manage_users")
    ):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Permission denied")

    if req.role is not None and (
        current_user.role != "admin"
        or not has_permission(current_user.role, workspace.settings or {}, "manage_permissions")
    ):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Only authorized administrators can change user roles.")
    if current_user.id == id and req.is_active is False:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="You cannot deactivate your own account.")

    res = await db.execute(
        select(User)
        .join(WorkspaceMember, WorkspaceMember.user_id == User.id)
        .where(User.id == id, WorkspaceMember.workspace_id == workspace.id)
    )
    user = res.scalars().first()
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")

    updates = req.model_dump(exclude_unset=True)
    for field, val in updates.items():
        setattr(user, field, val)

    if req.role is not None:
        membership_result = await db.execute(
            select(WorkspaceMember).where(
                WorkspaceMember.workspace_id == workspace.id,
                WorkspaceMember.user_id == user.id
            )
        )
        membership = membership_result.scalars().first()
        if membership:
            membership.role = req.role

    await db.commit()
    await db.refresh(user)
    await AuditService.log_event(
        db=db,
        action="user_edited",
        resource_type="user",
        resource_id=user.id,
        workspace_id=workspace.id,
        user_id=current_user.id,
        details={"updated_fields": list(updates.keys())}
    )
    return UserResponse.model_validate(user)

@router.get("/workspaces/audit-logs", response_model=List[AuditEventResponse])
async def get_audit_logs(
    current_user: User = Depends(require_permission("view_audit_logs")),
    workspace = Depends(get_default_workspace),
    db: AsyncSession = Depends(get_db)
):
    query = (
        select(AuditEvent)
        .where(AuditEvent.workspace_id == workspace.id)
        .options(selectinload(AuditEvent.user))
        .order_by(AuditEvent.created_at.desc())
        .limit(50)
    )
    res = await db.execute(query)
    logs = res.scalars().all()
    return [AuditEventResponse.model_validate(l) for l in logs]
