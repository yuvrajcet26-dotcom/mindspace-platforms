import React, { useEffect, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { AlertCircle, Building2, CheckCircle2, Mail, ShieldCheck, UserCheck, UserPlus, X } from "lucide-react";
import { apiRequest } from "../api/client";
import { UserProfile, useAuth } from "../context/AuthContext";
import { PhotoInput } from "./PhotoInput";

export type AuthTab = "signin" | "register" | "organization" | "recovery";

function redirectByRole(role: string): string {
  if (role === "app_admin") return "/app-admin";
  if (role === "org_admin") return "/org/admin";
  if (role === "principal") return "/principal";
  if (role === "hod") return "/hod";
  if (role === "professor" || role === "mentor") return "/professor";
  if (role === "student") return "/student";
  if (role === "counselor" || role === "doctor") return "/counselor/portal";
  return "/dashboard";
}

function GoogleSvg() {
  return (
    <svg className="w-5 h-5" viewBox="0 0 24 24" aria-hidden="true">
      <path fill="#EA4335" d="M12 5.38c1.62 0 3.06.56 4.21 1.64l3.15-3.15C17.45 2.09 14.97 1 12 1 7.7 1 3.99 3.47 2.18 7.07l3.66 2.84c.87-2.6 3.3-4.53 6.16-4.53z" />
      <path fill="#4285F4" d="M23.49 12.27c0-.79-.07-1.54-.19-2.27H12v4.51h6.47c-.29 1.48-1.14 2.73-2.4 3.58v3h3.86c2.26-2.09 3.56-5.17 3.56-8.82z" />
      <path fill="#FBBC05" d="M5.84 14.09c-.22-.66-.35-1.36-.35-2.09s.13-1.43.35-2.09V7.07H2.18C1.43 8.55 1 10.22 1 12s.43 3.45 1.18 4.93l3.66-2.84z" />
      <path fill="#34A853" d="M12 23c3.24 0 5.95-1.08 7.93-2.91l-3.86-3c-1.08.72-2.45 1.16-4.07 1.16-3.13 0-5.78-2.11-6.73-4.96H1.51v3.09C3.32 20.43 7.36 23 12 23z" />
    </svg>
  );
}

function MicrosoftSvg() {
  return (
    <svg className="w-5 h-5" viewBox="0 0 24 24" aria-hidden="true">
      <rect x="2" y="2" width="9.5" height="9.5" fill="#F25022" />
      <rect x="12.5" y="2" width="9.5" height="9.5" fill="#7FBA00" />
      <rect x="2" y="12.5" width="9.5" height="9.5" fill="#00A4EF" />
      <rect x="12.5" y="12.5" width="9.5" height="9.5" fill="#FFB900" />
    </svg>
  );
}

function GitHubSvg() {
  return (
    <svg className="w-5 h-5 text-[#182B55]" fill="currentColor" viewBox="0 0 24 24" aria-hidden="true">
      <path
        fillRule="evenodd"
        clipRule="evenodd"
        d="M12 2C6.477 2 2 6.484 2 12.017c0 4.425 2.865 8.18 6.839 9.504.5.092.682-.217.682-.483 0-.237-.008-.868-.013-1.703-2.782.605-3.369-1.343-3.369-1.343-.454-1.158-1.11-1.466-1.11-1.466-.908-.62.069-.608.069-.608 1.003.07 1.53 1.032 1.53 1.032.892 1.53 2.341 1.088 2.91.832.092-.647.35-1.088.636-1.338-2.22-.253-4.555-1.113-4.555-4.951 0-1.093.39-1.988 1.029-2.688-.103-.253-.446-1.272.098-2.65 0 0 .84-.27 2.75 1.026A9.564 9.564 0 0112 6.844c.85.004 1.705.115 2.504.337 1.909-1.296 2.747-1.027 2.747-1.027.546 1.379.202 2.398.1 2.651.64.7 1.028 1.595 1.028 2.688 0 3.848-2.339 4.695-4.566 4.943.359.309.678.92.678 1.855 0 1.338-.012 2.419-.012 2.747 0 .268.18.58.688.482A10.019 10.019 0 0022 12.017C22 6.484 17.522 2 12 2z"
      />
    </svg>
  );
}

export function OAuthTileGrid({ onError }: { onError: (msg: string) => void }) {
  const [providerStatus, setProviderStatus] = useState<Record<string, { configured: boolean; redirect_uri: string }>>({});
  const [busy, setBusy] = useState<string | null>(null);

  useEffect(() => {
    apiRequest<{ providers: Record<string, { configured: boolean; redirect_uri: string }> }>("/auth/oauth/providers")
      .then((res) => setProviderStatus(res.providers))
      .catch(() => {});
  }, []);

  const handleOAuth = async (provider: "google" | "microsoft" | "github") => {
    setBusy(provider);
    onError("");
    try {
      const res = await apiRequest<{ authorization_url: string }>(`/auth/oauth/${provider}/start`);
      window.location.href = res.authorization_url;
    } catch (err: any) {
      const redirect = providerStatus[provider]?.redirect_uri;
      onError(
        err.message ||
          `${provider.toUpperCase()} OAuth is not configured yet.${redirect ? ` Redirect URI: ${redirect}` : ""}`
      );
    } finally {
      setBusy(null);
    }
  };

  return (
    <div className="grid grid-cols-3 gap-2.5">
      <button type="button" disabled={busy === "google"} onClick={() => handleOAuth("google")} className="flex flex-col items-center justify-center gap-1 py-2.5 px-3 rounded-2xl border border-[#E7E9EF] bg-white hover:bg-[#E8E0F5]/40 transition">
        <GoogleSvg />
        <span className="text-[11px] font-semibold text-[#454B59]">Google</span>
      </button>
      <button type="button" disabled={busy === "microsoft"} onClick={() => handleOAuth("microsoft")} className="flex flex-col items-center justify-center gap-1 py-2.5 px-3 rounded-2xl border border-[#E7E9EF] bg-white hover:bg-[#E5EFFB]/60 transition">
        <MicrosoftSvg />
        <span className="text-[11px] font-semibold text-[#454B59]">Microsoft</span>
      </button>
      <button type="button" disabled={busy === "github"} onClick={() => handleOAuth("github")} className="flex flex-col items-center justify-center gap-1 py-2.5 px-3 rounded-2xl border border-[#E7E9EF] bg-white hover:bg-[#E7E9EF]/60 transition">
        <GitHubSvg />
        <span className="text-[11px] font-semibold text-[#454B59]">GitHub</span>
      </button>
    </div>
  );
}

interface AccountAccessCardProps {
  initialTab?: AuthTab;
  onClose?: () => void;
  defaultMemberMode?: boolean;
  defaultInviteToken?: string;
  defaultRole?: "student" | "professor";
}

function DevOutboxPreviewBox({
  label,
  email,
  tall = false,
}: {
  label: string;
  email: any;
  tall?: boolean;
}) {
  if (!email) return null;
  return (
    <div className="rounded-xl bg-[#FFF2CC]/80 border border-[#F0D98A] p-2.5 text-[11px] text-[#182B55] space-y-2">
      <div className="flex items-center justify-between gap-2">
        <strong>{label}</strong>
        <span className="text-[10px] font-semibold text-[#454B59] truncate">{email.subject}</span>
      </div>
      {email.body_html ? (
        <iframe
          title={label}
          sandbox=""
          srcDoc={email.body_html}
          className={`w-full rounded-xl border border-[#E7E9EF] bg-white ${tall ? "h-80" : "h-64"}`}
        />
      ) : (
        <pre className="whitespace-pre-wrap text-[10px]">{email.body_text}</pre>
      )}
    </div>
  );
}

export function AccountAccessCard({
  initialTab = "signin",
  onClose,
  defaultMemberMode = false,
  defaultInviteToken = "",
  defaultRole = "student",
}: AccountAccessCardProps) {
  const { setSession } = useAuth();
  const navigate = useNavigate();
  const [tab, setTab] = useState<AuthTab>(initialTab);
  const [loginPortalType, setLoginPortalType] = useState<"org" | "platform">("org");
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const [loading, setLoading] = useState(false);

  const [publicOrgs, setPublicOrgs] = useState<any[]>([]);
  const [allApiKeysActive, setAllApiKeysActive] = useState<boolean>(false);
  useEffect(() => {
    apiRequest<any[]>("/organizations/public").then(setPublicOrgs).catch(() => {});
    apiRequest<{ all_api_keys_active?: boolean }>("/auth/oauth/providers")
      .then((res) => setAllApiKeysActive(Boolean(res.all_api_keys_active)))
      .catch(() => {});
  }, []);

  // Sign-In State
  const [identifier, setIdentifier] = useState("");
  const [loginPassword, setLoginPassword] = useState("");

  // Individual vs Belongs to Organization Create Account State (3-Step OTP + College Code + Details)
  const [belongsToOrg, setBelongsToOrg] = useState<boolean>(defaultMemberMode);
  const [regStep, setRegStep] = useState<1 | 2 | 3 | 4>(1);
  const [otpCode, setOtpCode] = useState("");
  const [otpVerifiedToken, setOtpVerifiedToken] = useState("");
  const [regEmailPreview, setRegEmailPreview] = useState<any[]>([]);
  const [regSenderInfo, setRegSenderInfo] = useState<{ orgName: string; sender: string; mode: string } | null>(null);
  const [createdCreds, setCreatedCreds] = useState<any>(null);
  const [reg, setReg] = useState({
    full_name: "",
    email: "",
    age: 20,
    age_confirmed_18_plus: true,
    date_of_birth: "",
    mobile_number: "",
    profile_photo_url: "",
    preferred_language: "en" as "en" | "hi",
    country: "India",
    role: defaultRole as "student" | "professor" | "mentor" | "doctor" | "counselor" | "hod" | "principal" | "org_admin",
    organization_id: "",
    organization_code: "",
    invitation_token: defaultInviteToken,
    department: "Computer Engineering",
    mentoring_class: "",
    org_subrole: "Class Mentor",
    experience_years: 4,
    qualifications: "",
    accept_privacy: false,
    accept_terms: false,
  });

  // Organization State
  const [org, setOrg] = useState({
    organization_name: "",
    org_type: "College" as "College" | "University" | "Educational Institution" | "Other Organization",
    institution_email: "",
    contact_person: "",
    designation: "Dean of Student Wellbeing",
    official_contact_number: "",
    address: "",
    country: "India",
    state: "",
    city: "",
    website: "",
    logo_url: "",
    sender_email: "",
    password: "",
    confirm_password: "",
    accept_privacy: false,
    accept_terms: false,
  });
  const [orgStep, setOrgStep] = useState<1 | 2 | 3 | 4>(1);
  const [orgOtpCode, setOrgOtpCode] = useState("");
  const [orgOtpVerifiedToken, setOrgOtpVerifiedToken] = useState("");
  const [orgEmailPreview, setOrgEmailPreview] = useState<any[]>([]);
  const [orgCreatedSession, setOrgCreatedSession] = useState<{ access_token: string; refresh_token: string; user: UserProfile } | null>(null);
  const [orgCreatedCode, setOrgCreatedCode] = useState<string | null>(null);

  // Recovery State
  const [recEmail, setRecEmail] = useState("");
  const [recToken, setRecToken] = useState("");
  const [recPassword, setRecPassword] = useState("");
  const [recConfirm, setRecConfirm] = useState("");
  const [outboxPreview, setOutboxPreview] = useState<any[]>([]);

  const afterLogin = (user: UserProfile) => {
    if (onClose) onClose();
    navigate(redirectByRole(user.role));
  };

  const submitSignIn = async (e: React.FormEvent) => {
    e.preventDefault();
    await performSignIn(identifier, loginPassword);
  };

  const performSignIn = async (emailOrId: string, pass: string) => {
    setError("");
    setLoading(true);
    try {
      const res = await apiRequest<{ access_token: string; refresh_token: string; user: UserProfile }>("/auth/login", {
        method: "POST",
        body: JSON.stringify({ email_or_username: emailOrId, password: pass }),
      });
      setSession(res.access_token, res.refresh_token, res.user);
      afterLogin(res.user);
    } catch (err: any) {
      setError(err.message || "Sign in failed.");
    } finally {
      setLoading(false);
    }
  };

  const sendRegOtp = async () => {
    setError("");
    setNotice("");
    if (!reg.email.trim()) {
      setError("Please enter your email address first.");
      return;
    }
    if (belongsToOrg) {
      if (!reg.organization_id) {
        setError("Please select your registered college/organization.");
        return;
      }
      if (!reg.organization_code.trim()) {
        setError("Please enter your College / Organization Code before sending OTP.");
        return;
      }
    }
    setLoading(true);
    try {
      const res = await apiRequest<any>("/auth/register/send-otp", {
        method: "POST",
        body: JSON.stringify({
          email: reg.email.trim().toLowerCase(),
          belongs_to_org: belongsToOrg,
          organization_id: belongsToOrg ? reg.organization_id : null,
          organization_code: belongsToOrg ? reg.organization_code.trim().toUpperCase() : null,
          role: belongsToOrg ? reg.role : "individual",
        }),
      });
      setRegSenderInfo({
        orgName: res.organization_name,
        sender: res.sender_email,
        mode: res.delivery?.mode || "local_outbox",
      });
      setNotice(`6-digit OTP sent to ${res.email} by ${res.organization_name} (${res.sender_email}).`);
      if (res.delivery?.mode === "local_outbox") {
        const prev = await apiRequest<any[]>(`/auth/outbox/dev-preview?email=${encodeURIComponent(res.email)}`).catch(() => []);
        setRegEmailPreview(prev);
      } else {
        setRegEmailPreview([]);
      }
      setRegStep(2);
    } catch (err: any) {
      setError(err.message || "Could not send verification OTP.");
    } finally {
      setLoading(false);
    }
  };

  const verifyRegOtp = async () => {
    setError("");
    setNotice("");
    if (!otpCode.trim()) {
      setError("Enter the 6-digit OTP from your email.");
      return;
    }
    setLoading(true);
    try {
      const res = await apiRequest<any>("/auth/register/verify-otp", {
        method: "POST",
        body: JSON.stringify({
          email: reg.email.trim().toLowerCase(),
          otp_code: otpCode.trim(),
          organization_code: belongsToOrg ? reg.organization_code.trim().toUpperCase() : null,
        }),
      });
      setOtpVerifiedToken(res.otp_verified_token);
      setNotice("Email & College Code verified! Now submit your details to receive your MindSpace ID and Default Password.");
      setRegStep(3);
    } catch (err: any) {
      setError(err.message || "Invalid or expired OTP.");
    } finally {
      setLoading(false);
    }
  };

  const submitRegister = async (e: React.FormEvent) => {
    e.preventDefault();
    setError("");
    setNotice("");
    if (!otpVerifiedToken) {
      setError("Please complete Email OTP verification first.");
      setRegStep(1);
      return;
    }
    if (!reg.accept_privacy || !reg.accept_terms) {
      setError("Please accept both Privacy Policy and Terms & Conditions.");
      return;
    }
    if (belongsToOrg) {
      if (["professor", "doctor", "counselor", "hod", "principal"].includes(reg.role) && !reg.profile_photo_url.trim()) {
        setError(`Profile photo is mandatory for ${reg.role}s.`);
        return;
      }
      if (reg.role === "professor" && !reg.mentoring_class.trim()) {
        setError("Please specify the class you are mentoring.");
        return;
      }
    }
    setLoading(true);
    try {
      const res = await apiRequest<any>("/auth/register/complete", {
        method: "POST",
        body: JSON.stringify({
          otp_verified_token: otpVerifiedToken,
          full_name: reg.full_name.trim(),
          email: reg.email.trim().toLowerCase(),
          age: reg.age,
          age_confirmed_18_plus: true,
          date_of_birth: reg.date_of_birth || null,
          mobile_number: reg.mobile_number || null,
          profile_photo_url: reg.profile_photo_url || null,
          preferred_language: reg.preferred_language,
          country: reg.country,
          belongs_to_org: belongsToOrg,
          organization_id: belongsToOrg ? reg.organization_id : null,
          organization_code: belongsToOrg ? reg.organization_code.trim().toUpperCase() : null,
          role: belongsToOrg ? reg.role : "individual",
          department: reg.department,
          mentoring_class: reg.role === "professor" ? reg.mentoring_class : null,
          org_subrole: reg.role === "professor" ? reg.org_subrole : null,
          experience_years: Number(reg.experience_years) || 4,
          qualifications: reg.qualifications || null,
          accept_privacy: reg.accept_privacy,
          accept_terms: reg.accept_terms,
        }),
      });
      setSession(res.access_token, res.refresh_token, res.user);
      setCreatedCreds(res);
      if (res.verification_mail_status?.mode === "local_outbox") {
        const prev = await apiRequest<any[]>(`/auth/outbox/dev-preview?email=${encodeURIComponent(res.email_sent_to)}`).catch(() => []);
        setRegEmailPreview(prev);
      }
      setRegStep(4);
    } catch (err: any) {
      setError(err.message || "Registration failed.");
    } finally {
      setLoading(false);
    }
  };

  const sendOrgOtp = async () => {
    setError("");
    setNotice("");
    if (!org.institution_email.trim()) {
      setError("Please enter your Official Institution Email first.");
      return;
    }
    setLoading(true);
    try {
      const res = await apiRequest<any>("/auth/register/org/send-otp", {
        method: "POST",
        body: JSON.stringify({
          institution_email: org.institution_email.trim().toLowerCase(),
          organization_name: org.organization_name.trim() || null,
        }),
      });
      setNotice(`6-digit OTP sent to ${res.institution_email} to verify your organization.`);
      if (res.delivery?.mode === "local_outbox") {
        const prev = await apiRequest<any[]>(`/auth/outbox/dev-preview?email=${encodeURIComponent(res.institution_email)}`).catch(() => []);
        setOrgEmailPreview(prev);
      } else {
        setOrgEmailPreview([]);
      }
      setOrgStep(2);
    } catch (err: any) {
      setError(err.message || "Could not send organization verification OTP.");
    } finally {
      setLoading(false);
    }
  };

  const verifyOrgOtp = async () => {
    setError("");
    setNotice("");
    if (!orgOtpCode.trim()) {
      setError("Enter the 6-digit OTP sent to your organization email.");
      return;
    }
    setLoading(true);
    try {
      const res = await apiRequest<any>("/auth/register/org/verify-otp", {
        method: "POST",
        body: JSON.stringify({
          institution_email: org.institution_email.trim().toLowerCase(),
          otp_code: orgOtpCode.trim(),
        }),
      });
      setOrgOtpVerifiedToken(res.org_otp_verified_token);
      setNotice("Organization email verified! Now complete the remaining institution details below.");
      setOrgStep(3);
    } catch (err: any) {
      setError(err.message || "Invalid or expired OTP.");
    } finally {
      setLoading(false);
    }
  };

  const submitOrg = async (e: React.FormEvent) => {
    e.preventDefault();
    setError("");
    setNotice("");
    if (!orgOtpVerifiedToken) {
      setError("Please verify your organization email via OTP first.");
      setOrgStep(1);
      return;
    }
    if (!org.logo_url.trim()) {
      setError("Organization profile photo / logo is mandatory.");
      return;
    }
    if (org.password !== org.confirm_password) {
      setError("Passwords do not match.");
      return;
    }
    if (!org.accept_privacy || !org.accept_terms) {
      setError("Please accept both Privacy Policy and Terms & Conditions.");
      return;
    }
    setLoading(true);
    try {
      const res = await apiRequest<{ access_token: string; refresh_token: string; user: UserProfile; verification_mail_status?: any }>(
        "/auth/register/organization",
        {
          method: "POST",
          body: JSON.stringify({
            ...org,
            institution_email: org.institution_email.trim().toLowerCase(),
            org_otp_verified_token: orgOtpVerifiedToken,
            website: org.website || null,
            sender_email: org.sender_email || null,
          }),
        }
      );
      setOrgCreatedCode(res.user.organization_code || null);
      setSession(res.access_token, res.refresh_token, res.user);
      setOrgCreatedSession(res);
      if (res.verification_mail_status?.mode === "local_outbox") {
        const prev = await apiRequest<any[]>(`/auth/outbox/dev-preview?email=${encodeURIComponent(org.institution_email.trim().toLowerCase())}`).catch(() => []);
        setOrgEmailPreview(prev);
      }
      setOrgStep(4);
    } catch (err: any) {
      setError(err.message || "Organization registration failed.");
    } finally {
      setLoading(false);
    }
  };

  const sendRecoveryCode = async () => {
    if (!recEmail) {
      setError("Enter your registered email first.");
      return;
    }
    setError("");
    const res = await apiRequest<{ message: string; delivery_mode: string }>("/auth/forgot-password", {
      method: "POST",
      body: JSON.stringify({ email: recEmail }),
    });
    setNotice(`${res.message} (Delivery: ${res.delivery_mode})`);
    if (res.delivery_mode === "local_outbox") {
      const prev = await apiRequest<any[]>(`/auth/outbox/dev-preview?email=${encodeURIComponent(recEmail)}`).catch(() => []);
      setOutboxPreview(prev);
    }
  };

  const submitReset = async (e: React.FormEvent) => {
    e.preventDefault();
    setError("");
    try {
      const res = await apiRequest<{ message: string }>("/auth/reset-password", {
        method: "POST",
        body: JSON.stringify({ token: recToken, new_password: recPassword, confirm_password: recConfirm }),
      });
      setNotice(res.message);
      setTab("signin");
    } catch (err: any) {
      setError(err.message || "Could not reset password.");
    }
  };

  const tabs: Array<{ id: AuthTab; label: string }> = [
    { id: "signin", label: "Sign In" },
    { id: "register", label: "Create Account" },
    { id: "organization", label: "Organization" },
    { id: "recovery", label: "Recovery" },
  ];

  return (
    <div className="bg-[#FFFDF9] border border-[#E7E9EF] rounded-3xl max-w-xl w-full p-6 sm:p-7 shadow-xl relative">
      <div className="flex items-center justify-between mb-4">
        <div className="flex items-center gap-2.5">
          <img src="/mindspace-poster-logo.png" alt="MINDSPACE logo" className="h-8 w-8 rounded-lg object-cover border border-[#E7E9EF]" />
          <h2 className="text-lg sm:text-xl font-bold text-[#182B55]">MindSpace Account Access</h2>
        </div>
        {onClose && (
          <button type="button" onClick={onClose} className="p-1.5 rounded-xl hover:bg-[#E8E0F5] text-[#454B59]" aria-label="Close">
            <X className="h-5 w-5" />
          </button>
        )}
      </div>

      <div className="grid grid-cols-4 gap-1.5 mb-5 bg-[#E8E0F5]/55 p-1 rounded-2xl">
        {tabs.map((t) => (
          <button
            key={t.id}
            type="button"
            onClick={() => {
              setTab(t.id);
              setError("");
              setNotice("");
            }}
            className={`py-2 px-2 rounded-xl text-[11px] sm:text-xs font-semibold transition ${
              tab === t.id ? "bg-white text-[#182B55] shadow-sm" : "text-[#454B59] hover:text-[#182B55]"
            }`}
          >
            {t.label}
          </button>
        ))}
      </div>

      {error && (
        <div className="mb-4 rounded-2xl bg-[#F8E5EF] border border-[#B8A4D9]/40 p-3 text-xs text-[#182B55] flex gap-2">
          <AlertCircle className="h-4 w-4 shrink-0 mt-0.5" />
          <span>{error}</span>
        </div>
      )}
      {notice && (
        <div className="mb-4 rounded-2xl bg-[#E4F1E5] p-3 text-xs text-[#182B55] flex gap-2">
          <CheckCircle2 className="h-4 w-4 shrink-0 mt-0.5" />
          <span>{notice}</span>
        </div>
      )}
      {orgCreatedCode && tab !== "organization" && (
        <div className="mb-4 rounded-2xl bg-[#E4F1E5] p-3.5 text-xs text-[#182B55] space-y-1">
          <div className="font-bold flex items-center gap-1.5"><Mail className="h-4 w-4" /> Organization Registered & Emailed!</div>
          <div>Your Unique Organization Code: <strong className="font-mono text-sm">{orgCreatedCode}</strong></div>
        </div>
      )}

      {/* TAB 1: SIGN IN (With Separate Organization Roles vs Platform Care Team Login Switcher) */}
      {tab === "signin" && (
        <form onSubmit={submitSignIn} className="space-y-3.5">
          <div className="grid grid-cols-2 gap-1.5 p-1 rounded-xl bg-[#E5EFFB]/65 text-xs">
            <button
              type="button"
              onClick={() => setLoginPortalType("org")}
              className={`py-1.5 rounded-lg font-bold ${loginPortalType === "org" ? "bg-white text-[#182B55] shadow-sm" : "text-[#454B59]"}`}
            >
              Campus Organization Login
            </button>
            <button
              type="button"
              onClick={() => setLoginPortalType("platform")}
              className={`py-1.5 rounded-lg font-bold ${loginPortalType === "platform" ? "bg-white text-[#182B55] shadow-sm" : "text-[#454B59]"}`}
            >
              Individual & App Care Team
            </button>
          </div>

          <input
            required
            value={identifier}
            onChange={(e) => setIdentifier(e.target.value)}
            placeholder="Email, Username, or MindSpace ID (MindSpace_...)"
            className="w-full rounded-xl border border-[#E7E9EF] bg-white px-3.5 py-2.5 text-sm"
          />
          <input
            required
            type="password"
            value={loginPassword}
            onChange={(e) => setLoginPassword(e.target.value)}
            placeholder="Password"
            className="w-full rounded-xl border border-[#E7E9EF] bg-white px-3.5 py-2.5 text-sm"
          />
          <button type="submit" disabled={loading} className="w-full btn-primary py-2.5">
            {loading ? "Signing in..." : "Sign In"}
          </button>

          <div className="relative text-center text-[11px] text-[#454B59] py-1">
            <span className="bg-[#FFFDF9] px-3 relative z-10">or continue with</span>
            <div className="border-t border-[#E7E9EF] absolute inset-x-0 top-1/2" />
          </div>

          <OAuthTileGrid onError={setError} />

          {!allApiKeysActive && loginPortalType === "org" && (
            <div className="rounded-2xl bg-[#E5EFFB]/60 p-3 space-y-1.5">
              <div className="text-[11px] font-bold text-[#182B55]">
                Campus Sandbox Preview Accounts — 1-Click Instant Login (Auto-Hidden When Live API Keys Are Active)
              </div>
              <div className="flex flex-wrap gap-1.5">
                {[
                  ["Student", "student@horizon-demo.edu"],
                  ["Professor", "professor@horizon-demo.edu"],
                  ["HOD", "hod@horizon-demo.edu"],
                  ["Principal", "principal@horizon-demo.edu"],
                  ["Org Admin", "admin@horizon-demo.edu"],
                  ["Counselor", "counselor@mindspace.demo"],
                  ["Doctor", "doctor@mindspace.demo"],
                  ["Individual", "individual@mindspace.demo"],
                ].map(([label, email]) => (
                  <button
                    key={label}
                    type="button"
                    disabled={loading}
                    onClick={() => {
                      setIdentifier(email);
                      setLoginPassword("MindSpaceDemo!2026");
                      performSignIn(email, "MindSpaceDemo!2026");
                    }}
                    className="rounded-xl bg-white border border-[#E7E9EF] px-2.5 py-1 text-[11px] font-semibold text-[#182B55] hover:bg-[#E8E0F5] transition"
                  >
                    {label}
                  </button>
                ))}
              </div>
            </div>
          )}
        </form>
      )}

      {/* TAB 2: CREATE ACCOUNT — 3-Step Flow: (1) College Code + Email -> Send OTP, (2) Verify OTP, (3) Details -> Auto ID & Default Password */}
      {tab === "register" && (
        <div className="space-y-3 max-h-[68vh] overflow-y-auto pr-1">
          <div className="grid grid-cols-3 gap-1.5 text-[11px] font-bold">
            {[
              [1, "1. College & Email"],
              [2, "2. Enter OTP"],
              [3, "3. Submit Details"],
            ].map(([n, label]) => (
              <div
                key={n}
                className={`rounded-xl px-2 py-1.5 text-center border ${
                  regStep === n
                    ? "bg-[#182B55] text-white border-[#182B55]"
                    : regStep > (n as number)
                    ? "bg-[#E4F1E5] text-[#166534] border-[#9ED5A2]"
                    : "bg-white text-[#454B59] border-[#E7E9EF]"
                }`}
              >
                {label}
              </div>
            ))}
          </div>

          {regStep === 1 && (
            <div className="space-y-3">
              <div className="rounded-2xl bg-[#E8E0F5]/45 p-3 space-y-2">
                <div className="text-xs font-bold text-[#182B55] flex items-center gap-1.5">
                  <UserCheck className="h-4 w-4" /> Select Account Pathway
                </div>
                <div className="grid grid-cols-2 gap-2">
                  <button
                    type="button"
                    onClick={() => setBelongsToOrg(false)}
                    className={`py-2 px-3 rounded-xl text-xs font-bold border transition ${
                      !belongsToOrg ? "bg-[#182B55] text-white border-[#182B55]" : "bg-white text-[#182B55] border-[#E7E9EF]"
                    }`}
                  >
                    Individual (No Org)
                  </button>
                  <button
                    type="button"
                    onClick={() => setBelongsToOrg(true)}
                    className={`py-2 px-3 rounded-xl text-xs font-bold border transition ${
                      belongsToOrg ? "bg-[#182B55] text-white border-[#182B55]" : "bg-white text-[#182B55] border-[#E7E9EF]"
                    }`}
                  >
                    Belongs to Organization
                  </button>
                </div>
              </div>

              {belongsToOrg && (
                <div className="rounded-2xl bg-[#E5EFFB]/60 p-3 space-y-2.5">
                  <div>
                    <label className="block text-[11px] font-bold text-[#182B55] mb-1">Select College / Organization *</label>
                    <select
                      value={reg.organization_id}
                      onChange={(e) => setReg({ ...reg, organization_id: e.target.value })}
                      className="w-full rounded-xl border border-[#E7E9EF] bg-white px-3 py-2 text-sm"
                    >
                      <option value="">-- Choose Registered Organization --</option>
                      {publicOrgs.map((o) => (
                        <option key={o.id} value={o.id}>
                          {o.name} ({o.city}, {o.country})
                        </option>
                      ))}
                    </select>
                  </div>
                  <div className="grid sm:grid-cols-2 gap-2.5">
                    <input
                      required
                      placeholder="Enter Role / College Code BEFORE OTP *"
                      value={reg.organization_code}
                      onChange={(e) => setReg({ ...reg, organization_code: e.target.value.toUpperCase() })}
                      className="rounded-xl border border-[#E7E9EF] bg-white px-3 py-2 text-sm font-mono"
                    />
                    <select
                      value={reg.role}
                      onChange={(e) => setReg({ ...reg, role: e.target.value as any })}
                      className="rounded-xl border border-[#E7E9EF] bg-white px-3 py-2 text-sm"
                    >
                      <option value="student">Student (Student Code)</option>
                      <option value="professor">Professor / Mentor (Professor Code)</option>
                      <option value="mentor">Mentor (Mentor Code)</option>
                      <option value="doctor">Doctor (Doctor Code)</option>
                      <option value="counselor">Counselor (Counselor Code)</option>
                      <option value="hod">HOD (HOD Code)</option>
                      <option value="principal">Principal (Principal Code)</option>
                      <option value="org_admin">Organization Admin (Admin Code)</option>
                    </select>
                  </div>
                </div>
              )}

              <div>
                <label className="block text-[11px] font-bold text-[#182B55] mb-1">
                  Your Email Address (OTP will be sent by {belongsToOrg ? "your Organization Email" : "MindSpace"}) *
                </label>
                <div className="flex gap-2">
                  <input
                    required
                    type="email"
                    placeholder="student@college.edu"
                    value={reg.email}
                    onChange={(e) => setReg({ ...reg, email: e.target.value })}
                    className="flex-1 rounded-xl border border-[#E7E9EF] bg-white px-3.5 py-2.5 text-sm"
                  />
                  <button type="button" disabled={loading} onClick={sendRegOtp} className="btn-primary text-xs px-4">
                    {loading ? "Sending..." : "Send OTP"}
                  </button>
                </div>
              </div>
              <OAuthTileGrid onError={setError} />
            </div>
          )}

          {regStep === 2 && (
            <div className="space-y-3 rounded-2xl bg-[#E5EFFB]/55 p-4">
              <div className="text-xs text-[#182B55]">
                <strong>Verify Email via OTP:</strong> Sent to <strong>{reg.email}</strong> from{" "}
                <strong>{regSenderInfo?.sender}</strong> ({regSenderInfo?.orgName}).
              </div>
              {belongsToOrg && (
                <div>
                  <label className="block text-[11px] font-bold text-[#182B55] mb-1">College Code (Verified Before OTP) *</label>
                  <input
                    value={reg.organization_code}
                    onChange={(e) => setReg({ ...reg, organization_code: e.target.value.toUpperCase() })}
                    className="w-full rounded-xl border border-[#E7E9EF] bg-white px-3 py-2 text-sm font-mono"
                  />
                </div>
              )}
              <div>
                <label className="block text-[11px] font-bold text-[#182B55] mb-1">Enter 6-Digit Email OTP *</label>
                <div className="flex gap-2">
                  <input
                    placeholder="6-digit OTP"
                    value={otpCode}
                    onChange={(e) => setOtpCode(e.target.value)}
                    className="flex-1 rounded-xl border border-[#E7E9EF] bg-white px-3.5 py-2.5 text-sm font-mono tracking-widest"
                  />
                  <button type="button" disabled={loading} onClick={verifyRegOtp} className="btn-primary text-xs px-4">
                    {loading ? "Verifying..." : "Verify OTP"}
                  </button>
                </div>
              </div>
              <DevOutboxPreviewBox label="Dev Local Outbox OTP Preview:" email={regEmailPreview[0]} />
              <button type="button" onClick={() => setRegStep(1)} className="text-xs underline text-[#454B59]">
                ← Change Email or College Code
              </button>
            </div>
          )}

          {regStep === 3 && (
            <form onSubmit={submitRegister} className="space-y-2.5">
              <div className="rounded-xl bg-[#E4F1E5] px-3 py-2 text-[11px] font-bold text-[#166534]">
                ✓ Email ({reg.email}) Verified {belongsToOrg ? `• Org Code (${reg.organization_code}) Verified` : ""}
              </div>

              <div className="grid sm:grid-cols-2 gap-2.5">
                <input required placeholder="Full Name *" value={reg.full_name} onChange={(e) => setReg({ ...reg, full_name: e.target.value })} className="rounded-xl border border-[#E7E9EF] bg-white px-3 py-2 text-sm" />
                <input placeholder="Mobile Number" value={reg.mobile_number} onChange={(e) => setReg({ ...reg, mobile_number: e.target.value })} className="rounded-xl border border-[#E7E9EF] bg-white px-3 py-2 text-sm" />
              </div>

              {belongsToOrg && (
                <input
                  placeholder="Department (e.g. Computer Engineering)"
                  value={reg.department}
                  onChange={(e) => setReg({ ...reg, department: e.target.value })}
                  className="w-full rounded-xl border border-[#E7E9EF] bg-white px-3 py-2 text-sm"
                />
              )}

              {belongsToOrg && reg.role === "professor" && (
                <div className="grid sm:grid-cols-2 gap-2.5">
                  <input required placeholder="Class You Are Mentoring *" value={reg.mentoring_class} onChange={(e) => setReg({ ...reg, mentoring_class: e.target.value })} className="rounded-xl border border-[#E7E9EF] bg-white px-3 py-2 text-sm" />
                  <select value={reg.org_subrole} onChange={(e) => setReg({ ...reg, org_subrole: e.target.value })} className="rounded-xl border border-[#E7E9EF] bg-white px-3 py-2 text-sm">
                    <option value="Class Mentor">Class Mentor</option>
                    <option value="Faculty Counselor">Faculty Counselor</option>
                    <option value="Wellbeing Mentor">Wellbeing Mentor</option>
                  </select>
                </div>
              )}

              {belongsToOrg && (reg.role === "doctor" || reg.role === "counselor") && (
                <div className="grid sm:grid-cols-2 gap-2.5">
                  <input type="number" min={0} max={60} placeholder="Experience Years" value={reg.experience_years} onChange={(e) => setReg({ ...reg, experience_years: Number(e.target.value) })} className="rounded-xl border border-[#E7E9EF] bg-white px-3 py-2 text-sm" />
                  <input placeholder="Qualifications (e.g. MBBS / M.Phil)" value={reg.qualifications} onChange={(e) => setReg({ ...reg, qualifications: e.target.value })} className="rounded-xl border border-[#E7E9EF] bg-white px-3 py-2 text-sm" />
                </div>
              )}

              <div className="grid grid-cols-3 gap-2">
                <div>
                  <label className="block text-[10px] font-semibold text-[#454B59]">Date of Birth</label>
                  <input type="date" value={reg.date_of_birth} onChange={(e) => setReg({ ...reg, date_of_birth: e.target.value })} className="w-full rounded-xl border border-[#E7E9EF] bg-white px-2.5 py-1.5 text-xs" />
                </div>
                <div>
                  <label className="block text-[10px] font-semibold text-[#454B59]">Language</label>
                  <select value={reg.preferred_language} onChange={(e) => setReg({ ...reg, preferred_language: e.target.value as any })} className="w-full rounded-xl border border-[#E7E9EF] bg-white px-2.5 py-1.5 text-xs">
                    <option value="en">English</option>
                    <option value="hi">हिन्दी</option>
                  </select>
                </div>
                <div>
                  <label className="block text-[10px] font-semibold text-[#454B59]">Age</label>
                  <input required type="number" min={13} max={120} value={reg.age} onChange={(e) => setReg({ ...reg, age: Number(e.target.value) })} className="w-full rounded-xl border border-[#E7E9EF] bg-white px-2.5 py-1.5 text-xs" />
                </div>
              </div>

              <PhotoInput
                label={
                  belongsToOrg && ["professor", "doctor", "counselor", "hod", "principal"].includes(reg.role)
                    ? `${reg.role.toUpperCase()} Profile Photo`
                    : "Profile Photo (Optional for Students/Individuals)"
                }
                required={belongsToOrg && ["professor", "doctor", "counselor", "hod", "principal"].includes(reg.role)}
                value={reg.profile_photo_url}
                onChange={(val) => setReg({ ...reg, profile_photo_url: val })}
              />

              <div className="space-y-1.5 text-[11px] text-[#454B59]">
                <label className="flex items-center gap-2"><input type="checkbox" checked={reg.accept_privacy} onChange={(e) => setReg({ ...reg, accept_privacy: e.target.checked })} /> I consent to the <Link to="/privacy" className="underline font-semibold">Privacy Policy</Link></label>
                <label className="flex items-center gap-2"><input type="checkbox" checked={reg.accept_terms} onChange={(e) => setReg({ ...reg, accept_terms: e.target.checked })} /> I accept the <Link to="/terms" className="underline font-semibold">Terms & Conditions</Link></label>
              </div>
              <button type="submit" disabled={loading} className="w-full btn-primary py-2.5">
                <UserPlus className="h-4 w-4" /> {loading ? "Registering..." : "Submit Details & Generate MindSpace ID"}
              </button>
            </form>
          )}

          {regStep === 4 && createdCreds && (
            <div className="space-y-3 rounded-2xl bg-[#E4F1E5]/70 p-4 text-xs text-[#182B55]">
              <div className="font-bold text-sm flex items-center gap-2">
                <CheckCircle2 className="h-5 w-5 text-[#166534]" /> Registration Complete Under {createdCreds.organization_name}!
              </div>
              <div className="rounded-xl bg-white border border-[#E7E9EF] p-3 space-y-1">
                <div><strong>Email:</strong> {createdCreds.email_sent_to}</div>
                <div>
                  <strong>MindSpace Application / User ID:</strong>{" "}
                  <span className="font-mono font-bold text-sm text-[#182B55]">{createdCreds.application_id}</span>
                </div>
                <div>
                  <strong>Default Password:</strong> Sent to <strong>{createdCreds.email_sent_to}</strong> via organization email. Change it anytime inside your dashboard.
                </div>
              </div>
              <DevOutboxPreviewBox label="Organization Welcome Email (Dev Outbox Preview):" email={regEmailPreview[0]} tall />
              <button type="button" onClick={() => afterLogin(createdCreds.user)} className="w-full btn-primary py-2.5 justify-center">
                Open My Dashboard & Change Default Password
              </button>
            </div>
          )}
        </div>
      )}

      {/* TAB 3: ORGANIZATION REGISTRATION (Verify Org Email OTP -> Enter Details -> Congratulations & Unique Code) */}
      {tab === "organization" && (
        <div className="space-y-3 max-h-[68vh] overflow-y-auto pr-1">
          <div className="grid grid-cols-3 gap-1.5 text-[11px] font-bold">
            {[
              [1, "1. Verify Org Email"],
              [2, "2. Enter Org OTP"],
              [3, "3. Institution Details"],
            ].map(([n, label]) => (
              <div
                key={n}
                className={`rounded-xl px-2 py-1.5 text-center border ${
                  orgStep === n
                    ? "bg-[#182B55] text-white border-[#182B55]"
                    : orgStep > (n as number)
                    ? "bg-[#E4F1E5] text-[#166534] border-[#9ED5A2]"
                    : "bg-white text-[#454B59] border-[#E7E9EF]"
                }`}
              >
                {label}
              </div>
            ))}
          </div>

          {orgStep === 1 && (
            <div className="space-y-3">
              <div className="rounded-2xl bg-[#E8E0F5]/45 p-3 text-[11px] text-[#182B55] flex items-center gap-2">
                <Building2 className="h-4 w-4 shrink-0" />
                Enter your Organization Name & Official Institution Email, then click Verify Email to receive an OTP from MindSpace before completing registration.
              </div>
              <input
                placeholder="Organization Name (e.g. SVKM Institute of Technology)"
                value={org.organization_name}
                onChange={(e) => setOrg({ ...org, organization_name: e.target.value })}
                className="w-full rounded-xl border border-[#E7E9EF] bg-white px-3.5 py-2.5 text-sm"
              />
              <div className="flex gap-2">
                <input
                  required
                  type="email"
                  placeholder="Official Institution Email *"
                  value={org.institution_email}
                  onChange={(e) => setOrg({ ...org, institution_email: e.target.value })}
                  className="flex-1 rounded-xl border border-[#E7E9EF] bg-white px-3.5 py-2.5 text-sm"
                />
                <button type="button" disabled={loading} onClick={sendOrgOtp} className="btn-primary text-xs px-4">
                  {loading ? "Sending..." : "Verify Email"}
                </button>
              </div>
            </div>
          )}

          {orgStep === 2 && (
            <div className="space-y-3 rounded-2xl bg-[#E5EFFB]/55 p-4">
              <div className="text-xs text-[#182B55]">
                <strong>Enter Organization OTP:</strong> We sent a 6-digit verification code to{" "}
                <strong>{org.institution_email}</strong>.
              </div>
              <div className="flex gap-2">
                <input
                  placeholder="6-digit Organization OTP"
                  value={orgOtpCode}
                  onChange={(e) => setOrgOtpCode(e.target.value)}
                  className="flex-1 rounded-xl border border-[#E7E9EF] bg-white px-3.5 py-2.5 text-sm font-mono tracking-widest"
                />
                <button type="button" disabled={loading} onClick={verifyOrgOtp} className="btn-primary text-xs px-4">
                  {loading ? "Verifying..." : "Verify OTP"}
                </button>
              </div>
              <DevOutboxPreviewBox label="Dev Local Outbox OTP Preview:" email={orgEmailPreview[0]} />
              <button type="button" onClick={() => setOrgStep(1)} className="text-xs underline text-[#454B59]">
                ← Change Institution Email
              </button>
            </div>
          )}

          {orgStep === 3 && (
            <form onSubmit={submitOrg} className="space-y-2.5">
              <div className="rounded-xl bg-[#E4F1E5] px-3 py-2 text-[11px] font-bold text-[#166534]">
                ✓ Official Email Verified: {org.institution_email}
              </div>
              <div className="grid sm:grid-cols-2 gap-2.5">
                <input required placeholder="Organization Name *" value={org.organization_name} onChange={(e) => setOrg({ ...org, organization_name: e.target.value })} className="rounded-xl border border-[#E7E9EF] bg-white px-3 py-2 text-sm" />
                <select value={org.org_type} onChange={(e) => setOrg({ ...org, org_type: e.target.value as any })} className="rounded-xl border border-[#E7E9EF] bg-white px-3 py-2 text-sm">
                  <option>College</option>
                  <option>University</option>
                  <option>Educational Institution</option>
                  <option>Other Organization</option>
                </select>
              </div>
              <PhotoInput
                label="Organization Logo / Photo"
                required
                value={org.logo_url}
                onChange={(val) => setOrg({ ...org, logo_url: val })}
              />
              <div className="grid sm:grid-cols-2 gap-2.5">
                <input required placeholder="Admin Contact Person *" value={org.contact_person} onChange={(e) => setOrg({ ...org, contact_person: e.target.value })} className="rounded-xl border border-[#E7E9EF] bg-white px-3 py-2 text-sm" />
                <input required placeholder="Official Phone *" value={org.official_contact_number} onChange={(e) => setOrg({ ...org, official_contact_number: e.target.value })} className="rounded-xl border border-[#E7E9EF] bg-white px-3 py-2 text-sm" />
              </div>
              <input type="email" placeholder="Outgoing Sender Email (Optional — defaults to Institution Email)" value={org.sender_email} onChange={(e) => setOrg({ ...org, sender_email: e.target.value })} className="w-full rounded-xl border border-[#E7E9EF] bg-white px-3 py-2 text-sm" />
              <input required placeholder="Campus Address *" value={org.address} onChange={(e) => setOrg({ ...org, address: e.target.value })} className="w-full rounded-xl border border-[#E7E9EF] bg-white px-3 py-2 text-sm" />
              <div className="grid grid-cols-3 gap-2">
                <input required placeholder="City *" value={org.city} onChange={(e) => setOrg({ ...org, city: e.target.value })} className="rounded-xl border border-[#E7E9EF] bg-white px-3 py-2 text-sm" />
                <input required placeholder="State *" value={org.state} onChange={(e) => setOrg({ ...org, state: e.target.value })} className="rounded-xl border border-[#E7E9EF] bg-white px-3 py-2 text-sm" />
                <input required placeholder="Country *" value={org.country} onChange={(e) => setOrg({ ...org, country: e.target.value })} className="rounded-xl border border-[#E7E9EF] bg-white px-3 py-2 text-sm" />
              </div>
              <div className="grid sm:grid-cols-2 gap-2.5">
                <input required minLength={8} type="password" placeholder="Admin Password *" value={org.password} onChange={(e) => setOrg({ ...org, password: e.target.value })} className="rounded-xl border border-[#E7E9EF] bg-white px-3 py-2 text-sm" />
                <input required minLength={8} type="password" placeholder="Confirm Password *" value={org.confirm_password} onChange={(e) => setOrg({ ...org, confirm_password: e.target.value })} className="rounded-xl border border-[#E7E9EF] bg-white px-3 py-2 text-sm" />
              </div>
              <div className="space-y-1.5 text-[11px] text-[#454B59]">
                <label className="flex items-center gap-2"><input type="checkbox" checked={org.accept_privacy} onChange={(e) => setOrg({ ...org, accept_privacy: e.target.checked })} /> I accept institutional Privacy & Anonymity Policy</label>
                <label className="flex items-center gap-2"><input type="checkbox" checked={org.accept_terms} onChange={(e) => setOrg({ ...org, accept_terms: e.target.checked })} /> I accept MindSpace Terms & Conditions</label>
              </div>
              <button type="submit" disabled={loading} className="w-full btn-primary py-2.5">
                {loading ? "Registering..." : "Complete Organization Registration"}
              </button>
            </form>
          )}

          {orgStep === 4 && orgCreatedSession && (
            <div className="space-y-3 rounded-2xl bg-[#E4F1E5]/75 p-4 text-xs text-[#182B55]">
              <div className="font-extrabold text-base flex items-center gap-2 text-[#166534]">
                <CheckCircle2 className="h-5 w-5 shrink-0" /> Congratulations! Organization Registered!
              </div>
              <p className="text-xs text-[#182B55]">
                Your organization <strong>{orgCreatedSession.user.organization_name || org.organization_name}</strong> is officially registered and verified on <strong>MINDSPACE</strong>.
              </p>
              <div className="rounded-xl bg-white border border-[#E7E9EF] p-3 space-y-1.5">
                <div><strong>Organization Name:</strong> {orgCreatedSession.user.organization_name || org.organization_name}</div>
                <div><strong>Official Email:</strong> {orgCreatedSession.user.email} ✓ Verified</div>
                <div>
                  <strong>Unique College / Organization Code:</strong>{" "}
                  <span className="font-mono font-extrabold text-sm text-[#182B55] bg-[#FFF2CC] px-2 py-0.5 rounded-lg">
                    {orgCreatedSession.user.organization_code || orgCreatedCode}
                  </span>
                </div>
                <div>
                  <strong>Admin Login ID:</strong>{" "}
                  <span className="font-mono font-semibold">{orgCreatedSession.user.application_id || orgCreatedSession.user.username}</span>
                </div>
                {orgCreatedSession.user.organization_role_codes && (
                  <div className="pt-2 border-t border-[#E7E9EF] space-y-1.5">
                    <div className="font-bold text-[#182B55]">Role-Specific College Affiliation Codes (Also Emailed to {orgCreatedSession.user.email}):</div>
                    <div className="grid sm:grid-cols-2 gap-1.5">
                      {Object.entries(orgCreatedSession.user.organization_role_codes).map(([roleKey, roleCode]: any) => (
                        <div key={roleKey} className="rounded-lg bg-[#FAFBFD] border border-[#E7E9EF] px-2.5 py-1 flex items-center justify-between gap-2 text-[11px]">
                          <span className="font-semibold capitalize text-[#454B59]">{roleKey.replace(/_/g, " ")}:</span>
                          <span className="font-mono font-bold text-[#182B55]">{roleCode}</span>
                        </div>
                      ))}
                    </div>
                  </div>
                )}
              </div>
              <DevOutboxPreviewBox label="Organization Credentials Email (Dev Outbox Preview):" email={orgEmailPreview[0]} tall />
              <button
                type="button"
                onClick={() => afterLogin(orgCreatedSession.user)}
                className="w-full btn-primary py-2.5 justify-center"
              >
                Open Organization Admin Dashboard →
              </button>
            </div>
          )}
        </div>
      )}

      {/* TAB 4: PASSWORD RECOVERY */}
      {tab === "recovery" && (
        <form onSubmit={submitReset} className="space-y-3">
          <p className="text-xs text-[#454B59]">Enter your registered email to receive a single-use password reset token.</p>
          <div className="flex gap-2">
            <input type="email" value={recEmail} onChange={(e) => setRecEmail(e.target.value)} placeholder="Registered email" className="flex-1 rounded-xl border border-[#E7E9EF] bg-white px-3 py-2 text-sm" />
            <button type="button" onClick={sendRecoveryCode} className="rounded-xl bg-[#E8E0F5] px-3.5 py-2 text-xs font-bold text-[#182B55] hover:bg-[#B8A4D9]/40">
              Send Link
            </button>
          </div>
          <DevOutboxPreviewBox label="Dev Local Outbox Recovery Email:" email={outboxPreview[0]} />
          <input required value={recToken} onChange={(e) => setRecToken(e.target.value)} placeholder="Paste recovery token" className="w-full rounded-xl border border-[#E7E9EF] bg-white px-3 py-2 text-sm" />
          <input required minLength={8} type="password" value={recPassword} onChange={(e) => setRecPassword(e.target.value)} placeholder="New password" className="w-full rounded-xl border border-[#E7E9EF] bg-white px-3 py-2 text-sm" />
          <input required minLength={8} type="password" value={recConfirm} onChange={(e) => setRecConfirm(e.target.value)} placeholder="Confirm new password" className="w-full rounded-xl border border-[#E7E9EF] bg-white px-3 py-2 text-sm" />
          <button type="submit" className="w-full btn-primary py-2.5">
            <ShieldCheck className="h-4 w-4" /> Reset Password
          </button>
        </form>
      )}
    </div>
  );
}

export function AccountAccessModal({
  open,
  initialTab = "signin",
  onClose,
}: {
  open: boolean;
  initialTab?: AuthTab;
  onClose: () => void;
}) {
  if (!open) return null;
  return (
    <div className="fixed inset-0 z-50 bg-black/40 backdrop-blur-sm flex items-center justify-center p-4 overflow-y-auto">
      <AccountAccessCard initialTab={initialTab} onClose={onClose} />
    </div>
  );
}
