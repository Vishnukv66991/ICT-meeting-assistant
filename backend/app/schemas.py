from typing import List, Optional, Any, Dict, Literal
from datetime import datetime, date, time
from pydantic import BaseModel, EmailStr, Field

# ----------------- Auth & User -----------------
class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: "UserResponse"

class LoginRequest(BaseModel):
    email: EmailStr
    password: str

class RegisterRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8)
    full_name: str
    job_title: Optional[str] = None
    department: Optional[str] = None
    workspace_name: Optional[str] = "Default Workspace"

class ForgotPasswordRequest(BaseModel):
    email: EmailStr

class ForgotPasswordResponse(BaseModel):
    message: str
    reset_token: Optional[str] = None

class ResetPasswordRequest(BaseModel):
    token: str
    new_password: str

class UserBase(BaseModel):
    email: EmailStr
    full_name: str
    role: str
    job_title: Optional[str] = None
    department: Optional[str] = None
    avatar_url: Optional[str] = None
    is_active: bool = True

class UserCreate(UserBase):
    password: str

class UserUpdate(BaseModel):
    full_name: Optional[str] = None
    role: Optional[Literal["admin", "organizer", "reviewer", "participant"]] = None
    job_title: Optional[str] = None
    department: Optional[str] = None
    avatar_url: Optional[str] = None
    is_active: Optional[bool] = None

class UserResponse(UserBase):
    id: str
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True

# ----------------- Workspace -----------------
class WorkspaceBase(BaseModel):
    name: str
    slug: str
    description: Optional[str] = None
    settings: Optional[Dict[str, Any]] = None

class WorkspaceResponse(WorkspaceBase):
    id: str
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True

class WorkspaceMemberResponse(BaseModel):
    id: str
    workspace_id: str
    user_id: str
    role: str
    joined_at: datetime
    user: Optional[UserResponse] = None

    class Config:
        from_attributes = True

# ----------------- Participant & Agenda -----------------
class ParticipantCreate(BaseModel):
    user_id: str
    role: Optional[str] = "participant"

class ParticipantResponse(BaseModel):
    id: str
    meeting_id: str
    user_id: Optional[str] = None
    name: str
    email: Optional[str] = None
    role: str
    attendance_status: str

    class Config:
        from_attributes = True

class AgendaCreate(BaseModel):
    item_order: int
    title: str
    description: Optional[str] = None
    duration_minutes: Optional[int] = 15

class AgendaResponse(BaseModel):
    id: str
    meeting_id: str
    item_order: int
    title: str
    description: Optional[str] = None
    duration_minutes: Optional[int] = 15

    class Config:
        from_attributes = True

# ----------------- Meeting -----------------
class MeetingCreate(BaseModel):
    title: str
    description: Optional[str] = None
    agenda: Optional[str] = None
    scheduled_date: date
    scheduled_time: str  # "10:00 AM" or "10:00"
    duration_minutes: int = 60
    location: Optional[str] = "Virtual"
    participants: Optional[List[ParticipantCreate]] = None
    agendas: Optional[List[AgendaCreate]] = None

class MeetingUpdate(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None
    agenda: Optional[str] = None
    scheduled_date: Optional[date] = None
    scheduled_time: Optional[str] = None
    duration_minutes: Optional[int] = None
    location: Optional[str] = None
    status: Optional[str] = None

class MeetingResponse(BaseModel):
    id: str
    workspace_id: str
    title: str
    description: Optional[str] = None
    agenda: Optional[str] = None
    scheduled_date: date
    scheduled_time: str
    duration_minutes: int
    location: Optional[str] = "Virtual"
    status: str
    organizer_id: Optional[str] = None
    created_at: datetime
    updated_at: datetime
    organizer: Optional[UserResponse] = None

    class Config:
        from_attributes = True

# ----------------- Transcript -----------------
class TranscriptSegmentResponse(BaseModel):
    id: str
    transcript_file_id: str
    meeting_id: str
    segment_order: int
    speaker: Optional[str] = None
    start_time: Optional[str] = None
    end_time: Optional[str] = None
    timestamp_str: Optional[str] = None
    content: str

    class Config:
        from_attributes = True

class TranscriptFileResponse(BaseModel):
    id: str
    meeting_id: str
    file_name: str
    file_size: int
    file_format: str
    status: str
    uploaded_by: Optional[str] = None
    uploaded_at: datetime
    segments_count: Optional[int] = 0

    class Config:
        from_attributes = True

class TranscriptDetailResponse(TranscriptFileResponse):
    raw_text: str
    segments: List[TranscriptSegmentResponse] = []

# ----------------- Decision -----------------
class DecisionResponse(BaseModel):
    id: str
    summary_version_id: str
    meeting_id: str
    decision_text: str
    made_by: Optional[str] = None
    context: Optional[str] = None
    transcript_evidence: Optional[str] = None
    timestamp_str: Optional[str] = None
    segment_id: Optional[str] = None
    created_at: datetime

    class Config:
        from_attributes = True

class DecisionCreate(BaseModel):
    decision_text: str
    made_by: Optional[str] = None
    context: Optional[str] = None
    transcript_evidence: Optional[str] = None
    timestamp_str: Optional[str] = None
    segment_id: Optional[str] = None

# ----------------- Action Item -----------------
class ActionItemResponse(BaseModel):
    id: str
    summary_version_id: str
    meeting_id: str
    task: str
    description: Optional[str] = None
    assigned_to_name: Optional[str] = None
    assigned_to_user_id: Optional[str] = None
    due_date: Optional[date] = None
    priority: str  # low, medium, high, urgent
    status: str    # pending, in_progress, completed
    source_evidence: Optional[str] = None
    timestamp_str: Optional[str] = None
    segment_id: Optional[str] = None
    is_ai_generated: bool
    is_human_edited: bool
    review_status: str  # pending, approved, rejected
    reviewed_by: Optional[str] = None
    reviewed_at: Optional[datetime] = None
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True

class ActionItemCreate(BaseModel):
    task: str
    description: Optional[str] = None
    assigned_to_name: Optional[str] = None
    assigned_to_user_id: Optional[str] = None
    due_date: Optional[date] = None
    priority: Optional[str] = "medium"
    status: Optional[str] = "pending"
    source_evidence: Optional[str] = None
    timestamp_str: Optional[str] = None
    segment_id: Optional[str] = None

class ActionItemUpdate(BaseModel):
    task: Optional[str] = None
    description: Optional[str] = None
    assigned_to_name: Optional[str] = None
    assigned_to_user_id: Optional[str] = None
    due_date: Optional[date] = None
    priority: Optional[str] = None
    status: Optional[str] = None
    review_status: Optional[str] = None
    source_evidence: Optional[str] = None
    timestamp_str: Optional[str] = None

# ----------------- Summary & Review -----------------
class SummaryVersionResponse(BaseModel):
    id: str
    meeting_id: str
    version_number: int
    overview: str
    main_purpose: Optional[str] = None
    discussion_points: List[Dict[str, Any]] = []
    unresolved_questions: List[Dict[str, Any]] = []
    risks: List[Dict[str, Any]] = []
    status: str  # draft, under_review, approved, rejected
    generated_by: Optional[str] = None
    approved_by: Optional[str] = None
    approved_at: Optional[datetime] = None
    approval_notes: Optional[str] = None
    created_at: datetime
    updated_at: datetime
    generator: Optional[UserResponse] = None
    approver: Optional[UserResponse] = None

    class Config:
        from_attributes = True

class SummaryVersionDetailResponse(SummaryVersionResponse):
    decisions: List[DecisionResponse] = []
    action_items: List[ActionItemResponse] = []

class SummaryEditRequest(BaseModel):
    overview: Optional[str] = None
    main_purpose: Optional[str] = None
    discussion_points: Optional[List[Dict[str, Any]]] = None
    unresolved_questions: Optional[List[Dict[str, Any]]] = None
    risks: Optional[List[Dict[str, Any]]] = None

class SummaryApprovalRequest(BaseModel):
    action: str  # approve, reject, changes_requested
    comments: Optional[str] = None

class ReviewResponse(BaseModel):
    id: str
    summary_version_id: str
    reviewer_id: str
    action: str
    comments: Optional[str] = None
    created_at: datetime
    reviewer: Optional[UserResponse] = None

    class Config:
        from_attributes = True

# ----------------- Meeting Full Detail -----------------
class MeetingDetailResponse(MeetingResponse):
    participants: List[ParticipantResponse] = []
    agendas: List[AgendaResponse] = []
    transcript_files: List[TranscriptFileResponse] = []
    summary_versions: List[SummaryVersionResponse] = []
    current_summary: Optional[SummaryVersionDetailResponse] = None
    action_items: List[ActionItemResponse] = []

# ----------------- AI Generation -----------------
class GenerateSummaryRequest(BaseModel):
    transcript_file_id: Optional[str] = None
    custom_instructions: Optional[str] = None

# ----------------- Dashboard Stats -----------------
class DashboardStatsResponse(BaseModel):
    total_meetings: int
    recent_meetings: List[MeetingResponse]
    upcoming_meetings: List[MeetingResponse]
    pending_action_items: int
    completed_action_items: int
    action_items_list: List[ActionItemResponse]
    recently_generated_summaries: List[SummaryVersionResponse]
    activity_overview: List[Dict[str, Any]]

# ----------------- Search -----------------
class SearchResultItem(BaseModel):
    type: str  # meeting, summary, action_item, transcript
    id: str
    meeting_id: str
    title: str
    snippet: str
    date: Optional[str] = None
    metadata: Dict[str, Any] = {}

class SearchResponse(BaseModel):
    query: str
    total_results: int
    results: List[SearchResultItem]

# ----------------- Audit -----------------
class AuditEventResponse(BaseModel):
    id: str
    workspace_id: Optional[str] = None
    user_id: Optional[str] = None
    action: str
    resource_type: str
    resource_id: Optional[str] = None
    details: Dict[str, Any] = {}
    ip_address: Optional[str] = None
    created_at: datetime
    user: Optional[UserResponse] = None

    class Config:
        from_attributes = True
