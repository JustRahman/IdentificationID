from pydantic import BaseModel, EmailStr, field_validator


def min_password_length(v: str) -> str:
    if len(v) < 10:
        raise ValueError("Password must be at least 10 characters")
    return v


class RegisterRequest(BaseModel):
    email: EmailStr
    password: str

    _password = field_validator("password")(min_password_length)


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class GoogleAuthRequest(BaseModel):
    credential: str


class TokenResponse(BaseModel):
    access_token: str | None = None
    refresh_token: str | None = None
    token_type: str = "bearer"
    # Admins with 2-step login: no tokens yet, send mfa_token + code to /auth/login/mfa.
    mfa_required: bool = False
    mfa_token: str | None = None


class MfaLoginRequest(BaseModel):
    mfa_token: str
    code: str


class RefreshRequest(BaseModel):
    refresh_token: str


class PasswordResetRequest(BaseModel):
    email: EmailStr


class PasswordResetConfirm(BaseModel):
    token: str
    new_password: str

    _password = field_validator("new_password")(min_password_length)


class PasswordChangeRequest(BaseModel):
    current_password: str
    new_password: str

    _password = field_validator("new_password")(min_password_length)


class UserResponse(BaseModel):
    id: str
    email: str
    role: str
    is_active: bool
    email_verified_at: str | None

    class Config:
        from_attributes = True
