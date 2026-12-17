import os
import copy
import pytest
import pytest_asyncio
from httpx import AsyncClient, ASGITransport
from backend.app.main import app
from backend.app.database import init_db_engine, get_sessionmaker, Base
from backend.app.services.transcript_parser import TranscriptParser
from backend.app.services.pdf_service import PDFExportService
from backend.app.services.docx_service import DocxExportService

@pytest.fixture(scope="session")
def anyio_backend():
    return "asyncio"

@pytest_asyncio.fixture(scope="session", autouse=True)
async def prepare_database():
    db_engine = await init_db_engine()
    async with db_engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    from backend.seeds import seed_database
    await seed_database()
    yield

@pytest.mark.asyncio
async def test_health_check():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        res = await ac.get("/health")
        assert res.status_code == 200
        data = res.json()
        assert data["status"] == "healthy"

@pytest.mark.asyncio
async def test_auth_login_success():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        res = await ac.post("/api/auth/login", json={"email": "organizer@ict.com", "password": "password123"})
        assert res.status_code == 200
        data = res.json()
        assert "access_token" in data
        assert data["user"]["email"] == "organizer@ict.com"
        assert data["user"]["role"] == "organizer"

@pytest.mark.asyncio
async def test_auth_login_invalid():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        res = await ac.post("/api/auth/login", json={"email": "organizer@ict.com", "password": "wrongpassword"})
        assert res.status_code == 401

@pytest.mark.asyncio
async def test_self_registration_is_disabled():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        res = await ac.post(
            "/api/auth/register",
            json={
                "email": "unauthorized@ict.com",
                "password": "secure-password",
                "full_name": "Unauthorized User",
                "role": "admin",
                "workspace_name": "Infiniti Code Tech Global",
            }
        )
        assert res.status_code == 403

@pytest.mark.asyncio
async def test_meeting_participants_must_be_existing_workspace_users():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        login = await ac.post(
            "/api/auth/login",
            json={"email": "organizer@ict.com", "password": "password123"}
        )
        headers = {"Authorization": f"Bearer {login.json()['access_token']}"}
        members_res = await ac.get("/api/users", headers=headers)
        assert members_res.status_code == 200
        existing_member = next(
            member for member in members_res.json()
            if member["email"] == "participant@ict.com"
        )

        payload = {
            "title": "Workspace Member Participant Check",
            "scheduled_date": "2026-12-01",
            "scheduled_time": "10:00 AM",
            "participants": [{"user_id": existing_member["id"]}],
        }
        create_res = await ac.post("/api/meetings", headers=headers, json=payload)
        assert create_res.status_code == 201, create_res.text

        detail_res = await ac.get(
            f"/api/meetings/{create_res.json()['id']}",
            headers=headers
        )
        invited_members = detail_res.json()["participants"]
        assert any(
            member["user_id"] == existing_member["id"]
            and member["email"] == existing_member["email"]
            for member in invited_members
        )

        invalid_payload = {
            **payload,
            "title": "Reject Non-Workspace Participant",
            "participants": [{"user_id": "not-a-workspace-member"}],
        }
        invalid_res = await ac.post("/api/meetings", headers=headers, json=invalid_payload)
        assert invalid_res.status_code == 400

        freeform_payload = {
            **payload,
            "title": "Reject Freeform Participant",
            "participants": [{"name": "External Person", "email": "external@example.com"}],
        }
        freeform_res = await ac.post("/api/meetings", headers=headers, json=freeform_payload)
        assert freeform_res.status_code == 422

@pytest.mark.asyncio
async def test_role_permissions_are_enforced_by_api():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        admin_login = await ac.post(
            "/api/auth/login",
            json={"email": "admin@ict.com", "password": "password123"}
        )
        admin_headers = {"Authorization": f"Bearer {admin_login.json()['access_token']}"}
        organizer_login = await ac.post(
            "/api/auth/login",
            json={"email": "organizer@ict.com", "password": "password123"}
        )
        organizer_headers = {"Authorization": f"Bearer {organizer_login.json()['access_token']}"}

        auth_logs = await ac.get(
            "/api/admin/activity-logs",
            params={"category": "auth"},
            headers=admin_headers
        )
        assert auth_logs.status_code == 200
        assert any(log["user_email"] == "organizer@ict.com" for log in auth_logs.json())

        original_matrix = (await ac.get("/api/admin/permissions", headers=admin_headers)).json()
        updated_matrix = copy.deepcopy(original_matrix)
        updated_matrix["organizer"]["permissions"]["generate_ai_summary"] = False

        try:
            save_res = await ac.put(
                "/api/admin/permissions",
                headers=admin_headers,
                json=updated_matrix
            )
            assert save_res.status_code == 200
            meetings_res = await ac.get("/api/meetings", headers=organizer_headers)
            meeting_id = meetings_res.json()[0]["id"]
            generate_res = await ac.post(
                f"/api/meetings/{meeting_id}/generate",
                headers=organizer_headers,
                json={}
            )
            assert generate_res.status_code == 403
        finally:
            restore_res = await ac.put(
                "/api/admin/permissions",
                headers=admin_headers,
                json=original_matrix
            )
            assert restore_res.status_code == 200

@pytest.mark.asyncio
async def test_meeting_access_flags_restrict_participant_content():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        admin_login = await ac.post(
            "/api/auth/login",
            json={"email": "admin@ict.com", "password": "password123"}
        )
        admin_headers = {"Authorization": f"Bearer {admin_login.json()['access_token']}"}
        participant_login = await ac.post(
            "/api/auth/login",
            json={"email": "participant@ict.com", "password": "password123"}
        )
        participant_headers = {"Authorization": f"Bearer {participant_login.json()['access_token']}"}

        meetings = (await ac.get("/api/admin/meetings", headers=admin_headers)).json()
        meeting = next(
            item for item in meetings
            if any(participant["email"] == "participant@ict.com" for participant in item["participants"])
        )
        access_fields = (
            "allow_participant_transcripts",
            "allow_participant_summaries",
            "allow_participant_action_items",
        )
        original_access = {key: meeting[key] for key in access_fields}
        meeting_id = meeting["id"]

        try:
            update_res = await ac.patch(
                f"/api/admin/meetings/{meeting_id}/access",
                headers=admin_headers,
                json={key: False for key in access_fields}
            )
            assert update_res.status_code == 200

            detail_res = await ac.get(f"/api/meetings/{meeting_id}", headers=participant_headers)
            assert detail_res.status_code == 200
            detail = detail_res.json()
            assert detail["transcript_files"] == []
            assert detail["summary_versions"] == []
            assert detail["action_items"] == []
            assert detail["current_summary"] is None

            transcript_res = await ac.get(
                f"/api/meetings/{meeting_id}/transcripts",
                headers=participant_headers
            )
            action_items_res = await ac.get(
                f"/api/meetings/{meeting_id}/action-items",
                headers=participant_headers
            )
            summary_versions_res = await ac.get(
                f"/api/meetings/{meeting_id}/versions",
                headers=participant_headers
            )
            summary_detail_res = await ac.get(
                f"/api/meetings/{meeting_id}/summary?version=1",
                headers=participant_headers
            )
            search_res = await ac.get("/api/search", params={"q": "responsive"}, headers=participant_headers)
            assert transcript_res.status_code == 403
            assert action_items_res.status_code == 403
            assert summary_versions_res.status_code == 403
            assert summary_detail_res.status_code == 403
            assert all(
                result["type"] not in {"transcript", "summary", "action_item"}
                for result in search_res.json()["results"]
                if result["meeting_id"] == meeting_id
            )
        finally:
            restore_res = await ac.patch(
                f"/api/admin/meetings/{meeting_id}/access",
                headers=admin_headers,
                json=original_access
            )
            assert restore_res.status_code == 200

@pytest.mark.asyncio
async def test_transcript_parsing_txt():
    txt_path = "sample_transcripts/engineering_standup.txt"
    assert os.path.exists(txt_path)
    raw_text, segments = TranscriptParser.parse_txt(txt_path)
    assert len(segments) > 0
    speakers = set(s["speaker"] for s in segments)
    assert "Sarah Jenkins" in speakers
    assert "Michael Chang" in speakers
    assert segments[0]["timestamp_str"] is not None

@pytest.mark.asyncio
async def test_transcript_parsing_vtt():
    vtt_path = "sample_transcripts/design_system_review.vtt"
    assert os.path.exists(vtt_path)
    raw_text, segments = TranscriptParser.parse_vtt(vtt_path)
    assert len(segments) > 0
    assert any("Sarah Jenkins" in s["speaker"] for s in segments)

@pytest.mark.asyncio
async def test_transcript_parsing_srt():
    srt_path = "sample_transcripts/executive_steering.srt"
    assert os.path.exists(srt_path)
    raw_text, segments = TranscriptParser.parse_srt(srt_path)
    assert len(segments) > 0
    assert any("David Miller" in s["speaker"] for s in segments)

@pytest.mark.asyncio
async def test_transcript_parsing_docx():
    docx_path = "sample_transcripts/product_strategy.docx"
    assert os.path.exists(docx_path)
    raw_text, segments = TranscriptParser.parse_docx(docx_path)
    assert len(segments) > 0

@pytest.mark.asyncio
async def test_meetings_and_summary_flow():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        # Login as organizer
        login_res = await ac.post("/api/auth/login", json={"email": "organizer@ict.com", "password": "password123"})
        token = login_res.json()["access_token"]
        headers = {"Authorization": f"Bearer {token}"}

        # List meetings
        m_res = await ac.get("/api/meetings", headers=headers)
        assert m_res.status_code == 200
        meetings = m_res.json()
        assert len(meetings) >= 1
        meeting_id = meetings[0]["id"]

        # Get meeting details
        detail_res = await ac.get(f"/api/meetings/{meeting_id}", headers=headers)
        assert detail_res.status_code == 200
        detail = detail_res.json()
        assert "participants" in detail
        assert "current_summary" in detail

@pytest.mark.asyncio
async def test_pdf_and_docx_export():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        login_res = await ac.post("/api/auth/login", json={"email": "organizer@ict.com", "password": "password123"})
        token = login_res.json()["access_token"]
        headers = {"Authorization": f"Bearer {token}"}

        # Find meeting with approved summary
        m_res = await ac.get("/api/meetings", headers=headers)
        meetings = m_res.json()
        target_meeting_id = None
        for m in meetings:
            det = (await ac.get(f"/api/meetings/{m['id']}", headers=headers)).json()
            if det.get("current_summary") and det["current_summary"].get("status") == "approved":
                target_meeting_id = m["id"]
                break
        assert target_meeting_id is not None

        # Export PDF
        pdf_res = await ac.get(f"/api/meetings/{target_meeting_id}/export/pdf", headers=headers)
        assert pdf_res.status_code == 200
        assert pdf_res.headers["content-type"] == "application/pdf"
        assert len(pdf_res.content) > 1000

        # Export DOCX
        docx_res = await ac.get(f"/api/meetings/{target_meeting_id}/export/docx", headers=headers)
        assert docx_res.status_code == 200
        assert "officedocument" in docx_res.headers["content-type"]
        assert len(docx_res.content) > 1000
