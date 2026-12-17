from collections.abc import Mapping
from typing import Any


DEFAULT_ROLE_PERMISSIONS = {
    "admin": {
        "title": "Workspace Administrator",
        "description": "Full administrative control over workspace, user accounts, meeting access, and audit trails.",
        "permissions": {
            "create_meeting": True,
            "edit_meeting": True,
            "delete_meeting": True,
            "upload_transcript": True,
            "generate_ai_summary": True,
            "edit_summary": True,
            "approve_summary": True,
            "manage_action_items": True,
            "manage_users": True,
            "manage_permissions": True,
            "manage_meeting_access": True,
            "view_audit_logs": True,
            "export_reports": True,
        },
    },
    "organizer": {
        "title": "Meeting Organizer",
        "description": "Can schedule meetings, structure agendas, invite participants, upload transcripts, and generate AI summaries.",
        "permissions": {
            "create_meeting": False,
            "edit_meeting": True,
            "delete_meeting": True,
            "upload_transcript": True,
            "generate_ai_summary": True,
            "edit_summary": True,
            "approve_summary": False,
            "manage_action_items": True,
            "manage_users": False,
            "manage_permissions": False,
            "manage_meeting_access": False,
            "view_audit_logs": False,
            "export_reports": True,
        },
    },
    "reviewer": {
        "title": "Reviewer / Editor",
        "description": "Verifies AI outputs against source transcript timestamps, modifies deliverables, and officially approves final reports.",
        "permissions": {
            "create_meeting": False,
            "edit_meeting": False,
            "delete_meeting": False,
            "upload_transcript": True,
            "generate_ai_summary": True,
            "edit_summary": True,
            "approve_summary": True,
            "manage_action_items": True,
            "manage_users": False,
            "manage_permissions": False,
            "manage_meeting_access": False,
            "view_audit_logs": False,
            "export_reports": True,
        },
    },
    "participant": {
        "title": "Meeting Participant",
        "description": "Views authorized meetings, approved summaries, and assigned action items. Can update task execution status.",
        "permissions": {
            "create_meeting": False,
            "edit_meeting": False,
            "delete_meeting": False,
            "upload_transcript": False,
            "generate_ai_summary": False,
            "edit_summary": False,
            "approve_summary": False,
            "manage_action_items": False,
            "manage_users": False,
            "manage_permissions": False,
            "manage_meeting_access": False,
            "view_audit_logs": False,
            "export_reports": False,
        },
    },
}

def has_permission(role: str, workspace_settings: Mapping[str, Any], permission: str) -> bool:
    matrix = workspace_settings.get("role_permissions") or DEFAULT_ROLE_PERMISSIONS
    role_config = matrix.get(role) if isinstance(matrix, dict) else None
    permissions = role_config.get("permissions") if isinstance(role_config, dict) else None
    return isinstance(permissions, dict) and permissions.get(permission) is True

