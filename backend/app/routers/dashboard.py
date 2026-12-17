from datetime import date
from typing import List, Dict, Any
from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from sqlalchemy.orm import selectinload
from sqlalchemy import func, or_
from backend.app.database import get_db
from backend.app.models import Meeting, Participant, ActionItem, SummaryVersion, User, AuditEvent
from backend.app.schemas import DashboardStatsResponse, MeetingResponse, ActionItemResponse, SummaryVersionResponse
from backend.app.dependencies import get_current_user, get_default_workspace

router = APIRouter(prefix="/dashboard", tags=["Dashboard"])

@router.get("/stats", response_model=DashboardStatsResponse)
async def get_dashboard_stats(
    current_user: User = Depends(get_current_user),
    workspace = Depends(get_default_workspace),
    db: AsyncSession = Depends(get_db)
):
    today = date.today()
    participant_meeting_access = or_(
        Meeting.visibility == "workspace",
        Meeting.organizer_id == current_user.id,
        Meeting.participants.any(
            or_(
                Participant.user_id == current_user.id,
                func.lower(Participant.email) == current_user.email.lower()
            )
        )
    )

    # Total meetings in workspace
    meeting_query = (
        select(Meeting)
        .where(Meeting.workspace_id == workspace.id)
        .options(selectinload(Meeting.organizer))
        .order_by(Meeting.scheduled_date.desc(), Meeting.scheduled_time.desc())
    )
    if current_user.role == "participant":
        meeting_query = meeting_query.where(participant_meeting_access)
    m_all = await db.execute(meeting_query)
    all_meetings = m_all.scalars().all()

    recent_meetings = [m for m in all_meetings if m.scheduled_date <= today][:5]
    upcoming_meetings = [m for m in all_meetings if m.scheduled_date > today][:5]

    # Action items stats
    act_q = (
        select(ActionItem)
        .join(Meeting, Meeting.id == ActionItem.meeting_id)
        .where(Meeting.workspace_id == workspace.id)
    )
    if current_user.role == "participant":
        act_q = act_q.where(
            Meeting.allow_participant_action_items.is_(True),
            participant_meeting_access,
            (ActionItem.assigned_to_user_id == current_user.id) | 
            (ActionItem.assigned_to_name.ilike(current_user.full_name))
        )
    act_res = await db.execute(act_q.order_by(ActionItem.created_at.desc()))
    all_actions = act_res.scalars().all()

    pending_actions = [a for a in all_actions if a.status in ["pending", "in_progress"]]
    completed_actions = [a for a in all_actions if a.status == "completed"]

    # Recently generated summaries
    sum_q = (
        select(SummaryVersion)
        .join(Meeting, Meeting.id == SummaryVersion.meeting_id)
        .where(Meeting.workspace_id == workspace.id)
        .options(selectinload(SummaryVersion.generator), selectinload(SummaryVersion.approver))
        .order_by(SummaryVersion.created_at.desc())
        .limit(5)
    )
    if current_user.role == "participant":
        sum_q = sum_q.where(
            SummaryVersion.status == "approved",
            Meeting.allow_participant_summaries.is_(True),
            participant_meeting_access
        )

    sum_res = await db.execute(sum_q)
    recent_summaries = sum_res.scalars().all()

    # Activity Overview
    activity_events = []
    audit_query = (
        select(AuditEvent)
        .where(AuditEvent.workspace_id == workspace.id)
        .order_by(AuditEvent.created_at.desc())
        .limit(8)
    )
    if current_user.role != "admin":
        audit_query = audit_query.where(AuditEvent.user_id == current_user.id)
    aud_res = await db.execute(audit_query)
    for ev in aud_res.scalars().all():
        activity_events.append({
            "action": ev.action,
            "resource_type": ev.resource_type,
            "time": ev.created_at.strftime("%b %d, %H:%M"),
            "details": ev.details
        })

    return DashboardStatsResponse(
        total_meetings=len(all_meetings),
        recent_meetings=[MeetingResponse.model_validate(m) for m in recent_meetings],
        upcoming_meetings=[MeetingResponse.model_validate(m) for m in upcoming_meetings],
        pending_action_items=len(pending_actions),
        completed_action_items=len(completed_actions),
        action_items_list=[ActionItemResponse.model_validate(a) for a in pending_actions[:10]],
        recently_generated_summaries=[SummaryVersionResponse.model_validate(s) for s in recent_summaries],
        activity_overview=activity_events
    )
