from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import Response
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from sqlalchemy.orm import selectinload
from backend.app.database import get_db
from backend.app.models import Meeting, Participant, SummaryVersion, Decision, ActionItem, User
from backend.app.dependencies import get_current_user, require_permission, get_default_workspace
from backend.app.services.pdf_service import PDFExportService
from backend.app.services.docx_service import DocxExportService

router = APIRouter(prefix="", tags=["Export Reports"])

async def get_approved_meeting_and_summary(
    meeting_id: str,
    current_user: User,
    workspace_id: str,
    db: AsyncSession
):
    # Fetch meeting with participants
    m_res = await db.execute(
        select(Meeting)
        .where(Meeting.id == meeting_id, Meeting.workspace_id == workspace_id)
        .options(selectinload(Meeting.participants), selectinload(Meeting.organizer))
    )
    meeting = m_res.scalars().first()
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
            if not participant_result.scalars().first():
                raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="You are not authorized to view this meeting.")

    # Fetch latest approved summary version
    s_res = await db.execute(
        select(SummaryVersion)
        .where(SummaryVersion.meeting_id == meeting_id)
        .where(SummaryVersion.status == "approved")
        .order_by(SummaryVersion.version_number.desc())
        .limit(1)
    )
    summary = s_res.scalars().first()
    if not summary:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot export report: Meeting summary has not been officially approved yet. Only approved summaries can be exported."
        )

    # Fetch decisions and action items for this summary
    d_res = await db.execute(select(Decision).where(Decision.summary_version_id == summary.id))
    decisions = d_res.scalars().all()

    a_res = await db.execute(select(ActionItem).where(ActionItem.summary_version_id == summary.id))
    action_items = a_res.scalars().all()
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

    meeting_dict = {
        "id": meeting.id,
        "title": meeting.title,
        "agenda": meeting.agenda,
        "scheduled_date": str(meeting.scheduled_date),
        "scheduled_time": meeting.scheduled_time,
        "duration_minutes": meeting.duration_minutes,
        "location": meeting.location,
        "participants": [{"name": p.name, "email": p.email} for p in meeting.participants]
    }

    summary_dict = {
        "id": summary.id,
        "version_number": summary.version_number,
        "overview": summary.overview,
        "main_purpose": summary.main_purpose,
        "discussion_points": summary.discussion_points or [],
        "unresolved_questions": summary.unresolved_questions or [],
        "risks": summary.risks or [],
        "status": summary.status,
        "approved_at": summary.approved_at,
        "approval_notes": summary.approval_notes,
        "decisions": [
            {
                "decision_text": d.decision_text,
                "made_by": d.made_by,
                "transcript_evidence": d.transcript_evidence,
                "timestamp_str": d.timestamp_str
            }
            for d in decisions
        ],
        "action_items": [
            {
                "task": a.task,
                "description": a.description,
                "assigned_to_name": a.assigned_to_name,
                "due_date": str(a.due_date) if a.due_date else None,
                "priority": a.priority,
                "status": a.status,
                "source_evidence": a.source_evidence,
                "timestamp_str": a.timestamp_str
            }
            for a in action_items
        ]
    }

    return meeting_dict, summary_dict

@router.get("/meetings/{id}/export/pdf")
async def export_pdf(
    id: str,
    current_user: User = Depends(require_permission("export_reports")),
    workspace = Depends(get_default_workspace),
    db: AsyncSession = Depends(get_db)
):
    meeting_dict, summary_dict = await get_approved_meeting_and_summary(id, current_user, workspace.id, db)
    pdf_bytes = PDFExportService.generate_meeting_report(meeting_dict, summary_dict)
    
    filename = f"ICT_Meeting_Summary_{meeting_dict['title'].replace(' ', '_')}_v{summary_dict['version_number']}.pdf"
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'}
    )

@router.get("/meetings/{id}/export/docx")
async def export_docx(
    id: str,
    current_user: User = Depends(require_permission("export_reports")),
    workspace = Depends(get_default_workspace),
    db: AsyncSession = Depends(get_db)
):
    meeting_dict, summary_dict = await get_approved_meeting_and_summary(id, current_user, workspace.id, db)
    docx_bytes = DocxExportService.generate_meeting_report(meeting_dict, summary_dict)
    
    filename = f"ICT_Meeting_Summary_{meeting_dict['title'].replace(' ', '_')}_v{summary_dict['version_number']}.docx"
    return Response(
        content=docx_bytes,
        media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'}
    )

@router.get("/meetings/{id}/export/text")
async def export_text(
    id: str,
    current_user: User = Depends(require_permission("export_reports")),
    workspace = Depends(get_default_workspace),
    db: AsyncSession = Depends(get_db)
):
    meeting_dict, summary_dict = await get_approved_meeting_and_summary(id, current_user, workspace.id, db)
    
    md_lines = [
        f"# {meeting_dict['title']}",
        f"**Date:** {meeting_dict['scheduled_date']} | **Time:** {meeting_dict['scheduled_time']} | **Status:** {summary_dict['status'].upper()} (v{summary_dict['version_number']})",
        "",
        "## Executive Overview",
        summary_dict["overview"],
        "",
        "## Key Discussion Points"
    ]
    for dp in summary_dict.get("discussion_points", []):
        spk = f" ({dp.get('speaker')})" if dp.get("speaker") else ""
        md_lines.append(f"- **{dp.get('topic')}**{spk}: {dp.get('details')}")

    md_lines.append("\n## Decisions Made")
    for d in summary_dict.get("decisions", []):
        by = f" (Agreed by: {d.get('made_by')})" if d.get('made_by') else ""
        t = f" [{d.get('timestamp_str')}]" if d.get('timestamp_str') else ""
        md_lines.append(f"- **{d.get('decision_text')}**{by}: \"{d.get('transcript_evidence')}\"{t}")

    md_lines.append("\n## Action Items")
    for a in summary_dict.get("action_items", []):
        due = f" (Due: {a.get('due_date')})" if a.get('due_date') else ""
        md_lines.append(f"- [ ] **{a.get('task')}** &rarr; {a.get('assigned_to_name') or 'Unassigned'}{due} [{a.get('priority').upper()}]")

    return {"markdown": "\n".join(md_lines)}
