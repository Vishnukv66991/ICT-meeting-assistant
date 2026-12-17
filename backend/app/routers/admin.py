import io
import csv
import secrets
import copy
from datetime import datetime
from typing import List, Optional, Dict, Any, Literal
from fastapi import APIRouter, Depends, HTTPException, status, Query
from fastapi.responses import Response
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from sqlalchemy.orm import selectinload
from sqlalchemy import func
from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator, model_validator

from backend.app.database import get_db
from backend.app.models import User, Workspace, WorkspaceMember, Meeting, Participant, TranscriptFile, SummaryVersion, ActionItem, AuditEvent
from backend.app.schemas import UserResponse, AuditEventResponse
from backend.app.dependencies import get_current_user, require_permission, get_default_workspace
from backend.app.auth import hash_password
from backend.app.permissions import DEFAULT_ROLE_PERMISSIONS
from backend.app.services.audit_service import AuditService

router = APIRouter(prefix="/admin", tags=["Workspace Administration"])

# --- Request / Response Models ---
class AdminUserCreate(BaseModel):
    full_name: str
    email: EmailStr
    password: str = Field(min_length=8)
    role: Literal["admin", "organizer", "reviewer", "participant"] = "participant"
    department: Optional[str] = "Engineering"
    job_title: Optional[str] = "Employee"
    phone: Optional[str] = None

class AdminUserInvite(BaseModel):
    full_name: str
    email: EmailStr
    role: Literal["admin", "organizer", "reviewer", "participant"] = "participant"
    department: Optional[str] = "Engineering"

class AdminUserUpdate(BaseModel):
    full_name: Optional[str] = None
    role: Optional[Literal["admin", "organizer", "reviewer", "participant"]] = None
    department: Optional[str] = None
    job_title: Optional[str] = None
    phone: Optional[str] = None
    is_active: Optional[bool] = None

class AdminMeetingAccessUpdate(BaseModel):
    visibility: Optional[Literal["restricted", "workspace"]] = None
    allow_participant_transcripts: Optional[bool] = None
    allow_participant_summaries: Optional[bool] = None
    allow_participant_action_items: Optional[bool] = None

class AdminAddParticipantRequest(BaseModel):
    user_id: Optional[str] = None
    name: str
    email: Optional[EmailStr] = None
    role: Optional[str] = "participant"

class PermissionRole(BaseModel):
    model_config = ConfigDict(extra="forbid")

    title: str
    description: str
    permissions: Dict[str, bool]

    @field_validator("permissions")
    @classmethod
    def require_all_permissions(cls, value: Dict[str, bool]) -> Dict[str, bool]:
        required = set(DEFAULT_ROLE_PERMISSIONS["admin"]["permissions"])
        if set(value) != required:
            raise ValueError("Each role must specify every supported permission.")
        return value

class RolePermissionMatrix(BaseModel):
    model_config = ConfigDict(extra="forbid")

    admin: PermissionRole
    organizer: PermissionRole
    reviewer: PermissionRole
    participant: PermissionRole

    @model_validator(mode="after")
    def preserve_administrator_recovery(self) -> "RolePermissionMatrix":
        if not self.admin.permissions["manage_permissions"]:
            raise ValueError("Administrators must retain permission to manage workspace permissions.")
        expected_meeting_creation = {
            "admin": True,
            "organizer": False,
            "reviewer": False,
            "participant": False,
        }
        for role, expected in expected_meeting_creation.items():
            if self.model_dump()[role]["permissions"]["create_meeting"] is not expected:
                raise ValueError("Only administrators may have permission to create meetings.")
        return self

# ----------------- 1. Overview & Metrics -----------------
@router.get("/overview")
async def get_admin_overview(
    current_user: User = Depends(require_permission("view_audit_logs")),
    workspace = Depends(get_default_workspace),
    db: AsyncSession = Depends(get_db)
):
    # Total users
    u_res = await db.execute(
        select(User)
        .join(WorkspaceMember, WorkspaceMember.user_id == User.id)
        .where(WorkspaceMember.workspace_id == workspace.id)
    )
    users = u_res.scalars().all()
    total_users = len(users)
    active_users = sum(1 for u in users if u.is_active)
    inactive_users = total_users - active_users

    # Breakdown by role
    role_counts = {"admin": 0, "organizer": 0, "reviewer": 0, "participant": 0}
    for u in users:
        if u.role in role_counts:
            role_counts[u.role] += 1

    # Total meetings
    m_res = await db.execute(select(func.count(Meeting.id)).where(Meeting.workspace_id == workspace.id))
    total_meetings = m_res.scalar() or 0

    # Total transcripts
    t_res = await db.execute(
        select(func.count(TranscriptFile.id))
        .join(Meeting, Meeting.id == TranscriptFile.meeting_id)
        .where(Meeting.workspace_id == workspace.id)
    )
    total_transcripts = t_res.scalar() or 0

    # Approved summaries
    s_res = await db.execute(
        select(func.count(SummaryVersion.id))
        .join(Meeting, Meeting.id == SummaryVersion.meeting_id)
        .where(Meeting.workspace_id == workspace.id)
        .where(SummaryVersion.status == "approved")
    )
    approved_summaries = s_res.scalar() or 0

    # Total audit events
    a_res = await db.execute(
        select(func.count(AuditEvent.id)).where(AuditEvent.workspace_id == workspace.id)
    )
    total_audit_events = a_res.scalar() or 0

    return {
        "workspace_name": workspace.name,
        "total_users": total_users,
        "active_users": active_users,
        "inactive_users": inactive_users,
        "role_breakdown": role_counts,
        "total_meetings": total_meetings,
        "total_transcripts": total_transcripts,
        "approved_summaries": approved_summaries,
        "total_audit_events": total_audit_events
    }

# ----------------- 2. Manage Users -----------------
@router.get("/users")
async def list_admin_users(
    search: Optional[str] = None,
    role: Optional[str] = None,
    status: Optional[str] = None,
    current_user: User = Depends(require_permission("manage_users")),
    workspace = Depends(get_default_workspace),
    db: AsyncSession = Depends(get_db)
):
    query = (
        select(User)
        .join(WorkspaceMember, WorkspaceMember.user_id == User.id)
        .where(WorkspaceMember.workspace_id == workspace.id)
        .options(selectinload(User.organized_meetings), selectinload(User.action_items))
    )

    if search:
        s = f"%{search.strip()}%"
        query = query.where(
            (User.full_name.ilike(s)) | (User.email.ilike(s)) | (User.department.ilike(s))
        )
    if role and role != "all":
        query = query.where(User.role == role)
    if status and status != "all":
        is_act = (status.lower() == "active")
        query = query.where(User.is_active == is_act)

    query = query.order_by(User.created_at.desc())
    res = await db.execute(query)
    users = res.scalars().all()

    out = []
    for u in users:
        out.append({
            "id": u.id,
            "full_name": u.full_name,
            "email": u.email,
            "role": u.role,
            "department": u.department or "General",
            "job_title": u.job_title or "Team Member",
            "phone": u.phone,
            "is_active": u.is_active,
            "last_login_at": u.last_login_at,
            "created_at": u.created_at,
            "organized_meetings_count": len(u.organized_meetings) if u.organized_meetings else 0,
            "assigned_actions_count": len(u.action_items) if u.action_items else 0
        })
    return out

@router.post("/users", status_code=status.HTTP_201_CREATED)
async def create_user_account(
    req: AdminUserCreate,
    current_user: User = Depends(require_permission("manage_users")),
    workspace = Depends(get_default_workspace),
    db: AsyncSession = Depends(get_db)
):
    # Check if email exists
    exist = await db.execute(select(User).where(User.email == req.email.lower()))
    if exist.scalars().first():
        raise HTTPException(status_code=400, detail="A user with this email address already exists.")

    new_user = User(
        email=req.email.lower(),
        hashed_password=hash_password(req.password),
        full_name=req.full_name,
        role=req.role,
        department=req.department,
        job_title=req.job_title,
        phone=req.phone,
        is_active=True
    )
    db.add(new_user)
    await db.flush()

    member = WorkspaceMember(
        workspace_id=workspace.id,
        user_id=new_user.id,
        role=new_user.role
    )
    db.add(member)
    await db.commit()
    await db.refresh(new_user)

    await AuditService.log_event(
        db=db,
        action="user_created",
        category="user_management",
        resource_type="user",
        resource_id=new_user.id,
        workspace_id=workspace.id,
        user_id=current_user.id,
        details={"email": new_user.email, "role": new_user.role, "created_by": current_user.full_name}
    )

    return {"message": "Employee account created successfully.", "user_id": new_user.id}

@router.post("/users/invite", status_code=status.HTTP_201_CREATED)
async def invite_user(
    req: AdminUserInvite,
    current_user: User = Depends(require_permission("manage_users")),
    workspace = Depends(get_default_workspace),
    db: AsyncSession = Depends(get_db)
):
    exist = await db.execute(select(User).where(User.email == req.email.lower()))
    if exist.scalars().first():
        raise HTTPException(status_code=400, detail="A user with this email address already exists.")

    temp_password = secrets.token_urlsafe(18)
    new_user = User(
        email=req.email.lower(),
        hashed_password=hash_password(temp_password),
        full_name=req.full_name,
        role=req.role,
        department=req.department,
        job_title="Invited Employee",
        is_active=True
    )
    db.add(new_user)
    await db.flush()

    member = WorkspaceMember(
        workspace_id=workspace.id,
        user_id=new_user.id,
        role=new_user.role
    )
    db.add(member)
    await db.commit()

    await AuditService.log_event(
        db=db,
        action="user_invited",
        category="user_management",
        resource_type="user",
        resource_id=new_user.id,
        workspace_id=workspace.id,
        user_id=current_user.id,
        details={"email": new_user.email, "role": new_user.role, "invited_by": current_user.full_name}
    )

    return {
        "message": f"Invitation prepared for {req.email}. Initial credentials assigned.",
        "user_id": new_user.id,
        "temporary_password": temp_password
    }

@router.patch("/users/{id}")
async def edit_user_account(
    id: str,
    req: AdminUserUpdate,
    current_user: User = Depends(require_permission("manage_users")),
    workspace = Depends(get_default_workspace),
    db: AsyncSession = Depends(get_db)
):
    res = await db.execute(
        select(User)
        .join(WorkspaceMember, WorkspaceMember.user_id == User.id)
        .where(User.id == id, WorkspaceMember.workspace_id == workspace.id)
    )
    user = res.scalars().first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    old_role = user.role
    if id == current_user.id and req.role not in (None, "admin"):
        raise HTTPException(status_code=400, detail="Administrators cannot remove their own administrator role.")
    if id == current_user.id and req.is_active is False:
        raise HTTPException(status_code=400, detail="Administrators cannot deactivate their own account.")
    for field, val in req.model_dump(exclude_unset=True).items():
        setattr(user, field, val)

    if req.role is not None:
        membership_result = await db.execute(
            select(WorkspaceMember).where(
                WorkspaceMember.user_id == user.id,
                WorkspaceMember.workspace_id == workspace.id
            )
        )
        membership = membership_result.scalars().first()
        if membership:
            membership.role = req.role

    user.updated_at = datetime.utcnow()
    await db.commit()
    await db.refresh(user)

    await AuditService.log_event(
        db=db,
        action="user_edited",
        category="user_management",
        resource_type="user",
        resource_id=user.id,
        workspace_id=workspace.id,
        user_id=current_user.id,
        details={"updated_fields": list(req.model_dump(exclude_unset=True).keys()), "old_role": old_role, "new_role": user.role}
    )

    return {"message": "User account updated successfully."}

@router.patch("/users/{id}/status")
async def toggle_user_status(
    id: str,
    active: bool = Query(...),
    current_user: User = Depends(require_permission("manage_users")),
    workspace = Depends(get_default_workspace),
    db: AsyncSession = Depends(get_db)
):
    if id == current_user.id:
        raise HTTPException(status_code=400, detail="Administrators cannot deactivate their own account.")

    res = await db.execute(
        select(User)
        .join(WorkspaceMember, WorkspaceMember.user_id == User.id)
        .where(User.id == id, WorkspaceMember.workspace_id == workspace.id)
    )
    user = res.scalars().first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    user.is_active = active
    user.updated_at = datetime.utcnow()
    await db.commit()

    action_name = "user_activated" if active else "user_deactivated"
    await AuditService.log_event(
        db=db,
        action=action_name,
        category="user_management",
        resource_type="user",
        resource_id=user.id,
        workspace_id=workspace.id,
        user_id=current_user.id,
        details={"user_email": user.email, "is_active": active}
    )

    return {"message": f"User account has been {'activated' if active else 'deactivated'}."}

# ----------------- 3. Manage Meeting Access -----------------
@router.get("/meetings")
async def list_admin_meetings(
    current_user: User = Depends(require_permission("manage_meeting_access")),
    workspace = Depends(get_default_workspace),
    db: AsyncSession = Depends(get_db)
):
    query = (
        select(Meeting)
        .where(Meeting.workspace_id == workspace.id)
        .options(
            selectinload(Meeting.organizer),
            selectinload(Meeting.participants),
            selectinload(Meeting.summary_versions)
        )
        .order_by(Meeting.scheduled_date.desc(), Meeting.scheduled_time.desc())
    )
    res = await db.execute(query)
    meetings = res.scalars().all()

    out = []
    for m in meetings:
        approved_v = next((v for v in m.summary_versions if v.status == "approved"), None)
        out.append({
            "id": m.id,
            "title": m.title,
            "scheduled_date": str(m.scheduled_date),
            "scheduled_time": m.scheduled_time,
            "duration_minutes": m.duration_minutes,
            "location": m.location,
            "status": m.status,
            "visibility": getattr(m, "visibility", "restricted"),
            "allow_participant_transcripts": getattr(m, "allow_participant_transcripts", True),
            "allow_participant_summaries": getattr(m, "allow_participant_summaries", True),
            "allow_participant_action_items": getattr(m, "allow_participant_action_items", True),
            "allow_participant_action_items": getattr(m, "allow_participant_action_items", True),
            "organizer_name": m.organizer.full_name if m.organizer else "Unknown",
            "participants": [
                {
                    "id": p.id,
                    "user_id": p.user_id,
                    "name": p.name,
                    "email": p.email,
                    "role": p.role,
                    "attendance_status": p.attendance_status
                }
                for p in m.participants
            ],
            "approved_summary": bool(approved_v)
        })
    return out

@router.patch("/meetings/{id}/access")
async def update_meeting_access(
    id: str,
    req: AdminMeetingAccessUpdate,
    current_user: User = Depends(require_permission("manage_meeting_access")),
    workspace = Depends(get_default_workspace),
    db: AsyncSession = Depends(get_db)
):
    res = await db.execute(select(Meeting).where(Meeting.id == id, Meeting.workspace_id == workspace.id))
    meeting = res.scalars().first()
    if not meeting:
        raise HTTPException(status_code=404, detail="Meeting not found")

    for field, val in req.model_dump(exclude_unset=True).items():
        setattr(meeting, field, val)

    await db.commit()
    await db.refresh(meeting)

    await AuditService.log_event(
        db=db,
        action="meeting_access_changed",
        category="meetings",
        resource_type="meeting",
        resource_id=meeting.id,
        workspace_id=workspace.id,
        user_id=current_user.id,
        details=req.model_dump(exclude_unset=True)
    )

    return {"message": "Meeting access permissions updated successfully."}

@router.post("/meetings/{id}/participants")
async def add_meeting_participant(
    id: str,
    req: AdminAddParticipantRequest,
    current_user: User = Depends(require_permission("manage_meeting_access")),
    workspace = Depends(get_default_workspace),
    db: AsyncSession = Depends(get_db)
):
    res = await db.execute(select(Meeting).where(Meeting.id == id, Meeting.workspace_id == workspace.id))
    meeting = res.scalars().first()
    if not meeting:
        raise HTTPException(status_code=404, detail="Meeting not found")

    if req.user_id:
        member_result = await db.execute(
            select(WorkspaceMember).where(
                WorkspaceMember.user_id == req.user_id,
                WorkspaceMember.workspace_id == workspace.id
            )
        )
        if not member_result.scalars().first():
            raise HTTPException(status_code=400, detail="The selected user is not a member of this workspace.")

    part = Participant(
        meeting_id=meeting.id,
        user_id=req.user_id,
        name=req.name,
        email=req.email,
        role=req.role or "participant",
        attendance_status="invited"
    )
    db.add(part)
    await db.commit()
    await db.refresh(part)

    await AuditService.log_event(
        db=db,
        action="participant_added",
        category="meetings",
        resource_type="participant",
        resource_id=part.id,
        workspace_id=workspace.id,
        user_id=current_user.id,
        details={"meeting_title": meeting.title, "participant_name": part.name, "email": part.email}
    )

    return {"message": f"Added participant '{part.name}' to meeting.", "participant_id": part.id}

@router.delete("/meetings/{id}/participants/{participant_id}")
async def remove_meeting_participant(
    id: str,
    participant_id: str,
    current_user: User = Depends(require_permission("manage_meeting_access")),
    workspace = Depends(get_default_workspace),
    db: AsyncSession = Depends(get_db)
):
    res = await db.execute(
        select(Participant)
        .join(Meeting, Meeting.id == Participant.meeting_id)
        .where(
            Participant.id == participant_id,
            Participant.meeting_id == id,
            Meeting.workspace_id == workspace.id
        )
    )
    part = res.scalars().first()
    if not part:
        raise HTTPException(status_code=404, detail="Participant not found in this meeting")

    p_name = part.name
    await db.delete(part)
    await db.commit()

    await AuditService.log_event(
        db=db,
        action="participant_removed",
        category="meetings",
        resource_type="participant",
        resource_id=participant_id,
        workspace_id=workspace.id,
        user_id=current_user.id,
        details={"meeting_id": id, "removed_participant": p_name}
    )

    return {"message": f"Removed participant '{p_name}' from meeting."}

# ----------------- 4. Assign User Permissions & Roles -----------------
@router.get("/permissions")
async def get_permissions_matrix(
    current_user: User = Depends(require_permission("manage_permissions")),
    workspace = Depends(get_default_workspace),
    db: AsyncSession = Depends(get_db)
):
    stored = workspace.settings.get("role_permissions") if workspace.settings else None
    matrix = copy.deepcopy(stored or DEFAULT_ROLE_PERMISSIONS)
    for role, role_data in matrix.items():
        if isinstance(role_data, dict) and isinstance(role_data.get("permissions"), dict):
            role_data["permissions"]["create_meeting"] = role == "admin"
    return matrix

@router.put("/permissions")
async def update_permissions_matrix(
    matrix: RolePermissionMatrix,
    current_user: User = Depends(require_permission("manage_permissions")),
    workspace = Depends(get_default_workspace),
    db: AsyncSession = Depends(get_db)
):
    settings = dict(workspace.settings or {})
    settings["role_permissions"] = matrix.model_dump()
    workspace.settings = settings

    await db.commit()

    await AuditService.log_event(
        db=db,
        action="permissions_matrix_updated",
        category="permissions",
        resource_type="workspace",
        resource_id=workspace.id,
        workspace_id=workspace.id,
        user_id=current_user.id,
        details={"updated_roles": list(matrix.model_dump().keys())}
    )

    return {"message": "Role permissions matrix updated successfully."}

@router.patch("/users/{id}/role")
async def change_user_role(
    id: str,
    new_role: str = Query(..., pattern="^(admin|organizer|reviewer|participant)$"),
    current_user: User = Depends(require_permission("manage_permissions")),
    workspace = Depends(get_default_workspace),
    db: AsyncSession = Depends(get_db)
):
    res = await db.execute(
        select(User)
        .join(WorkspaceMember, WorkspaceMember.user_id == User.id)
        .where(User.id == id, WorkspaceMember.workspace_id == workspace.id)
    )
    user = res.scalars().first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    if id == current_user.id and new_role != "admin":
        raise HTTPException(status_code=400, detail="Administrators cannot remove their own administrator role.")

    old_role = user.role
    user.role = new_role
    user.updated_at = datetime.utcnow()

    # Update membership as well
    wm_res = await db.execute(
        select(WorkspaceMember).where(WorkspaceMember.user_id == id).where(WorkspaceMember.workspace_id == workspace.id)
    )
    wm = wm_res.scalars().first()
    if wm:
        wm.role = new_role

    await db.commit()

    await AuditService.log_event(
        db=db,
        action="role_changed",
        category="permissions",
        resource_type="user",
        resource_id=user.id,
        workspace_id=workspace.id,
        user_id=current_user.id,
        details={"user_email": user.email, "old_role": old_role, "new_role": new_role}
    )

    return {"message": f"Updated role for {user.full_name} from {old_role} to {new_role}."}

# ----------------- 5. Workspace Activity Logs -----------------
@router.get("/activity-logs")
async def get_activity_logs(
    category: Optional[str] = None,
    user_id: Optional[str] = None,
    search: Optional[str] = None,
    limit: int = Query(50, le=200),
    offset: int = 0,
    current_user: User = Depends(require_permission("view_audit_logs")),
    workspace = Depends(get_default_workspace),
    db: AsyncSession = Depends(get_db)
):
    query = (
        select(AuditEvent)
        .where(AuditEvent.workspace_id == workspace.id)
        .options(selectinload(AuditEvent.user))
    )

    if category and category != "all":
        query = query.where(AuditEvent.category == category)
    if user_id and user_id != "all":
        query = query.where(AuditEvent.user_id == user_id)
    if search:
        s = f"%{search.strip()}%"
        query = query.where(
            (AuditEvent.action.ilike(s)) | (AuditEvent.resource_type.ilike(s))
        )

    query = query.order_by(AuditEvent.created_at.desc()).offset(offset).limit(limit)
    res = await db.execute(query)
    logs = res.scalars().all()

    out = []
    for l in logs:
        out.append({
            "id": l.id,
            "action": l.action,
            "category": l.category or "general",
            "resource_type": l.resource_type,
            "resource_id": l.resource_id,
            "user_name": l.user.full_name if l.user else "System",
            "user_email": l.user.email if l.user else None,
            "details": l.details,
            "ip_address": l.ip_address,
            "created_at": l.created_at.strftime("%Y-%m-%d %H:%M:%S")
        })
    return out

@router.get("/activity-logs/export")
async def export_activity_logs(
    format: str = Query("csv", pattern="^(csv|json)$"),
    current_user: User = Depends(require_permission("view_audit_logs")),
    workspace = Depends(get_default_workspace),
    db: AsyncSession = Depends(get_db)
):
    query = (
        select(AuditEvent)
        .where(AuditEvent.workspace_id == workspace.id)
        .options(selectinload(AuditEvent.user))
        .order_by(AuditEvent.created_at.desc())
        .limit(500)
    )
    res = await db.execute(query)
    logs = res.scalars().all()

    if format == "csv":
        output = io.StringIO()
        writer = csv.writer(output)
        writer.writerow(["Timestamp (UTC)", "Actor", "Email", "Action", "Category", "Resource Type", "Resource ID", "Details"])
        for l in logs:
            writer.writerow([
                l.created_at.strftime("%Y-%m-%d %H:%M:%S"),
                l.user.full_name if l.user else "System",
                l.user.email if l.user else "",
                l.action,
                l.category or "general",
                l.resource_type,
                l.resource_id or "",
                str(l.details)
            ])
        output.seek(0)
        return Response(
            content=output.getvalue(),
            media_type="text/csv",
            headers={"Content-Disposition": 'attachment; filename="ICT_Workspace_Audit_Log.csv"'}
        )
    else:
        out = [
            {
                "timestamp": l.created_at.strftime("%Y-%m-%d %H:%M:%S"),
                "actor": l.user.full_name if l.user else "System",
                "email": l.user.email if l.user else None,
                "action": l.action,
                "category": l.category or "general",
                "resource_type": l.resource_type,
                "details": l.details
            }
            for l in logs
        ]
        return out
