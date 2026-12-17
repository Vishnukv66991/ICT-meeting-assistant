import uuid
from datetime import datetime
from sqlalchemy import (
    Column, String, Text, Boolean, Integer, Date, Time, DateTime, 
    ForeignKey, UniqueConstraint, JSON
)
from sqlalchemy.orm import relationship
from backend.app.database import Base

def generate_uuid() -> str:
    return str(uuid.uuid4())

class Workspace(Base):
    __tablename__ = "workspaces"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    name = Column(String(255), nullable=False)
    slug = Column(String(255), unique=True, nullable=False, index=True)
    description = Column(Text, nullable=True)
    settings = Column(JSON, default=dict)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    members = relationship("WorkspaceMember", back_populates="workspace", cascade="all, delete-orphan")
    meetings = relationship("Meeting", back_populates="workspace", cascade="all, delete-orphan")
    audit_events = relationship("AuditEvent", back_populates="workspace")


class User(Base):
    __tablename__ = "users"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    email = Column(String(255), unique=True, nullable=False, index=True)
    hashed_password = Column(String(255), nullable=False)
    full_name = Column(String(255), nullable=False)
    avatar_url = Column(String(500), nullable=True)
    role = Column(String(50), nullable=False, default="participant")  # admin, organizer, participant, reviewer
    job_title = Column(String(255), nullable=True)
    department = Column(String(255), nullable=True)
    phone = Column(String(50), nullable=True)
    is_active = Column(Boolean, default=True, nullable=False)
    last_login_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    memberships = relationship("WorkspaceMember", back_populates="user", cascade="all, delete-orphan")
    organized_meetings = relationship("Meeting", back_populates="organizer")
    action_items = relationship("ActionItem", foreign_keys="ActionItem.assigned_to_user_id", back_populates="assigned_to_user")


class WorkspaceMember(Base):
    __tablename__ = "workspace_members"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    workspace_id = Column(String(36), ForeignKey("workspaces.id", ondelete="CASCADE"), nullable=False)
    user_id = Column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    role = Column(String(50), nullable=False, default="participant")  # admin, organizer, participant, reviewer
    joined_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    workspace = relationship("Workspace", back_populates="members")
    user = relationship("User", back_populates="memberships")

    __table_args__ = (UniqueConstraint("workspace_id", "user_id", name="uq_workspace_user"),)


class Meeting(Base):
    __tablename__ = "meetings"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    workspace_id = Column(String(36), ForeignKey("workspaces.id", ondelete="CASCADE"), nullable=False, index=True)
    title = Column(String(255), nullable=False)
    description = Column(Text, nullable=True)
    agenda = Column(Text, nullable=True)
    scheduled_date = Column(Date, nullable=False, index=True)
    scheduled_time = Column(String(20), nullable=False)
    duration_minutes = Column(Integer, default=60, nullable=False)
    location = Column(String(255), default="Virtual")
    status = Column(String(50), default="scheduled", nullable=False, index=True)  # scheduled, in_progress, completed, cancelled
    visibility = Column(String(50), default="restricted", nullable=False)  # restricted (invited only), workspace (all members)
    allow_participant_transcripts = Column(Boolean, default=True, nullable=False)
    allow_participant_summaries = Column(Boolean, default=True, nullable=False)
    allow_participant_action_items = Column(Boolean, default=True, nullable=False)
    organizer_id = Column(String(36), ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    workspace = relationship("Workspace", back_populates="meetings")
    organizer = relationship("User", back_populates="organized_meetings", lazy="selectin")
    participants = relationship("Participant", back_populates="meeting", cascade="all, delete-orphan", lazy="selectin")
    agendas = relationship("Agenda", back_populates="meeting", cascade="all, delete-orphan", lazy="selectin")
    transcript_files = relationship("TranscriptFile", back_populates="meeting", cascade="all, delete-orphan", lazy="selectin")
    transcript_segments = relationship("TranscriptSegment", back_populates="meeting", cascade="all, delete-orphan", lazy="selectin")
    summary_versions = relationship("SummaryVersion", back_populates="meeting", cascade="all, delete-orphan", order_by="desc(SummaryVersion.version_number)", lazy="selectin")
    action_items = relationship("ActionItem", back_populates="meeting", cascade="all, delete-orphan", lazy="selectin")
    decisions = relationship("Decision", back_populates="meeting", cascade="all, delete-orphan", lazy="selectin")


class Participant(Base):
    __tablename__ = "participants"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    meeting_id = Column(String(36), ForeignKey("meetings.id", ondelete="CASCADE"), nullable=False, index=True)
    user_id = Column(String(36), ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    name = Column(String(255), nullable=False)
    email = Column(String(255), nullable=True)
    role = Column(String(50), default="participant")
    attendance_status = Column(String(50), default="invited")  # invited, attended, absent

    meeting = relationship("Meeting", back_populates="participants")
    user = relationship("User")


class Agenda(Base):
    __tablename__ = "agendas"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    meeting_id = Column(String(36), ForeignKey("meetings.id", ondelete="CASCADE"), nullable=False, index=True)
    item_order = Column(Integer, nullable=False)
    title = Column(String(255), nullable=False)
    description = Column(Text, nullable=True)
    duration_minutes = Column(Integer, default=15)

    meeting = relationship("Meeting", back_populates="agendas")


class TranscriptFile(Base):
    __tablename__ = "transcript_files"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    meeting_id = Column(String(36), ForeignKey("meetings.id", ondelete="CASCADE"), nullable=False, index=True)
    file_name = Column(String(255), nullable=False)
    file_path = Column(String(500), nullable=False)
    file_size = Column(Integer, nullable=False)
    file_format = Column(String(20), nullable=False)  # txt, docx, vtt, srt
    raw_text = Column(Text, nullable=False)
    status = Column(String(50), default="parsed", nullable=False)  # uploaded, parsed, error
    uploaded_by = Column(String(36), ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    uploaded_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    meeting = relationship("Meeting", back_populates="transcript_files")
    segments = relationship("TranscriptSegment", back_populates="transcript_file", cascade="all, delete-orphan", order_by="TranscriptSegment.segment_order")


class TranscriptSegment(Base):
    __tablename__ = "transcript_segments"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    transcript_file_id = Column(String(36), ForeignKey("transcript_files.id", ondelete="CASCADE"), nullable=False, index=True)
    meeting_id = Column(String(36), ForeignKey("meetings.id", ondelete="CASCADE"), nullable=False, index=True)
    segment_order = Column(Integer, nullable=False)
    speaker = Column(String(255), nullable=True)
    start_time = Column(String(20), nullable=True)
    end_time = Column(String(20), nullable=True)
    timestamp_str = Column(String(50), nullable=True)
    content = Column(Text, nullable=False)

    transcript_file = relationship("TranscriptFile", back_populates="segments")
    meeting = relationship("Meeting", back_populates="transcript_segments")


class SummaryVersion(Base):
    __tablename__ = "summary_versions"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    meeting_id = Column(String(36), ForeignKey("meetings.id", ondelete="CASCADE"), nullable=False, index=True)
    version_number = Column(Integer, default=1, nullable=False)
    overview = Column(Text, nullable=False)
    main_purpose = Column(Text, nullable=True)
    discussion_points = Column(JSON, default=list)  # list of { topic, details, speaker, transcript_ref }
    unresolved_questions = Column(JSON, default=list)  # list of { question, context, raised_by }
    risks = Column(JSON, default=list)  # list of { risk, impact, severity, mitigation }
    status = Column(String(50), default="draft", nullable=False)  # draft, under_review, approved, rejected
    generated_by = Column(String(36), ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    approved_by = Column(String(36), ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    approved_at = Column(DateTime, nullable=True)
    approval_notes = Column(Text, nullable=True)
    raw_ai_response = Column(JSON, default=dict)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    meeting = relationship("Meeting", back_populates="summary_versions")
    generator = relationship("User", foreign_keys=[generated_by], lazy="selectin")
    approver = relationship("User", foreign_keys=[approved_by], lazy="selectin")
    decisions = relationship("Decision", back_populates="summary_version", cascade="all, delete-orphan", lazy="selectin")
    action_items = relationship("ActionItem", back_populates="summary_version", cascade="all, delete-orphan", lazy="selectin")
    reviews = relationship("Review", back_populates="summary_version", cascade="all, delete-orphan", lazy="selectin")

    __table_args__ = (UniqueConstraint("meeting_id", "version_number", name="uq_meeting_version"),)


class Decision(Base):
    __tablename__ = "decisions"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    summary_version_id = Column(String(36), ForeignKey("summary_versions.id", ondelete="CASCADE"), nullable=False, index=True)
    meeting_id = Column(String(36), ForeignKey("meetings.id", ondelete="CASCADE"), nullable=False, index=True)
    decision_text = Column(Text, nullable=False)
    made_by = Column(String(255), nullable=True)
    context = Column(Text, nullable=True)
    transcript_evidence = Column(Text, nullable=True)
    timestamp_str = Column(String(50), nullable=True)
    segment_id = Column(String(36), ForeignKey("transcript_segments.id", ondelete="SET NULL"), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    summary_version = relationship("SummaryVersion", back_populates="decisions")
    meeting = relationship("Meeting", back_populates="decisions")
    segment = relationship("TranscriptSegment")


class ActionItem(Base):
    __tablename__ = "action_items"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    summary_version_id = Column(String(36), ForeignKey("summary_versions.id", ondelete="CASCADE"), nullable=False, index=True)
    meeting_id = Column(String(36), ForeignKey("meetings.id", ondelete="CASCADE"), nullable=False, index=True)
    task = Column(String(500), nullable=False)
    description = Column(Text, nullable=True)
    assigned_to_name = Column(String(255), nullable=True)
    assigned_to_user_id = Column(String(36), ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    due_date = Column(Date, nullable=True)
    priority = Column(String(20), default="medium", nullable=False)  # low, medium, high, urgent
    status = Column(String(50), default="pending", nullable=False, index=True)  # pending, in_progress, completed
    source_evidence = Column(Text, nullable=True)
    timestamp_str = Column(String(50), nullable=True)
    segment_id = Column(String(36), ForeignKey("transcript_segments.id", ondelete="SET NULL"), nullable=True)
    is_ai_generated = Column(Boolean, default=True, nullable=False)
    is_human_edited = Column(Boolean, default=False, nullable=False)
    review_status = Column(String(50), default="pending", nullable=False)  # pending, approved, rejected
    reviewed_by = Column(String(36), ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    reviewed_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    summary_version = relationship("SummaryVersion", back_populates="action_items")
    meeting = relationship("Meeting", back_populates="action_items")
    assigned_to_user = relationship("User", foreign_keys=[assigned_to_user_id], back_populates="action_items")
    segment = relationship("TranscriptSegment")


class Review(Base):
    __tablename__ = "reviews"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    summary_version_id = Column(String(36), ForeignKey("summary_versions.id", ondelete="CASCADE"), nullable=False, index=True)
    reviewer_id = Column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    action = Column(String(50), nullable=False)  # approved, rejected, changes_requested
    comments = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    summary_version = relationship("SummaryVersion", back_populates="reviews")
    reviewer = relationship("User")


class AuditEvent(Base):
    __tablename__ = "audit_events"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    workspace_id = Column(String(36), ForeignKey("workspaces.id", ondelete="SET NULL"), nullable=True, index=True)
    user_id = Column(String(36), ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    action = Column(String(100), nullable=False)
    category = Column(String(50), default="general", nullable=False, index=True)
    resource_type = Column(String(100), nullable=False)
    resource_id = Column(String(100), nullable=True)
    details = Column(JSON, default=dict)
    ip_address = Column(String(50), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    workspace = relationship("Workspace", back_populates="audit_events", lazy="selectin")
    user = relationship("User", lazy="selectin")
