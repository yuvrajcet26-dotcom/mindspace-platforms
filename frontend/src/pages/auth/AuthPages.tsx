import React, { useEffect, useState } from "react";
import { Link, useNavigate, useSearchParams } from "react-router-dom";
import { KeyRound, Mail } from "lucide-react";
import { apiRequest } from "../../api/client";
import { AccountAccessCard } from "../../components/AccountAccessModal";
import { PublicLayout } from "../../components/Layout";
import { UserProfile, useAuth } from "../../context/AuthContext";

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

export function LoginPage() {
  return (
    <PublicLayout>
      <div className="ms-pastel-hero py-12 px-4 flex justify-center">
        <AccountAccessCard initialTab="signin" />
      </div>
    </PublicLayout>
  );
}

export function RegisterPage() {
  const [params] = useSearchParams();
  return (
    <PublicLayout>
      <div className="ms-pastel-hero py-10 px-4 flex justify-center">
        <AccountAccessCard
          initialTab="register"
          defaultMemberMode={params.get("mode") === "member"}
          defaultInviteToken={params.get("token") || ""}
          defaultRole={params.get("role") === "professor" ? "professor" : "student"}
        />
      </div>
    </PublicLayout>
  );
}

export function OrganizationRegisterPage() {
  return (
    <PublicLayout>
      <div className="ms-pastel-hero py-10 px-4 flex justify-center">
        <AccountAccessCard initialTab="organization" />
      </div>
    </PublicLayout>
  );
}

export function ForgotPasswordPage() {
  return (
    <PublicLayout>
      <div className="ms-pastel-hero py-12 px-4 flex justify-center">
        <AccountAccessCard initialTab="recovery" />
      </div>
    </PublicLayout>
  );
}

export function ResetPasswordPage() {
  const [params] = useSearchParams();
  const [token, setToken] = useState(params.get("token") || "");
  const [newPassword, setNewPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");
  const [msg, setMsg] = useState<string | null>(null);
  const [err, setErr] = useState<string | null>(null);

  const onSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setErr(null);
    setMsg(null);
    try {
      const res = await apiRequest<{ message: string }>("/auth/reset-password", {
        method: "POST",
        body: JSON.stringify({ token, new_password: newPassword, confirm_password: confirmPassword }),
      });
      setMsg(res.message);
    } catch (error: any) {
      setErr(error.message || "Reset failed.");
    }
  };

  return (
    <PublicLayout>
      <div className="ms-pastel-hero py-12 px-4">
        <div className="mx-auto max-w-md ms-card p-7 space-y-4">
          <div className="flex items-center gap-2 text-[#182B55]">
            <KeyRound className="h-5 w-5" />
            <h1 className="text-xl font-bold">Set a New Password</h1>
          </div>
          {msg && (
            <div className="rounded-2xl bg-[#E4F1E5] p-3 text-xs text-[#182B55]">
              {msg} <Link to="/login" className="font-bold underline ml-1">Sign In</Link>
            </div>
          )}
          {err && <div className="rounded-2xl bg-[#F8E5EF] p-3 text-xs text-[#182B55]">{err}</div>}
          <form onSubmit={onSubmit} className="space-y-3">
            <input required value={token} onChange={(e) => setToken(e.target.value)} placeholder="Recovery token" className="w-full rounded-xl border border-[#E7E9EF] px-4 py-2.5 text-sm" />
            <input required minLength={8} type="password" value={newPassword} onChange={(e) => setNewPassword(e.target.value)} placeholder="New password" className="w-full rounded-xl border border-[#E7E9EF] px-4 py-2.5 text-sm" />
            <input required minLength={8} type="password" value={confirmPassword} onChange={(e) => setConfirmPassword(e.target.value)} placeholder="Confirm new password" className="w-full rounded-xl border border-[#E7E9EF] px-4 py-2.5 text-sm" />
            <button type="submit" className="w-full btn-primary">Reset Password</button>
          </form>
        </div>
      </div>
    </PublicLayout>
  );
}

export function VerifyEmailPage() {
  const [params] = useSearchParams();
  const [token, setToken] = useState(params.get("token") || "");
  const [status, setStatus] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const verify = async (tok: string) => {
    setError(null);
    try {
      const res = await apiRequest<{ message: string }>("/auth/verify-email", {
        method: "POST",
        body: JSON.stringify({ token: tok }),
      });
      setStatus(res.message);
    } catch (err: any) {
      setError(err.message || "Verification failed.");
    }
  };

  useEffect(() => {
    const t = params.get("token");
    if (t) verify(t);
  }, [params]);

  return (
    <PublicLayout>
      <div className="ms-pastel-hero py-12 px-4">
        <div className="mx-auto max-w-md ms-card p-7 space-y-4">
          <div className="flex items-center gap-2 text-[#182B55]">
            <Mail className="h-5 w-5" />
            <h1 className="text-xl font-bold">Verify Email Address</h1>
          </div>
          {status && <div className="rounded-2xl bg-[#E4F1E5] p-3 text-xs text-[#182B55]">{status}</div>}
          {error && <div className="rounded-2xl bg-[#F8E5EF] p-3 text-xs text-[#182B55]">{error}</div>}
          <input value={token} onChange={(e) => setToken(e.target.value)} placeholder="Paste verification token" className="w-full rounded-xl border border-[#E7E9EF] px-4 py-2.5 text-sm" />
          <button type="button" onClick={() => verify(token)} className="w-full btn-primary">Verify Email</button>
        </div>
      </div>
    </PublicLayout>
  );
}

export function OAuthCallbackPage() {
  const [params] = useSearchParams();
  const { setSession } = useAuth();
  const navigate = useNavigate();
  const [error, setError] = useState<string | null>(params.get("error"));

  useEffect(() => {
    const code = params.get("code");
    if (!code) return;
    apiRequest<{ access_token: string; refresh_token: string; user: UserProfile }>("/auth/oauth/exchange", {
      method: "POST",
      body: JSON.stringify({ code }),
    })
      .then((res) => {
        setSession(res.access_token, res.refresh_token, res.user);
        navigate(redirectByRole(res.user.role));
      })
      .catch((err) => setError(err.message || "OAuth sign-in could not be completed."));
  }, [params, navigate, setSession]);

  return (
    <PublicLayout>
      <div className="ms-pastel-hero py-16 px-4 text-center">
        <div className="mx-auto max-w-md ms-card p-8 space-y-4">
          <h1 className="text-xl font-bold text-[#182B55]">
            {error ? "OAuth Sign-In Notice" : "Completing Secure Sign-In..."}
          </h1>
          {error ? (
            <>
              <p className="text-sm text-[#454B59]">{error}</p>
              <Link to="/login" className="btn-primary inline-flex">Back to Sign In</Link>
            </>
          ) : (
            <p className="text-sm text-[#454B59]">Please wait while we verify your session...</p>
          )}
        </div>
      </div>
    </PublicLayout>
  );
}
