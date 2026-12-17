import os
from typing import List
from fastapi import APIRouter, Depends, HTTPException, status, UploadFile, File
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from sqlalchemy.orm import selectinload
from backend.app.database import get_db
from backend.app.config import settings
from backend.app.models import Meeting, Participant, WorkspaceMember, TranscriptFile, TranscriptSegment, User
from backend.app.schemas import TranscriptFileResponse, TranscriptDetailResponse, TranscriptSegmentResponse
from backend.app.dependencies import get_current_user, require_permission
from backend.app.services.transcript_parser import TranscriptParser
from backend.app.services.audit_service import AuditService

router = APIRouter(prefix="", tags=["Transcripts"])

async def require_transcript_access(meeting: Meeting, current_user: User, db: AsyncSession) -> None:
    membership_result = await db.execute(
        select(WorkspaceMember).where(
            WorkspaceMember.workspace_id == meeting.workspace_id,
            WorkspaceMember.user_id == current_user.id
        )
    )
    if not membership_result.scalars().first():
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="You are not a member of this workspace.")

    if current_user.role != "participant":
        return
    if not meeting.allow_participant_transcripts:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Transcript access is restricted for this meeting.")
    participant_result = await db.execute(
        select(Participant).where(
            Participant.meeting_id == meeting.id,
            (Participant.user_id == current_user.id) | (Participant.email == current_user.email)
        )
    )
    is_invited = participant_result.scalars().first() is not None
    if meeting.visibility != "workspace" and not is_invited and meeting.organizer_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="You are not authorized to view this meeting.")

@router.post("/meetings/{id}/transcripts", response_model=TranscriptFileResponse, status_code=status.HTTP_201_CREATED)
async def upload_transcript(
    id: str,
    file: UploadFile = File(...),
    current_user: User = Depends(require_permission("upload_transcript")),
    db: AsyncSession = Depends(get_db)
):
    # Verify meeting exists
    res = await db.execute(select(Meeting).where(Meeting.id == id))
    meeting = res.scalars().first()
    if not meeting:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Meeting not found")
    await require_transcript_access(meeting, current_user, db)
    if current_user.role == "organizer" and meeting.organizer_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="You can only upload transcripts to meetings you organized.")

    # Validate file extension
    ext = os.path.splitext(file.filename)[1].lower()
    if ext not in settings.ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unsupported file format '{ext}'. Allowed formats: {', '.join(settings.ALLOWED_EXTENSIONS)}"
        )

    # Read and check size
    contents = await file.read()
    file_size = len(contents)
    if file_size > settings.MAX_UPLOAD_SIZE_BYTES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"File exceeds maximum allowed size of {settings.MAX_UPLOAD_SIZE_BYTES // (1024*1024)} MB."
        )

    if file_size == 0:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Uploaded file is empty.")

    # Save to disk
    meeting_upload_dir = os.path.join(settings.UPLOAD_DIR, str(meeting.id))
    os.makedirs(meeting_upload_dir, exist_ok=True)
    file_save_path = os.path.join(meeting_upload_dir, file.filename)
    
    with open(file_save_path, "wb") as f:
        f.write(contents)

    # Parse file into segments
    try:
        raw_text, segments_data = TranscriptParser.parse_file(file_save_path, ext)
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"Failed to parse transcript file: {str(e)}"
        )

    if not raw_text.strip():
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Transcript content contains no readable text.")

    # Record TranscriptFile
    transcript_file = TranscriptFile(
        meeting_id=meeting.id,
        file_name=file.filename,
        file_path=file_save_path,
        file_size=file_size,
        file_format=ext.replace(".", ""),
        raw_text=raw_text,
        status="parsed",
        uploaded_by=current_user.id
    )
    db.add(transcript_file)
    await db.flush()

    # Create segments in DB
    created_segments = []
    for s in segments_data:
        seg = TranscriptSegment(
            transcript_file_id=transcript_file.id,
            meeting_id=meeting.id,
            segment_order=s["segment_order"],
            speaker=s.get("speaker"),
            start_time=s.get("start_time"),
            end_time=s.get("end_time"),
            timestamp_str=s.get("timestamp_str"),
            content=s["content"]
        )
        db.add(seg)
        created_segments.append(seg)

    # Mark meeting status as completed or in_progress
    if meeting.status == "scheduled":
        meeting.status = "completed"

    await db.commit()
    await db.refresh(transcript_file)

    await AuditService.log_event(
        db=db,
        action="transcript_uploaded",
        resource_type="transcript_file",
        resource_id=transcript_file.id,
        workspace_id=meeting.workspace_id,
        user_id=current_user.id,
        details={"file_name": file.filename, "segments_count": len(segments_data)}
    )

    resp = TranscriptFileResponse(
        id=transcript_file.id,
        meeting_id=transcript_file.meeting_id,
        file_name=transcript_file.file_name,
        file_size=transcript_file.file_size,
        file_format=transcript_file.file_format,
        status=transcript_file.status,
        uploaded_by=transcript_file.uploaded_by,
        uploaded_at=transcript_file.uploaded_at,
        segments_count=len(segments_data)
    )
    return resp

@router.get("/meetings/{id}/transcripts", response_model=List[TranscriptFileResponse])
async def get_meeting_transcripts(
    id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    query = (
        select(TranscriptFile)
        .where(TranscriptFile.meeting_id == id)
        .options(selectinload(TranscriptFile.segments))
        .order_by(TranscriptFile.uploaded_at.desc())
    )
    res = await db.execute(query)
    files = res.scalars().all()
    meeting_result = await db.execute(select(Meeting).where(Meeting.id == id))
    meeting = meeting_result.scalars().first()
    if not meeting:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Meeting not found")
    await require_transcript_access(meeting, current_user, db)
    
    out = []
    for f in files:
        out.append(TranscriptFileResponse(
            id=f.id,
            meeting_id=f.meeting_id,
            file_name=f.file_name,
            file_size=f.file_size,
            file_format=f.file_format,
            status=f.status,
            uploaded_by=f.uploaded_by,
            uploaded_at=f.uploaded_at,
            segments_count=len(f.segments) if f.segments else 0
        ))
    return out

@router.get("/transcripts/{file_id}", response_model=TranscriptDetailResponse)
async def get_transcript_details(
    file_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    query = (
        select(TranscriptFile)
        .where(TranscriptFile.id == file_id)
        .options(selectinload(TranscriptFile.segments))
    )
    res = await db.execute(query)
    tf = res.scalars().first()
    if not tf:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Transcript file not found")

    meeting_result = await db.execute(select(Meeting).where(Meeting.id == tf.meeting_id))
    meeting = meeting_result.scalars().first()
    if not meeting:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Meeting not found")
    await require_transcript_access(meeting, current_user, db)

    sorted_segments = sorted(tf.segments, key=lambda s: s.segment_order)
    return TranscriptDetailResponse(
        id=tf.id,
        meeting_id=tf.meeting_id,
        file_name=tf.file_name,
        file_size=tf.file_size,
        file_format=tf.file_format,
        status=tf.status,
        uploaded_by=tf.uploaded_by,
        uploaded_at=tf.uploaded_at,
        segments_count=len(sorted_segments),
        raw_text=tf.raw_text,
        segments=[TranscriptSegmentResponse.model_validate(s) for s in sorted_segments]
    )
