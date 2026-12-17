import asyncio
import os
from datetime import datetime, date, timedelta
from sqlalchemy.future import select
from backend.app.database import init_db_engine, get_sessionmaker, Base
from backend.app.models import (
    Workspace, User, WorkspaceMember, Meeting, Participant, Agenda,
    TranscriptFile, TranscriptSegment, SummaryVersion, Decision, ActionItem, Review, AuditEvent
)
from backend.app.auth import hash_password
from backend.app.services.transcript_parser import TranscriptParser

SAMPLE_TRANSCRIPT_TXT = """[00:00:05] Sarah Jenkins: Good morning everyone, thank you for joining our weekly sprint synchronization for the ICT Portal upgrade. Let's start with our mobile responsiveness and performance blockers.
[00:00:32] Rahul Sharma: Thanks Sarah. On the frontend, we've completed the responsive navbar and dark mode toggle. However, the dashboard data visualization components are lagging on tablet viewports.
[00:01:15] Michael Chang: From the backend API side, the endpoint latency on /api/meetings/summary was hovering around 450 milliseconds. We investigated and found missing composite indexes on transcript segments.
[00:02:00] Sarah Jenkins: That makes sense. Michael, can you implement the composite indexes on transcript_segments and deploy the migration to staging by Wednesday?
[00:02:18] Michael Chang: Yes, I will deploy the index migration to staging by Wednesday afternoon.
[00:02:40] Rahul Sharma: Also regarding the design system, the client wants our export PDF to match their corporate color scheme with custom headers and page numbering.
[00:03:10] Priya Patel: I reviewed the design specifications yesterday. The typography hierarchy looks clean. We agreed that ReportLab is our preferred engine for reliable corporate formatting.
[00:03:45] Sarah Jenkins: Excellent. Rahul, please complete the homepage redesign and align the export preview styles by Friday.
[00:04:12] Rahul Sharma: Understood. I will finish the homepage redesign and styling updates by Friday.
[00:04:35] Priya Patel: One major risk we should note: the external third-party speech-to-text API rate limit could delay batch transcription testing during peak load.
[00:05:02] Sarah Jenkins: Good catch Priya. We decided that we will implement client-side queuing and an asynchronous job worker so rate limit spikes do not drop uploads.
[00:05:30] Michael Chang: Agreed. Are we also supporting DOCX export in the initial release?
[00:05:48] Sarah Jenkins: Yes, we decided to support both PDF and DOCX export in this release. Priya to conduct QA testing on both export formats once ready.
[00:06:15] Priya Patel: I will run comprehensive QA tests on PDF and DOCX exports by Monday next week.
[00:06:40] Sarah Jenkins: Great. Does anyone have any unanswered questions before we wrap up?
[00:07:00] Michael Chang: Will the client provide their dedicated SMTP credentials for summary email notifications, or should we use our internal mail relay?
[00:07:22] Sarah Jenkins: That's unresolved for now. I'll follow up with the account manager today. Thank you everyone!"""

async def seed_database():
    print("Starting database seeding...")
    db_engine = await init_db_engine()
    async with db_engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    session_maker = get_sessionmaker()
    async with session_maker() as session:
        # Check if already seeded
        res = await session.execute(select(User).where(User.email == "admin@ict.com"))
        if res.scalars().first():
            print("Database already seeded. Skipping.")
            return

        # 1. Create Workspace
        workspace = Workspace(
            name="Infiniti Code Tech Global",
            slug="ict-global",
            description="Official corporate workspace for Infiniti Code Tech engineering and product teams.",
            settings={"retention_days": 90, "auto_ai_summary": True}
        )
        session.add(workspace)
        await session.flush()

        # 2. Create Users with 4 Roles
        users_data = [
            {
                "email": "admin@ict.com",
                "full_name": "David Miller",
                "role": "admin",
                "job_title": "Director of Engineering & Workspace Administrator",
                "department": "Executive"
            },
            {
                "email": "organizer@ict.com",
                "full_name": "Sarah Jenkins",
                "role": "organizer",
                "job_title": "Lead Product Manager & Meeting Organizer",
                "department": "Product Management"
            },
            {
                "email": "reviewer@ict.com",
                "full_name": "Priya Patel",
                "role": "reviewer",
                "job_title": "Principal QA Architect & Reviewer",
                "department": "Quality Assurance"
            },
            {
                "email": "participant@ict.com",
                "full_name": "Rahul Sharma",
                "role": "participant",
                "job_title": "Senior Frontend Engineer",
                "department": "Engineering"
            },
            {
                "email": "michael.chang@ict.com",
                "full_name": "Michael Chang",
                "role": "participant",
                "job_title": "Senior Backend Architect",
                "department": "Engineering"
            }
        ]

        created_users = {}
        for ud in users_data:
            user = User(
                email=ud["email"],
                hashed_password=hash_password("password123"),
                full_name=ud["full_name"],
                role=ud["role"],
                job_title=ud["job_title"],
                department=ud["department"],
                is_active=True
            )
            session.add(user)
            await session.flush()
            created_users[ud["email"]] = user

            # Workspace membership
            wm = WorkspaceMember(
                workspace_id=workspace.id,
                user_id=user.id,
                role=user.role
            )
            session.add(wm)

        # 3. Create Sample Meeting 1 (Completed with Approved Summary)
        today = date.today()
        meeting1 = Meeting(
            workspace_id=workspace.id,
            title="ICT Portal Sprint 14 Synchronization & Architecture Review",
            description="Weekly sync reviewing mobile responsiveness, database optimizations, export engines, and task deliverables.",
            agenda="1. Mobile responsiveness & tablet bottlenecks\n2. Backend latency and composite index migration\n3. Export PDF & DOCX engines\n4. Rate-limiting mitigations and action items",
            scheduled_date=today - timedelta(days=1),
            scheduled_time="10:00 AM",
            duration_minutes=45,
            location="Room Alpha / Google Meet",
            status="completed",
            organizer_id=created_users["organizer@ict.com"].id
        )
        session.add(meeting1)
        await session.flush()

        # Participants for Meeting 1
        for email, role in [
            ("organizer@ict.com", "organizer"),
            ("participant@ict.com", "participant"),
            ("reviewer@ict.com", "reviewer"),
            ("michael.chang@ict.com", "participant")
        ]:
            u = created_users[email]
            part = Participant(
                meeting_id=meeting1.id,
                user_id=u.id,
                name=u.full_name,
                email=u.email,
                role=role,
                attendance_status="attended"
            )
            session.add(part)

        # Agendas for Meeting 1
        agendas_list = [
            (1, "Mobile Responsiveness & Tablet Bottlenecks", 10),
            (2, "Database Query Latency & Indexing", 15),
            (3, "Export PDF & DOCX Architecture", 10),
            (4, "Action Items & Sprint Commitments", 10)
        ]
        for order, title, dur in agendas_list:
            ag = Agenda(
                meeting_id=meeting1.id,
                item_order=order,
                title=title,
                duration_minutes=dur
            )
            session.add(ag)

        # Save Sample Transcript File to Disk & DB
        upload_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), "uploads", str(meeting1.id))
        os.makedirs(upload_dir, exist_ok=True)
        txt_path = os.path.join(upload_dir, "sprint_14_sync_transcript.txt")
        with open(txt_path, "w", encoding="utf-8") as f:
            f.write(SAMPLE_TRANSCRIPT_TXT)

        tf = TranscriptFile(
            meeting_id=meeting1.id,
            file_name="sprint_14_sync_transcript.txt",
            file_path=txt_path,
            file_size=len(SAMPLE_TRANSCRIPT_TXT.encode("utf-8")),
            file_format="txt",
            raw_text=SAMPLE_TRANSCRIPT_TXT,
            status="parsed",
            uploaded_by=created_users["organizer@ict.com"].id
        )
        session.add(tf)
        await session.flush()

        # Parse and insert segments
        _, segments = TranscriptParser.parse_txt(txt_path)
        seg_records = []
        for s in segments:
            seg = TranscriptSegment(
                transcript_file_id=tf.id,
                meeting_id=meeting1.id,
                segment_order=s["segment_order"],
                speaker=s["speaker"],
                start_time=s["start_time"],
                end_time=s["end_time"],
                timestamp_str=s["timestamp_str"],
                content=s["content"]
            )
            session.add(seg)
            seg_records.append(seg)
        await session.flush()

        # Create Version 1 (Approved Summary Version)
        approved_time = datetime.utcnow()
        summary_v1 = SummaryVersion(
            meeting_id=meeting1.id,
            version_number=1,
            overview="Sprint 14 meeting focused on addressing tablet viewport latency, resolving database indexing issues, establishing report export pipelines (PDF and DOCX), and mitigating API rate limiting risks through asynchronous queuing.",
            main_purpose="Address engineering bottlenecks, finalize report export requirements, and allocate technical sprint deliverables.",
            discussion_points=[
                {
                    "topic": "Frontend Tablet Viewport Latency",
                    "details": "Rahul reported lagging data visualization components on tablet screens despite completed responsive navigation and dark mode toggle.",
                    "speaker": "Rahul Sharma",
                    "transcript_ref": "However, the dashboard data visualization components are lagging on tablet viewports."
                },
                {
                    "topic": "Backend Endpoint Latency & Database Indexing",
                    "details": "Michael identified 450ms query latency on /api/meetings/summary due to missing composite indexes on transcript segments.",
                    "speaker": "Michael Chang",
                    "transcript_ref": "missing composite indexes on transcript segments."
                },
                {
                    "topic": "Report Generation Architecture",
                    "details": "Priya and Rahul confirmed ReportLab and python-docx as preferred engines for high-fidelity corporate exports.",
                    "speaker": "Priya Patel",
                    "transcript_ref": "We agreed that ReportLab is our preferred engine for reliable corporate formatting."
                }
            ],
            unresolved_questions=[
                {
                    "question": "Will the client provide dedicated SMTP credentials for meeting summary notifications, or should the internal relay be used?",
                    "context": "Raised by Michael Chang; Sarah Jenkins to confirm with account manager.",
                    "raised_by": "Michael Chang"
                }
            ],
            risks=[
                {
                    "risk": "Third-party speech-to-text API rate limit during peak batch transcriptions",
                    "impact": "Potential dropped uploads or delayed processing",
                    "severity": "high",
                    "mitigation": "Implemented client-side queuing and an asynchronous job queue"
                }
            ],
            status="approved",
            generated_by=created_users["organizer@ict.com"].id,
            approved_by=created_users["reviewer@ict.com"].id,
            approved_at=approved_time,
            approval_notes="All action items verified against transcript evidence. Verified accurate timestamps and assigned personnel."
        )
        session.add(summary_v1)
        await session.flush()

        # Decisions for Meeting 1
        decisions_data = [
            {
                "text": "ReportLab selected as standard PDF export engine for branded corporate summaries",
                "made_by": "Priya Patel",
                "context": "Ensures pixel-perfect formatting and automatic multi-page headers/footers",
                "evidence": "We agreed that ReportLab is our preferred engine for reliable corporate formatting.",
                "timestamp": "00:03:10"
            },
            {
                "text": "Implement client-side queuing and asynchronous workers to handle rate limit spikes",
                "made_by": "Sarah Jenkins",
                "context": "Prevents data loss when third-party APIs return 429 status codes",
                "evidence": "We decided that we will implement client-side queuing and an asynchronous job worker so rate limit spikes do not drop uploads.",
                "timestamp": "00:05:02"
            },
            {
                "text": "Support both PDF and DOCX export formats in initial release",
                "made_by": "Sarah Jenkins",
                "context": "Meets client enterprise documentation requirements",
                "evidence": "Yes, we decided to support both PDF and DOCX export in this release.",
                "timestamp": "00:05:48"
            }
        ]
        for d in decisions_data:
            dec = Decision(
                summary_version_id=summary_v1.id,
                meeting_id=meeting1.id,
                decision_text=d["text"],
                made_by=d["made_by"],
                context=d["context"],
                transcript_evidence=d["evidence"],
                timestamp_str=d["timestamp"]
            )
            session.add(dec)

        # Action Items for Meeting 1
        actions_data = [
            {
                "task": "Deploy composite index migration for transcript_segments to staging",
                "description": "Add composite indexes on (meeting_id, transcript_file_id) to lower latency below 100ms.",
                "assignee_name": "Michael Chang",
                "assignee_id": created_users["michael.chang@ict.com"].id,
                "due_date": today + timedelta(days=2),
                "priority": "high",
                "status": "in_progress",
                "evidence": "Michael, can you implement the composite indexes on transcript_segments and deploy the migration to staging by Wednesday?",
                "timestamp": "00:02:00",
                "review_status": "approved"
            },
            {
                "task": "Complete homepage redesign and align export preview styles",
                "description": "Finish responsive layout updates and match export report styles with corporate guidelines.",
                "assignee_name": "Rahul Sharma",
                "assignee_id": created_users["participant@ict.com"].id,
                "due_date": today + timedelta(days=4),
                "priority": "medium",
                "status": "pending",
                "evidence": "Rahul, please complete the homepage redesign and align the export preview styles by Friday.",
                "timestamp": "00:03:45",
                "review_status": "approved"
            },
            {
                "task": "Run comprehensive QA validation tests on PDF and DOCX export formats",
                "description": "Validate table rendering, font embedding, pagination, and data consistency across both file formats.",
                "assignee_name": "Priya Patel",
                "assignee_id": created_users["reviewer@ict.com"].id,
                "due_date": today + timedelta(days=6),
                "priority": "high",
                "status": "pending",
                "evidence": "I will run comprehensive QA tests on PDF and DOCX exports by Monday next week.",
                "timestamp": "00:06:15",
                "review_status": "approved"
            }
        ]
        for a in actions_data:
            act = ActionItem(
                summary_version_id=summary_v1.id,
                meeting_id=meeting1.id,
                task=a["task"],
                description=a["description"],
                assigned_to_name=a["assignee_name"],
                assigned_to_user_id=a["assignee_id"],
                due_date=a["due_date"],
                priority=a["priority"],
                status=a["status"],
                source_evidence=a["evidence"],
                timestamp_str=a["timestamp"],
                is_ai_generated=True,
                is_human_edited=False,
                review_status=a["review_status"],
                reviewed_by=created_users["reviewer@ict.com"].id,
                reviewed_at=approved_time
            )
            session.add(act)

        # Review record
        rev = Review(
            summary_version_id=summary_v1.id,
            reviewer_id=created_users["reviewer@ict.com"].id,
            action="approved",
            comments="Verified all action items and decisions against original transcript audio log."
        )
        session.add(rev)

        # 4. Create Sample Meeting 2 (Upcoming Meeting)
        meeting2 = Meeting(
            workspace_id=workspace.id,
            title="Q4 Product Roadmap & Customer Feedback Review",
            description="Strategic review of enterprise customer feature requests, security certifications, and Q4 delivery schedule.",
            agenda="1. Customer feedback analysis\n2. SOC-2 compliance checklist\n3. Q4 engineering milestones",
            scheduled_date=today + timedelta(days=3),
            scheduled_time="02:30 PM",
            duration_minutes=60,
            location="Executive Boardroom & Virtual",
            status="scheduled",
            organizer_id=created_users["organizer@ict.com"].id
        )
        session.add(meeting2)
        await session.flush()

        part2 = Participant(
            meeting_id=meeting2.id,
            user_id=created_users["organizer@ict.com"].id,
            name="Sarah Jenkins",
            email="organizer@ict.com",
            role="organizer",
            attendance_status="attended"
        )
        session.add(part2)

        # 5. Create Sample Meeting 3 (Ready for AI Summary generation)
        meeting3 = Meeting(
            workspace_id=workspace.id,
            title="AI Pipeline & Transcript Ingestion Architecture Sync",
            description="Discussion on chunking strategies, prompt guardrails, and role-based summary approvals.",
            agenda="1. VTT and SRT subtitle parsing\n2. Prompt-injection mitigation\n3. Approval audit trail",
            scheduled_date=today,
            scheduled_time="11:00 AM",
            duration_minutes=30,
            location="Virtual Meeting",
            status="completed",
            organizer_id=created_users["organizer@ict.com"].id
        )
        session.add(meeting3)
        await session.flush()

        # Transcript for Meeting 3
        m3_transcript = """[00:00:10] David Miller: Team, welcome to the AI pipeline sync. Today our priority is finalizing the prompt guardrails and review workflow.
[00:00:45] Sarah Jenkins: We have finalized the parser to support TXT, DOCX, VTT, and SRT with exact timestamps.
[00:01:20] David Miller: Excellent. Rahul, please audit all frontend forms to ensure client-side file size and format validation is enforced before upload.
[00:01:45] Rahul Sharma: I will add client-side file size checks and format validation by tomorrow.
[00:02:15] Priya Patel: I noticed that unapproved summaries should never be exposed to participants. We agreed that only approved versions are viewable by general participants.
[00:02:50] David Miller: Agreed. We decided that role-based access control will strictly hide draft summaries from participants until reviewer sign-off."""
        
        m3_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), "uploads", str(meeting3.id))
        os.makedirs(m3_dir, exist_ok=True)
        m3_txt_path = os.path.join(m3_dir, "ai_pipeline_sync.txt")
        with open(m3_txt_path, "w", encoding="utf-8") as f:
            f.write(m3_transcript)

        tf3 = TranscriptFile(
            meeting_id=meeting3.id,
            file_name="ai_pipeline_sync.txt",
            file_path=m3_txt_path,
            file_size=len(m3_transcript.encode("utf-8")),
            file_format="txt",
            raw_text=m3_transcript,
            status="parsed",
            uploaded_by=created_users["organizer@ict.com"].id
        )
        session.add(tf3)
        await session.flush()

        _, m3_segs = TranscriptParser.parse_txt(m3_txt_path)
        for s in m3_segs:
            seg = TranscriptSegment(
                transcript_file_id=tf3.id,
                meeting_id=meeting3.id,
                segment_order=s["segment_order"],
                speaker=s["speaker"],
                start_time=s["start_time"],
                end_time=s["end_time"],
                timestamp_str=s["timestamp_str"],
                content=s["content"]
            )
            session.add(seg)

        # Audit events
        await session.flush()
        session.add(AuditEvent(
            workspace_id=workspace.id,
            user_id=created_users["organizer@ict.com"].id,
            action="meeting_created",
            resource_type="meeting",
            resource_id=meeting1.id,
            details={"title": meeting1.title}
        ))
        session.add(AuditEvent(
            workspace_id=workspace.id,
            user_id=created_users["reviewer@ict.com"].id,
            action="summary_approved",
            resource_type="summary_version",
            resource_id=summary_v1.id,
            details={"version": 1, "approved_by": "Priya Patel"}
        ))

        await session.commit()
        print("Database successfully seeded with realistic enterprise data!")

if __name__ == "__main__":
    asyncio.run(seed_database())
