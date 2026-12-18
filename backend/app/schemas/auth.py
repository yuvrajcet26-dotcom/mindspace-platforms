"""Authentication, registration, OAuth, and user profile schemas."""

from __future__ import annotations

from datetime import date, datetime
from typing import Literal, Optional

from pydantic import BaseModel, EmailStr, Field, model_validator


class IndividualRegisterRequest(BaseModel):
    full_name: str = Field(..., min_length=2, max_length=150)
    username: str = Field(..., min_length=3, max_length=60, pattern=r"^[a-zA-Z0-9_.-]+$")
    email: EmailStr
    password: str = Field(..., min_length=8, max_length=128)
    confirm_password: str = Field(..., min_length=8, max_length=128)
    age: int = Field(..., ge=13, le=120)
    age_confirmed_18_plus: bool = True
    date_of_birth: Optional[date] = None
    mobile_number: Optional[str] = Field(default=None, max_length=40)
    profile_photo_url: Optional[str] = None
    preferred_language: Literal["en", "hi"] = "en"
    country: str = Field(default="India", min_length=2, max_length=100)
    accept_privacy: bool
    accept_terms: bool

    @model_validator(mode="after")
    def validate_consents_and_passwords(self) -> "IndividualRegisterRequest":
        if self.password != self.confirm_password:
            raise ValueError("Passwords do not match.")
        if not (self.accept_privacy and self.accept_terms):
            raise ValueError("You must accept both the Privacy Policy and Terms and Conditions.")
        return self


class OrganizationRegisterRequest(BaseModel):
    organization_name: str = Field(..., min_length=2, max_length=200)
    org_type: Literal["College", "University", "Educational Institution", "Other Organization"]
    institution_email: EmailStr
    contact_person: str = Field(..., min_length=2, max_length=150)
    designation: str = Field(..., min_length=2, max_length=120)
    official_contact_number: str = Field(..., min_length=7, max_length=40)
    address: str = Field(..., min_length=4, max_length=500)
    country: str = Field(..., min_length=2, max_length=100)
    state: str = Field(..., min_length=2, max_length=100)
    city: str = Field(..., min_length=2, max_length=100)
    website: Optional[str] = Field(default=None, max_length=255)
    logo_url: str = Field(..., min_length=5, description="Organization photo/logo is mandatory.")
    sender_email: Optional[EmailStr] = None
    org_otp_verified_token: Optional[str] = None
    password: str = Field(..., min_length=8, max_length=128)
    confirm_password: str = Field(..., min_length=8, max_length=128)
    accept_privacy: bool
    accept_terms: bool

    @model_validator(mode="after")
    def validate_org(self) -> "OrganizationRegisterRequest":
        if self.password != self.confirm_password:
            raise ValueError("Passwords do not match.")
        if not (self.accept_privacy and self.accept_terms):
            raise ValueError("You must accept both the Privacy Policy and Terms and Conditions.")
        return self


class OrgMemberRegisterRequest(BaseModel):
    full_name: str = Field(..., min_length=2, max_length=150)
    username: str = Field(..., min_length=3, max_length=60, pattern=r"^[a-zA-Z0-9_.-]+$")
    email: EmailStr
    password: str = Field(..., min_length=8, max_length=128)
    confirm_password: str = Field(..., min_length=8, max_length=128)
    role: Literal["student", "professor"] = "student"
    organization_id: Optional[str] = None
    organization_code: Optional[str] = Field(default=None, max_length=32)
    invitation_token: Optional[str] = Field(default=None, max_length=255)
    department: Optional[str] = Field(default="General", max_length=120)
    mentoring_class: Optional[str] = Field(default=None, max_length=150)
    org_subrole: Optional[str] = Field(default=None, max_length=100)
    date_of_birth: Optional[date] = None
    mobile_number: Optional[str] = Field(default=None, max_length=40)
    profile_photo_url: Optional[str] = None
    preferred_language: Literal["en", "hi"] = "en"
    country: str = Field(default="India", max_length=100)
    age: int = Field(default=20, ge=13, le=120)
    accept_privacy: bool
    accept_terms: bool

    @model_validator(mode="after")
    def validate_member(self) -> "OrgMemberRegisterRequest":
        if self.password != self.confirm_password:
            raise ValueError("Passwords do not match.")
        if not (self.accept_privacy and self.accept_terms):
            raise ValueError("You must accept both the Privacy Policy and Terms and Conditions.")
        if not (self.organization_code or self.invitation_token):
            raise ValueError("Please enter your Organization Code or invitation token.")
        if self.role == "professor":
            if not (self.profile_photo_url and self.profile_photo_url.strip()):
                raise ValueError("Profile picture is mandatory for professors.")
            if not (self.mentoring_class and self.mentoring_class.strip()):
                raise ValueError("Please specify the class you are mentoring.")
            if not (self.org_subrole and self.org_subrole.strip()):
                raise ValueError("Please select your role in the organization (e.g., Counselor or Mentor).")
        return self


class LoginRequest(BaseModel):
    email_or_username: str = Field(..., min_length=3, max_length=255)
    password: str = Field(..., min_length=1, max_length=128)


class RefreshRequest(BaseModel):
    refresh_token: str


class ForgotPasswordRequest(BaseModel):
    email: EmailStr


class ResetPasswordRequest(BaseModel):
    token: str = Field(..., min_length=10)
    new_password: str = Field(..., min_length=8, max_length=128)
    confirm_password: str = Field(..., min_length=8, max_length=128)

    @model_validator(mode="after")
    def validate_match(self) -> "ResetPasswordRequest":
        if self.new_password != self.confirm_password:
            raise ValueError("Passwords do not match.")
        return self


class VerifyEmailRequest(BaseModel):
    token: str = Field(..., min_length=10)


class OrgSendOtpRequest(BaseModel):
    institution_email: EmailStr
    organization_name: Optional[str] = Field(default=None, max_length=200)


class OrgVerifyOtpRequest(BaseModel):
    institution_email: EmailStr
    otp_code: str = Field(..., min_length=4, max_length=12)


ORG_MEMBER_ROLES = Literal[
    "individual",
    "student",
    "professor",
    "mentor",
    "doctor",
    "counselor",
    "hod",
    "principal",
    "org_admin",
]


class SendRegisterOtpRequest(BaseModel):
    email: EmailStr
    belongs_to_org: bool = True
    organization_id: Optional[str] = None
    organization_code: Optional[str] = None
    role: ORG_MEMBER_ROLES = "student"


class VerifyRegisterOtpRequest(BaseModel):
    email: EmailStr
    otp_code: str = Field(..., min_length=4, max_length=12)
    organization_code: Optional[str] = None


class CompleteOtpRegisterRequest(BaseModel):
    otp_verified_token: str = Field(..., min_length=10)
    full_name: str = Field(..., min_length=2, max_length=150)
    email: EmailStr
    age: int = Field(default=20, ge=13, le=120)
    age_confirmed_18_plus: bool = True
    date_of_birth: Optional[date] = None
    mobile_number: Optional[str] = Field(default=None, max_length=40)
    profile_photo_url: Optional[str] = None
    preferred_language: Literal["en", "hi"] = "en"
    country: str = Field(default="India", max_length=100)
    belongs_to_org: bool = True
    organization_id: Optional[str] = None
    organization_code: Optional[str] = None
    role: ORG_MEMBER_ROLES = "student"
    department: Optional[str] = Field(default="Computer Engineering", max_length=120)
    mentoring_class: Optional[str] = Field(default=None, max_length=150)
    org_subrole: Optional[str] = Field(default=None, max_length=100)
    experience_years: int = Field(default=4, ge=0, le=60)
    qualifications: Optional[str] = Field(default=None, max_length=255)
    accept_privacy: bool
    accept_terms: bool

    @model_validator(mode="after")
    def validate_complete(self) -> "CompleteOtpRegisterRequest":
        if not (self.accept_privacy and self.accept_terms):
            raise ValueError("You must accept both the Privacy Policy and Terms and Conditions.")
        if self.belongs_to_org and self.role == "individual":
            self.role = "student"
        if not self.belongs_to_org:
            self.role = "individual"
        if self.role in {"professor", "doctor", "counselor", "hod", "principal"}:
            if not (self.profile_photo_url and self.profile_photo_url.strip()):
                raise ValueError(f"Profile picture is mandatory for {self.role}s.")
        if self.role == "professor":
            if not (self.mentoring_class and self.mentoring_class.strip()):
                raise ValueError("Please specify the class you are mentoring.")
        return self


class OAuthExchangeRequest(BaseModel):
    code: str = Field(..., min_length=10)


class UserProfileResponse(BaseModel):
    id: str
    full_name: str
    username: str
    application_id: Optional[str] = None
    email: str
    role: str
    designation: Optional[str] = None
    is_primary_owner: bool = False
    is_app_team: bool = False
    preferred_language: str
    country: str
    age: Optional[int] = None
    date_of_birth: Optional[date] = None
    mobile_number: Optional[str] = None
    profile_photo_url: Optional[str] = None
    pseudonymous_handle: str
    email_verified: bool
    is_active: bool
    oauth_provider: Optional[str] = None
    organization_id: Optional[str] = None
    organization_name: Optional[str] = None
    organization_code: Optional[str] = None
    organization_role_codes: Optional[dict] = None
    organization_is_live: bool = True
    organization_enabled_modules: Optional[list[str]] = None
    membership_status: Optional[str] = None
    mentoring_class: Optional[str] = None
    org_subrole: Optional[str] = None
    availability_status: Optional[str] = None
    trusted_contact_name: Optional[str] = None
    trusted_contact_phone: Optional[str] = None
    created_at: datetime


class AuthSessionResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    user: UserProfileResponse
    verification_mail_status: Optional[dict] = None
