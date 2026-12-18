import React, { useEffect, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { Activity, Calendar, Cpu, Download, KeyRound, ShieldAlert, Trash2, UserCog, Users } from "lucide-react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Legend,
  Line,
  LineChart,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { apiRequest } from "../../api/client";
import { ANALYTICS_TIMEFRAMES, ComprehensiveAnalyticsSuite } from "../../components/ComprehensiveAnalyticsSuite";
import { AppShell } from "../../components/Layout";
import { PhotoInput } from "../../components/PhotoInput";
import { useAuth } from "../../context/AuthContext";
import { useLanguage } from "../../context/LanguageContext";

const PIE_COLORS = ["#182B55", "#B8A4D9", "#7EB582", "#E89EC2", "#F4D37B"];

export function EmotionalInsightsPage() {
  const [range, setRange] = useState<string>("2w");
  const [personal, setPersonal] = useState<any>(null);
  const [mlMeta, setMlMeta] = useState<any>(null);
  const [tab, setTab] = useState<"personal" | "ml">("personal");

  useEffect(() => {
    apiRequest(`/analytics/personal?range=${range}`).then(setPersonal).catch(() => {});
  }, [range]);

  useEffect(() => {
    apiRequest("/ml/benchmark").then(setMlMeta).catch(() => {});
  }, []);

  const trends = personal?.weekly_trends || [];
  const resPie = personal?.resource_usage_by_category || [];
  const latestInsight = personal?.latest_insight;

  return (
    <AppShell title="Emotional Insights & ML Explainability">
      <div className="space-y-6">
        <div className="flex flex-wrap gap-2">
          <button
            type="button"
            onClick={() => setTab("personal")}
            className={`px-4 py-2 rounded-2xl text-xs font-bold ${
              tab === "personal" ? "bg-[#182B55] text-white" : "bg-white border border-[#E7E9EF] text-[#182B55]"
            }`}
          >
            <Activity className="h-3.5 w-3.5 inline mr-1.5" /> Personal Emotional Analytics
          </button>
          <button
            type="button"
            onClick={() => setTab("ml")}
            className={`px-4 py-2 rounded-2xl text-xs font-bold ${
              tab === "ml" ? "bg-[#182B55] text-white" : "bg-white border border-[#E7E9EF] text-[#182B55]"
            }`}
          >
            <Cpu className="h-3.5 w-3.5 inline mr-1.5" /> ML Models & Validation Transparency
          </button>
        </div>

        {tab === "personal" ? (
          <div className="space-y-6">
            <div className="pastel-card p-4 flex flex-wrap items-center justify-between gap-2">
              <div className="text-sm font-bold text-[#182B55]">
                Personal Timeframe Filter & Mental Fitness Status{" "}
                {personal?.mental_fitness_badge && (
                  <span className="ml-2 rounded-full bg-[#E4F1E5] px-3 py-1 text-xs">
                    {personal.mental_fitness_badge.emoji} {personal.mental_fitness_badge.level} ({personal.mental_fitness_badge.score_pct}%)
                  </span>
                )}
              </div>
              <div className="flex flex-wrap gap-1.5">
                {ANALYTICS_TIMEFRAMES.map((tf) => (
                  <button
                    key={tf.id}
                    type="button"
                    onClick={() => setRange(tf.id)}
                    className={`px-3 py-1.5 rounded-xl text-xs font-bold border border-[#E7E9EF] ${
                      range === tf.id ? "bg-[#182B55] text-white" : "bg-white text-[#454B59]"
                    }`}
                  >
                    {tf.label}
                  </button>
                ))}
              </div>
            </div>

            <div className="grid lg:grid-cols-12 gap-6">
              <div className="lg:col-span-7 pastel-card p-6 space-y-3">
                <h2 className="font-bold text-lg text-[#182B55]">Sleep, Mood & Study-Life Balance</h2>
                <div className="h-64">
                  <ResponsiveContainer width="100%" height="100%">
                    <LineChart data={trends}>
                      <CartesianGrid strokeDasharray="3 3" stroke="#E7E9EF" />
                      <XAxis dataKey="date" tick={{ fontSize: 11 }} />
                      <YAxis domain={[0, 10]} tick={{ fontSize: 11 }} />
                      <Tooltip />
                      <Legend />
                      <Line type="monotone" dataKey="mood" name="Mood (1-5)" stroke="#182B55" strokeWidth={2.5} />
                      <Line type="monotone" dataKey="sleep_hours" name="Sleep (hrs)" stroke="#B8A4D9" strokeWidth={2.5} />
                      <Line type="monotone" dataKey="study_balance" name="Study Balance (1-5)" stroke="#5E8C61" strokeWidth={2} />
                    </LineChart>
                  </ResponsiveContainer>
                </div>
              </div>

              <div className="lg:col-span-5 pastel-card p-6 space-y-3">
                <h2 className="font-bold text-lg text-[#182B55]">Resource Hub Engagement</h2>
                <div className="h-64 flex items-center justify-center">
                  {resPie.length === 0 ? (
                    <div className="text-xs text-[#454B59]">Explore remedies to view category counts.</div>
                  ) : (
                    <ResponsiveContainer width="100%" height="100%">
                      <PieChart>
                        <Pie data={resPie} dataKey="count" nameKey="category" outerRadius={80} label>
                          {resPie.map((_: any, i: number) => (
                            <Cell key={i} fill={PIE_COLORS[i % PIE_COLORS.length]} />
                          ))}
                        </Pie>
                        <Tooltip />
                      </PieChart>
                    </ResponsiveContainer>
                  )}
                </div>
              </div>
            </div>

            <div className="pastel-card p-6 space-y-4">
              <div className="flex flex-wrap justify-between items-center gap-2">
                <h3 className="font-bold text-lg text-[#182B55]">Explainable Wellbeing Routing (Non-Diagnostic)</h3>
                <span className="rounded-full bg-[#E8E0F5] px-3 py-1 text-xs font-semibold text-[#182B55]">
                  Support Tier: {latestInsight?.support_level || personal?.recommendations?.support_level || "LOW"}
                </span>
              </div>
              <p className="text-xs sm:text-sm text-[#454B59]">{personal?.recommendations?.summary_guidance}</p>
            </div>

            <ComprehensiveAnalyticsSuite
              mode="personal"
              showAuthoritySuggestions={false}
              data={personal}
              range={range}
              onRangeChange={setRange}
              title="Emotional Insights — 9-Chart Visual Analytics & Export"
            />
          </div>
        ) : (
          <div className="space-y-6">
            <div className="pastel-card p-5 bg-[#FFF2CC]/70 text-xs text-[#182B55] space-y-1">
              <div className="font-bold">Measured Validation & Dataset Provenance</div>
              <p>{mlMeta?.dataset_provenance}</p>
              <p>
                <strong>Selected Classifier:</strong> {mlMeta?.selected_classifier} •{" "}
                <strong>Selected Regressor:</strong> {mlMeta?.selected_regressor}
              </p>
            </div>
            <div className="pastel-card p-6 space-y-4">
              <h3 className="font-bold text-lg text-[#182B55]">11-Classifier Validation & Test F1 Comparison</h3>
              <div className="h-72">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={mlMeta?.classification_comparison || []}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#E7E9EF" />
                    <XAxis dataKey="algorithm" tick={{ fontSize: 10 }} interval={0} angle={-18} textAnchor="end" height={60} />
                    <YAxis domain={[0, 1]} />
                    <Tooltip />
                    <Legend />
                    <Bar dataKey="val_f1_macro" name="Validation Macro-F1" fill="#182B55" radius={[4, 4, 0, 0]} />
                    <Bar dataKey="test_f1_macro" name="Hold-out Test Macro-F1" fill="#B8A4D9" radius={[4, 4, 0, 0]} />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </div>
          </div>
        )}
      </div>
    </AppShell>
  );
}

export function ProfileSettingsPage() {
  const { user, refreshUser, logout } = useAuth();
  const { setLanguage } = useLanguage();
  const navigate = useNavigate();

  const [form, setForm] = useState({
    full_name: user?.full_name || "",
    username: user?.username || "",
    email: user?.email || "",
    date_of_birth: user?.date_of_birth || "",
    mobile_number: user?.mobile_number || "",
    profile_photo_url: user?.profile_photo_url || "",
    preferred_language: (user?.preferred_language || "en") as "en" | "hi",
    country: user?.country || "India",
    trusted_contact_name: user?.trusted_contact_name || "",
    trusted_contact_phone: user?.trusted_contact_phone || "",
  });
  const [pwForm, setPwForm] = useState({ current_password: "", new_password: "", confirm_password: "" });
  const [leaveForm, setLeaveForm] = useState({ leave_type: "Casual Leave", start_date: "", end_date: "", reason: "" });
  const [leaves, setLeaves] = useState<any[]>([]);
  const [consents, setConsents] = useState<any[]>([]);
  const [savedMsg, setSavedMsg] = useState<string | null>(null);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);
  const [confirmDelete, setConfirmDelete] = useState(false);

  const photoRequired = Boolean(user && ["professor", "counselor", "doctor", "org_admin", "hod", "principal"].includes(user.role));

  useEffect(() => {
    if (user) {
      setForm({
        full_name: user.full_name,
        username: user.username,
        email: user.email,
        date_of_birth: user.date_of_birth || "",
        mobile_number: user.mobile_number || "",
        profile_photo_url: user.profile_photo_url || "",
        preferred_language: user.preferred_language,
        country: user.country,
        trusted_contact_name: user.trusted_contact_name || "",
        trusted_contact_phone: user.trusted_contact_phone || "",
      });
    }
    apiRequest<any[]>("/users/me/consents").then(setConsents).catch(() => {});
    apiRequest<any[]>("/organizations/leaves/my").then(setLeaves).catch(() => {});
  }, [user]);

  const saveProfile = async (e: React.FormEvent) => {
    e.preventDefault();
    setErrorMsg(null);
    setSavedMsg(null);
    try {
      await apiRequest("/users/me", {
        method: "PATCH",
        body: JSON.stringify({
          ...form,
          date_of_birth: form.date_of_birth || null,
          mobile_number: form.mobile_number || null,
          profile_photo_url: form.profile_photo_url || null,
        }),
      });
      setLanguage(form.preferred_language);
      await refreshUser();
      setSavedMsg("Profile, User ID, contact details, and photo updated successfully.");
    } catch (err: any) {
      setErrorMsg(err.message || "Unable to save profile.");
    }
  };

  const changePassword = async (e: React.FormEvent) => {
    e.preventDefault();
    setErrorMsg(null);
    setSavedMsg(null);
    try {
      const res = await apiRequest<{ message: string }>("/users/me/change-password", {
        method: "POST",
        body: JSON.stringify(pwForm),
      });
      setSavedMsg(res.message);
      setPwForm({ current_password: "", new_password: "", confirm_password: "" });
    } catch (err: any) {
      setErrorMsg(err.message || "Password change failed.");
    }
  };

  const submitLeave = async (e: React.FormEvent) => {
    e.preventDefault();
    setErrorMsg(null);
    try {
      await apiRequest("/organizations/leaves", {
        method: "POST",
        body: JSON.stringify(leaveForm),
      });
      setSavedMsg("Leave application submitted for administrator approval.");
      setLeaveForm({ leave_type: "Casual Leave", start_date: "", end_date: "", reason: "" });
      apiRequest<any[]>("/organizations/leaves/my").then(setLeaves).catch(() => {});
    } catch (err: any) {
      setErrorMsg(err.message || "Unable to submit leave application.");
    }
  };

  const downloadExport = async () => {
    const data = await apiRequest("/users/me/export");
    const blob = new Blob([JSON.stringify(data, null, 2)], { type: "application/json" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = "mindspace-personal-export.json";
    a.click();
    URL.revokeObjectURL(url);
  };

  const deleteAccount = async () => {
    await apiRequest("/users/me", { method: "DELETE" });
    await logout();
    navigate("/");
  };

  return (
    <AppShell title="My Profile, Password, Leave & Community Groups">
      <div className="max-w-4xl space-y-6">
        {savedMsg && <div className="rounded-2xl bg-[#E4F1E5] p-3.5 text-xs text-[#182B55]">{savedMsg}</div>}
        {errorMsg && <div className="rounded-2xl bg-[#F8E5EF] p-3.5 text-xs text-[#182B55]">{errorMsg}</div>}

        {/* Rich Profile Header & Groups Quick Links */}
        <div className="pastel-card p-6 bg-gradient-to-r from-[#E8E0F5]/55 via-white to-[#E5EFFB]/55 flex flex-wrap items-center justify-between gap-4">
          <div className="flex items-center gap-4">
            {form.profile_photo_url ? (
              <img src={form.profile_photo_url} alt={user?.full_name} className="h-16 w-16 rounded-2xl object-cover border border-[#E7E9EF]" />
            ) : (
              <div className="h-16 w-16 rounded-2xl bg-[#182B55] text-white font-extrabold text-xl flex items-center justify-center">
                {user?.full_name?.slice(0, 2).toUpperCase()}
              </div>
            )}
            <div className="text-xs space-y-1">
              <div className="text-lg font-extrabold text-[#182B55]">{user?.full_name}</div>
              <div className="text-[#454B59]">
                MindSpace ID: <strong className="font-mono text-[#182B55]">{user?.application_id || user?.username}</strong> • Username: <strong>{user?.username}</strong> • Role: <strong className="capitalize">{user?.role?.replace("_", " ")}</strong>
                {user?.mentoring_class && ` • Mentoring: ${user.mentoring_class}`}
              </div>
              {user?.organization_name && (
                <div className="text-[#182B55] font-semibold">
                  Organization: {user.organization_name} ({user.organization_code})
                </div>
              )}
            </div>
          </div>

          <div className="flex flex-wrap gap-2">
            <Link to="/community" className="btn-secondary py-2 px-3 text-xs">
              <Users className="h-3.5 w-3.5" /> Peer Support Groups
            </Link>
            <Link to="/resources" className="btn-secondary py-2 px-3 text-xs">
              Visual Remedies
            </Link>
          </div>
        </div>

        {/* Editable Profile Form */}
        <form onSubmit={saveProfile} className="pastel-card p-6 space-y-4">
          <div className="flex items-center gap-2 text-[#182B55]">
            <UserCog className="h-5 w-5" />
            <h2 className="font-bold text-lg">Update Personal Details & User ID</h2>
          </div>

          <PhotoInput
            label="Profile Picture"
            required={photoRequired}
            value={form.profile_photo_url}
            onChange={(val) => setForm({ ...form, profile_photo_url: val })}
          />

          <div className="grid sm:grid-cols-2 gap-4">
            <div>
              <label className="block text-xs font-semibold mb-1">Full Name</label>
              <input required value={form.full_name} onChange={(e) => setForm({ ...form, full_name: e.target.value })} className="w-full rounded-xl border border-[#E7E9EF] px-4 py-2 text-sm" />
            </div>
            <div>
              <label className="block text-xs font-semibold mb-1">User ID / Username</label>
              <input required value={form.username} onChange={(e) => setForm({ ...form, username: e.target.value })} className="w-full rounded-xl border border-[#E7E9EF] px-4 py-2 text-sm" />
            </div>
            <div>
              <label className="block text-xs font-semibold mb-1">Email Address</label>
              <input required type="email" value={form.email} onChange={(e) => setForm({ ...form, email: e.target.value })} className="w-full rounded-xl border border-[#E7E9EF] px-4 py-2 text-sm" />
            </div>
            <div>
              <label className="block text-xs font-semibold mb-1">Mobile Number</label>
              <input value={form.mobile_number} onChange={(e) => setForm({ ...form, mobile_number: e.target.value })} className="w-full rounded-xl border border-[#E7E9EF] px-4 py-2 text-sm" />
            </div>
            <div>
              <label className="block text-xs font-semibold mb-1">Date of Birth</label>
              <input type="date" value={form.date_of_birth} onChange={(e) => setForm({ ...form, date_of_birth: e.target.value })} className="w-full rounded-xl border border-[#E7E9EF] px-4 py-2 text-sm" />
            </div>
            <div>
              <label className="block text-xs font-semibold mb-1">Preferred Language</label>
              <select value={form.preferred_language} onChange={(e) => setForm({ ...form, preferred_language: e.target.value as any })} className="w-full rounded-xl border border-[#E7E9EF] bg-white px-4 py-2 text-sm">
                <option value="en">English</option>
                <option value="hi">हिन्दी (Hindi)</option>
              </select>
            </div>
            <div>
              <label className="block text-xs font-semibold mb-1">Trusted Contact Name</label>
              <input value={form.trusted_contact_name} onChange={(e) => setForm({ ...form, trusted_contact_name: e.target.value })} className="w-full rounded-xl border border-[#E7E9EF] px-4 py-2 text-sm" />
            </div>
            <div>
              <label className="block text-xs font-semibold mb-1">Trusted Contact Phone</label>
              <input value={form.trusted_contact_phone} onChange={(e) => setForm({ ...form, trusted_contact_phone: e.target.value })} className="w-full rounded-xl border border-[#E7E9EF] px-4 py-2 text-sm" />
            </div>
          </div>
          <button type="submit" className="btn-primary text-xs">Save Profile Changes</button>
        </form>

        {/* Change Password + Apply for Leave */}
        <div className="grid md:grid-cols-2 gap-6">
          <form onSubmit={changePassword} className="pastel-card p-6 space-y-3">
            <h3 className="font-bold text-base text-[#182B55] flex items-center gap-2">
              <KeyRound className="h-4 w-4" /> Update Password
            </h3>
            <input required type="password" placeholder="Current Password" value={pwForm.current_password} onChange={(e) => setPwForm({ ...pwForm, current_password: e.target.value })} className="w-full rounded-xl border border-[#E7E9EF] px-3.5 py-2 text-sm" />
            <input required minLength={8} type="password" placeholder="New Password (8+ chars)" value={pwForm.new_password} onChange={(e) => setPwForm({ ...pwForm, new_password: e.target.value })} className="w-full rounded-xl border border-[#E7E9EF] px-3.5 py-2 text-sm" />
            <input required minLength={8} type="password" placeholder="Confirm New Password" value={pwForm.confirm_password} onChange={(e) => setPwForm({ ...pwForm, confirm_password: e.target.value })} className="w-full rounded-xl border border-[#E7E9EF] px-3.5 py-2 text-sm" />
            <button type="submit" className="btn-primary text-xs">Update Password</button>
          </form>

          <form onSubmit={submitLeave} className="pastel-card p-6 space-y-3">
            <h3 className="font-bold text-base text-[#182B55] flex items-center gap-2">
              <Calendar className="h-4 w-4" /> Apply for Leave (Staff / Mentors / Counselors)
            </h3>
            <select value={leaveForm.leave_type} onChange={(e) => setLeaveForm({ ...leaveForm, leave_type: e.target.value })} className="w-full rounded-xl border border-[#E7E9EF] bg-white px-3 py-2 text-sm">
              <option>Casual Leave</option>
              <option>Medical Leave</option>
              <option>Half-Day / Personal</option>
              <option>Conference / Workshop</option>
            </select>
            <div className="grid grid-cols-2 gap-2">
              <input required type="date" value={leaveForm.start_date} onChange={(e) => setLeaveForm({ ...leaveForm, start_date: e.target.value })} className="rounded-xl border border-[#E7E9EF] px-3 py-2 text-xs" />
              <input required type="date" value={leaveForm.end_date} onChange={(e) => setLeaveForm({ ...leaveForm, end_date: e.target.value })} className="rounded-xl border border-[#E7E9EF] px-3 py-2 text-xs" />
            </div>
            <textarea required minLength={5} rows={2} placeholder="Reason for leave..." value={leaveForm.reason} onChange={(e) => setLeaveForm({ ...leaveForm, reason: e.target.value })} className="w-full rounded-xl border border-[#E7E9EF] px-3 py-2 text-sm" />
            <button type="submit" className="btn-secondary text-xs">Submit Leave Form for Approval</button>
            {leaves.length > 0 && (
              <div className="pt-2 space-y-1 text-[11px]">
                {leaves.slice(0, 3).map((l) => (
                  <div key={l.id} className="flex justify-between">
                    <span>{l.leave_type} ({l.start_date})</span>
                    <span className="font-bold capitalize">{l.status}</span>
                  </div>
                ))}
              </div>
            )}
          </form>
        </div>

        {/* Consent & Data Rights */}
        <div className="pastel-card p-6 space-y-4">
          <h3 className="font-bold text-base text-[#182B55]">Consent Ledger & Privacy Rights</h3>
          <div className="space-y-1 text-xs">
            {consents.map((c) => (
              <div key={c.id} className="flex justify-between border-b border-[#E7E9EF]/60 py-1.5">
                <span className="capitalize">{c.consent_type.replace("_", " ")} (v{c.version})</span>
                <span className="font-semibold">{c.accepted ? "Accepted" : "Declined"}</span>
              </div>
            ))}
          </div>
          <div className="flex flex-wrap gap-3">
            <button type="button" onClick={downloadExport} className="btn-secondary text-xs">
              <Download className="h-4 w-4" /> Export All Personal Data (JSON)
            </button>
            <button type="button" onClick={() => setConfirmDelete(!confirmDelete)} className="rounded-2xl border border-[#E7E9EF] bg-[#F8E5EF] px-4 py-2.5 text-xs font-bold text-[#182B55]">
              <Trash2 className="h-4 w-4 inline mr-1" /> Delete & Anonymize Account
            </button>
          </div>
          {confirmDelete && (
            <div className="rounded-2xl bg-[#F8E5EF] p-4 space-y-3 text-xs">
              <div className="flex items-center gap-2 font-bold text-[#182B55]">
                <ShieldAlert className="h-4 w-4" /> Confirm Permanent Data Removal
              </div>
              <button type="button" onClick={deleteAccount} className="rounded-xl bg-[#182B55] text-white px-4 py-2 font-bold">
                Yes, Delete Permanently
              </button>
            </div>
          )}
        </div>
      </div>
    </AppShell>
  );
}
