from typing import Optional, Dict, Any
from sqlalchemy.ext.asyncio import AsyncSession
from backend.app.models import AuditEvent

class AuditService:
    @staticmethod
    def determine_category(action: str) -> str:
        if action.startswith("user_login") or action.startswith("user_logout") or "password" in action or "auth" in action:
            return "auth"
        elif "meeting" in action or "participant" in action:
            return "meetings"
        elif "transcript" in action:
            return "transcripts"
        elif "ai_" in action or "summary_generated" in action:
            return "ai_summary"
        elif "summary_approved" in action or "summary_rejected" in action:
            return "approvals"
        elif "permission" in action or "role" in action:
            return "permissions"
        elif "action_item" in action:
            return "action_items"
        elif "user_" in action or "employee" in action:
            return "user_management"
        return "general"

    @staticmethod
    async def log_event(
        db: AsyncSession,
        action: str,
        resource_type: str,
        resource_id: Optional[str] = None,
        workspace_id: Optional[str] = None,
        user_id: Optional[str] = None,
        details: Optional[Dict[str, Any]] = None,
        ip_address: Optional[str] = None,
        category: Optional[str] = None
    ) -> AuditEvent:
        """Create and commit an audit record."""
        cat = category or AuditService.determine_category(action)
        event = AuditEvent(
            action=action,
            category=cat,
            resource_type=resource_type,
            resource_id=resource_id,
            workspace_id=workspace_id,
            user_id=user_id,
            details=details or {},
            ip_address=ip_address
        )
        db.add(event)
        await db.commit()
        await db.refresh(event)
        return event
