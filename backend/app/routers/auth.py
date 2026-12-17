from datetime import datetime, timedelta
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from backend.app.database import get_db
from backend.app.models import User, WorkspaceMember
from backend.app.schemas import (
    LoginRequest, RegisterRequest, TokenResponse, UserResponse,
    ForgotPasswordRequest, ForgotPasswordResponse, ResetPasswordRequest
)
from backend.app.auth import hash_password, verify_password, create_access_token
from backend.app.dependencies import get_current_user
from backend.app.services.audit_service import AuditService

router = APIRouter(prefix="/auth", tags=["Authentication"])

@router.post("/register")
async def register(req: RegisterRequest):
    raise HTTPException(
        status_code=status.HTTP_403_FORBIDDEN,
        detail="Self-registration is disabled. Ask your workspace administrator for an invitation."
    )

@router.post("/login", response_model=TokenResponse)
async def login(req: LoginRequest, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(User).where(User.email == req.email.lower()))
    user = result.scalars().first()
    if not user or not verify_password(req.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password."
        )

    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Your employee account has been deactivated by a workspace administrator. Please contact IT support."
        )

    user.last_login_at = datetime.utcnow()
    await db.commit()
    membership_result = await db.execute(
        select(WorkspaceMember.workspace_id)
        .where(WorkspaceMember.user_id == user.id)
        .limit(1)
    )
    workspace_id = membership_result.scalars().first()

    # Log user login audit event
    await AuditService.log_event(
        db=db,
        action="user_login",
        category="auth",
        resource_type="user",
        resource_id=user.id,
        workspace_id=workspace_id,
        user_id=user.id,
        details={"email": user.email, "role": user.role}
    )

    token = create_access_token(data={"sub": user.id, "email": user.email, "role": user.role})
    return TokenResponse(access_token=token, token_type="bearer", user=UserResponse.model_validate(user))

@router.post("/logout")
async def logout(current_user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    membership_result = await db.execute(
        select(WorkspaceMember.workspace_id)
        .where(WorkspaceMember.user_id == current_user.id)
        .limit(1)
    )
    workspace_id = membership_result.scalars().first()
    await AuditService.log_event(
        db=db,
        action="user_logout",
        category="auth",
        resource_type="user",
        resource_id=current_user.id,
        workspace_id=workspace_id,
        user_id=current_user.id,
        details={"email": current_user.email}
    )
    return {"message": "Logged out successfully"}

@router.get("/me", response_model=UserResponse)
async def get_me(current_user: User = Depends(get_current_user)):
    return UserResponse.model_validate(current_user)

@router.post("/forgot-password", response_model=ForgotPasswordResponse)
async def forgot_password(req: ForgotPasswordRequest, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(User).where(User.email == req.email.lower()))
    user = result.scalars().first()
    if not user:
        # Return generic message to prevent account enumeration
        return ForgotPasswordResponse(
            message="If your email is registered, password reset instructions have been prepared."
        )
    reset_token = create_access_token(data={"sub": user.id, "purpose": "reset"}, expires_delta=timedelta(hours=1))
    return ForgotPasswordResponse(
        message="Password reset link prepared successfully.",
        reset_token=reset_token
    )

@router.post("/reset-password")
async def reset_password(req: ResetPasswordRequest, db: AsyncSession = Depends(get_db)):
    from backend.app.auth import decode_access_token
    payload = decode_access_token(req.token)
    if not payload or payload.get("purpose") != "reset":
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid or expired reset token.")

    user_id = payload.get("sub")
    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalars().first()
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found.")

    user.hashed_password = hash_password(req.new_password)
    await db.commit()
    return {"message": "Password updated successfully. You can now log in."}
