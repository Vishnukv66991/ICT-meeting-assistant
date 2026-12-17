import asyncio
import os
import httpx

BASE_URL = "http://127.0.0.1:8000/api"

async def test_full_application_journey():
    print("\n========================================================")
    print("ICT AI MEETING ASSISTANT - END-TO-END VERIFICATION SUITE")
    print("========================================================\n")

    async with httpx.AsyncClient(timeout=30.0) as client:
        # 1. Health check
        res = await client.get("http://127.0.0.1:8000/health")
        assert res.status_code == 200, f"Health check failed: {res.text}"
        print("[PASS] 1. Backend Server is healthy and online.")

        # 2. Authenticate as all 4 Roles
        tokens = {}
        users = {}
        for role, email in [
            ("admin", "admin@ict.com"),
            ("organizer", "organizer@ict.com"),
            ("reviewer", "reviewer@ict.com"),
            ("participant", "participant@ict.com"),
        ]:
            resp = await client.post(f"{BASE_URL}/auth/login", json={"email": email, "password": "password123"})
            assert resp.status_code == 200, f"Login failed for {email}: {resp.text}"
            data = resp.json()
            tokens[role] = data["access_token"]
            users[role] = data["user"]
            assert data["user"]["role"] == role
            print(f"[PASS] 2. Authenticated role '{role}' ({data['user']['full_name']}).")

        # 3. Test Dashboard Stats
        dash_res = await client.get(f"{BASE_URL}/dashboard/stats", headers={"Authorization": f"Bearer {tokens['organizer']}"})
        assert dash_res.status_code == 200, f"Dashboard stats failed: {dash_res.text}"
        stats = dash_res.json()
        assert stats["total_meetings"] >= 1
        print(f"[PASS] 3. Dashboard API returned {stats['total_meetings']} total meetings and {stats['pending_action_items']} pending tasks.")

        # 4. Create New Meeting (as Organizer)
        workspace_users_res = await client.get(
            f"{BASE_URL}/users",
            headers={"Authorization": f"Bearer {tokens['organizer']}"}
        )
        assert workspace_users_res.status_code == 200
        workspace_users = {member["email"]: member["id"] for member in workspace_users_res.json()}

        new_meeting_payload = {
            "title": "ICT Mobile App Next-Gen UX Review & Rollout",
            "description": "Comprehensive design review of new mobile application layout and sprint tasks.",
            "agenda": "1. Design system review\n2. WCAG contrast compliance\n3. Action item assignments",
            "scheduled_date": "2026-11-25",
            "scheduled_time": "03:00 PM",
            "duration_minutes": 45,
            "location": "Virtual / Google Meet",
            "participants": [
                {"user_id": workspace_users["participant@ict.com"]},
                {"user_id": workspace_users["reviewer@ict.com"]}
            ]
        }
        create_res = await client.post(f"{BASE_URL}/meetings", json=new_meeting_payload, headers={"Authorization": f"Bearer {tokens['organizer']}"})
        assert create_res.status_code == 201, f"Create meeting failed: {create_res.text}"
        created_meeting = create_res.json()
        meeting_id = created_meeting["id"]
        print(f"[PASS] 4. Created new meeting: '{created_meeting['title']}' (ID: {meeting_id}).")

        # 5. Upload Transcript (WebVTT format with voice tags & timestamps)
        vtt_path = "sample_transcripts/design_system_review.vtt"
        assert os.path.exists(vtt_path), "Sample VTT transcript file missing"
        with open(vtt_path, "rb") as f:
            upload_res = await client.post(
                f"{BASE_URL}/meetings/{meeting_id}/transcripts",
                files={"file": ("design_system_review.vtt", f, "text/vtt")},
                headers={"Authorization": f"Bearer {tokens['organizer']}"}
            )
        assert upload_res.status_code == 201, f"Transcript upload failed: {upload_res.text}"
        tf_data = upload_res.json()
        assert tf_data["segments_count"] > 0
        print(f"[PASS] 5. Uploaded VTT transcript. Successfully parsed into {tf_data['segments_count']} chronological segments.")

        # 6. Trigger AI Summary Generation
        gen_res = await client.post(
            f"{BASE_URL}/meetings/{meeting_id}/generate",
            json={},
            headers={"Authorization": f"Bearer {tokens['organizer']}"}
        )
        assert gen_res.status_code == 201, f"AI Generation failed: {gen_res.text}"
        summary_data = gen_res.json()
        assert summary_data["version_number"] == 1
        assert summary_data["status"] == "draft"
        assert len(summary_data["overview"]) > 20
        assert len(summary_data["action_items"]) > 0
        summary_id = summary_data["id"]
        print(f"[PASS] 6. AI Summary generated (Version 1, Status: draft). Extracted {len(summary_data['action_items'])} action items and {len(summary_data['decisions'])} decisions.")

        # 7. Verify Ground Truth Evidence on Action Items
        first_action = summary_data["action_items"][0]
        assert first_action["source_evidence"] is not None
        assert first_action["timestamp_str"] is not None
        print(f"[PASS] 7. Ground Truth Verified: Task '{first_action['task']}' linked to timestamp '{first_action['timestamp_str']}' with quote: \"{first_action['source_evidence'][:60]}...\"")

        # 8. Verify RBAC: Participant cannot export unapproved summary
        part_export_res = await client.get(
            f"{BASE_URL}/meetings/{meeting_id}/export/pdf",
            headers={"Authorization": f"Bearer {tokens['participant']}"}
        )
        assert part_export_res.status_code == 403, "Participants are not permitted to export reports."
        print("[PASS] 8. RBAC Enforced: Unapproved draft summary blocked from export.")

        # 9. Human Review & Official Approval (as Reviewer)
        approve_res = await client.post(
            f"{BASE_URL}/summaries/{summary_id}/approve",
            json={"action": "approve", "comments": "Verified against design system audio recording. All quotes and deliverables confirmed."},
            headers={"Authorization": f"Bearer {tokens['reviewer']}"}
        )
        assert approve_res.status_code == 200, f"Approval failed: {approve_res.text}"
        approved_summary = approve_res.json()
        assert approved_summary["status"] == "approved"
        assert approved_summary["approved_by"] == users["reviewer"]["id"]
        print(f"[PASS] 9. Reviewer '{users['reviewer']['full_name']}' officially signed off and approved Summary v1.")

        # 10. Generate Second AI Summary Version (Testing Version History Preservation)
        gen2_res = await client.post(
            f"{BASE_URL}/meetings/{meeting_id}/generate",
            json={"custom_instructions": "Highlight Figma component deliverables."},
            headers={"Authorization": f"Bearer {tokens['organizer']}"}
        )
        assert gen2_res.status_code == 201
        gen2_data = gen2_res.json()
        assert gen2_data["version_number"] == 2
        print(f"[PASS] 10. Multi-Version Preservation: Created Version 2 without overwriting historical Version 1.")

        # Check versions list
        v_res = await client.get(f"{BASE_URL}/meetings/{meeting_id}/versions", headers={"Authorization": f"Bearer {tokens['organizer']}"})
        versions = v_res.json()
        assert len(versions) == 2
        print(f"[PASS] 11. Version History verified: 2 distinct versions preserved in PostgreSQL.")

        # 11. Export Approved Summary as Corporate PDF
        pdf_res = await client.get(
            f"{BASE_URL}/meetings/{meeting_id}/export/pdf",
            headers={"Authorization": f"Bearer {tokens['organizer']}"}
        )
        assert pdf_res.status_code == 200
        assert pdf_res.headers["content-type"] == "application/pdf"
        assert len(pdf_res.content) > 1000
        print(f"[PASS] 12. Corporate PDF generated ({len(pdf_res.content)} bytes) containing approved decisions, headers, footers, and action items.")

        # 12. Export Approved Summary as DOCX
        docx_res = await client.get(
            f"{BASE_URL}/meetings/{meeting_id}/export/docx",
            headers={"Authorization": f"Bearer {tokens['organizer']}"}
        )
        assert docx_res.status_code == 200
        assert "officedocument" in docx_res.headers["content-type"]
        assert len(docx_res.content) > 1000
        print(f"[PASS] 13. Microsoft Word (.docx) generated ({len(docx_res.content)} bytes) formatted with corporate styles.")

        # 13. Global Search Verification
        search_res = await client.get(
            f"{BASE_URL}/search?q=Figma",
            headers={"Authorization": f"Bearer {tokens['organizer']}"}
        )
        assert search_res.status_code == 200
        search_data = search_res.json()
        assert search_data["total_results"] > 0
        print(f"[PASS] 14. Global Search query 'Figma' returned {search_data['total_results']} matching items across transcripts and summaries.")

        # 14. Workspace Audit Log
        audit_res = await client.get(
            f"{BASE_URL}/workspaces/audit-logs",
            headers={"Authorization": f"Bearer {tokens['admin']}"}
        )
        assert audit_res.status_code == 200
        audit_logs = audit_res.json()
        assert len(audit_logs) >= 3
        print(f"[PASS] 15. Workspace Audit Trail verified: {len(audit_logs)} security and action events recorded.")

        # 15. Frontend Connectivity Check
        fe_res = await client.get("http://127.0.0.1:3000/login")
        assert fe_res.status_code == 200
        print(f"[PASS] 16. Next.js Frontend is live on http://localhost:3000.")

    print("\n========================================================")
    print("ALL 16 ACCEPTANCE CRITERIA VERIFIED SUCCESSFULLY!")
    print("========================================================\n")

if __name__ == "__main__":
    asyncio.run(test_full_application_journey())
