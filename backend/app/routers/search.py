from typing import List
from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from sqlalchemy.orm import selectinload
from sqlalchemy import func, or_
from backend.app.database import get_db
from backend.app.models import Meeting, Participant, TranscriptSegment, SummaryVersion, ActionItem, User
from backend.app.schemas import SearchResponse, SearchResultItem
from backend.app.dependencies import get_current_user, get_default_workspace

router = APIRouter(prefix="/search", tags=["Global Search"])

@router.get("", response_model=SearchResponse)
async def global_search(
    q: str = Query(..., min_length=2, description="Search query string"),
    current_user: User = Depends(get_current_user),
    workspace = Depends(get_default_workspace),
    db: AsyncSession = Depends(get_db)
):
    query_str = f"%{q.strip()}%"
    results: List[SearchResultItem] = []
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

    # 1. Search Meetings
    meeting_q = (
        select(Meeting)
        .where(Meeting.workspace_id == workspace.id)
        .where((Meeting.title.ilike(query_str)) | (Meeting.description.ilike(query_str)) | (Meeting.agenda.ilike(query_str)))
        .limit(10)
    )
    if current_user.role == "participant":
        meeting_q = meeting_q.where(participant_meeting_access)
    m_res = await db.execute(meeting_q)
    for m in m_res.scalars().all():
        results.append(SearchResultItem(
            type="meeting",
            id=m.id,
            meeting_id=m.id,
            title=f"Meeting: {m.title}",
            snippet=m.agenda or m.description or f"Scheduled for {m.scheduled_date} at {m.scheduled_time}",
            date=str(m.scheduled_date),
            metadata={"status": m.status, "duration": m.duration_minutes}
        ))

    # 2. Search Transcript Segments
    t_q = (
        select(TranscriptSegment, Meeting)
        .join(Meeting, Meeting.id == TranscriptSegment.meeting_id)
        .where(Meeting.workspace_id == workspace.id)
        .where(TranscriptSegment.content.ilike(query_str))
        .limit(10)
    )
    if current_user.role == "participant":
        t_q = t_q.where(
            Meeting.allow_participant_transcripts.is_(True),
            participant_meeting_access
        )
    t_res = await db.execute(t_q)
    for seg, m in t_res.all():
        results.append(SearchResultItem(
            type="transcript",
            id=seg.id,
            meeting_id=m.id,
            title=f"Transcript in '{m.title}' [{seg.speaker or 'Speaker'} @ {seg.timestamp_str or '00:00'}]",
            snippet=seg.content[:200],
            date=str(m.scheduled_date),
            metadata={"speaker": seg.speaker, "timestamp": seg.timestamp_str}
        ))

    # 3. Search Summaries
    s_q = (
        select(SummaryVersion, Meeting)
        .join(Meeting, Meeting.id == SummaryVersion.meeting_id)
        .where(Meeting.workspace_id == workspace.id)
        .where((SummaryVersion.overview.ilike(query_str)) | (SummaryVersion.main_purpose.ilike(query_str)))
        .limit(10)
    )
    if current_user.role == "participant":
        s_q = s_q.where(
            SummaryVersion.status == "approved",
            Meeting.allow_participant_summaries.is_(True),
            participant_meeting_access
        )

    s_res = await db.execute(s_q)
    for sv, m in s_res.all():
        results.append(SearchResultItem(
            type="summary",
            id=sv.id,
            meeting_id=m.id,
            title=f"Summary (v{sv.version_number}) in '{m.title}' [{sv.status.upper()}]",
            snippet=sv.overview[:220],
            date=str(m.scheduled_date),
            metadata={"version": sv.version_number, "status": sv.status}
        ))

    # 4. Search Action Items
    a_q = (
        select(ActionItem, Meeting)
        .join(Meeting, Meeting.id == ActionItem.meeting_id)
        .where(Meeting.workspace_id == workspace.id)
        .where((ActionItem.task.ilike(query_str)) | (ActionItem.description.ilike(query_str)) | (ActionItem.assigned_to_name.ilike(query_str)))
        .limit(10)
    )
    if current_user.role == "participant":
        a_q = a_q.where(
            Meeting.allow_participant_action_items.is_(True),
            participant_meeting_access,
            (ActionItem.assigned_to_user_id == current_user.id)
            | ActionItem.assigned_to_name.ilike(current_user.full_name)
        )
    a_res = await db.execute(a_q)
    for act, m in a_res.all():
        results.append(SearchResultItem(
            type="action_item",
            id=act.id,
            meeting_id=m.id,
            title=f"Action Item: {act.task}",
            snippet=f"Assigned to: {act.assigned_to_name or 'Unassigned'} | Due: {act.due_date or 'None'} | Status: {act.status}",
            date=str(act.due_date) if act.due_date else str(m.scheduled_date),
            metadata={"priority": act.priority, "status": act.status, "assigned_to": act.assigned_to_name}
        ))

    return SearchResponse(query=q, total_results=len(results), results=results)
