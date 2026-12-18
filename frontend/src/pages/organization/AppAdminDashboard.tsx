import React, { useEffect, useState } from "react";
import {
  Activity,
  AlertTriangle,
  Building2,
  CalendarClock,
  CheckCircle2,
  DollarSign,
  Layers,
  PlusCircle,
  RefreshCw,
  ShieldCheck,
  Trash2,
  UserPlus,
  Users,
} from "lucide-react";
import {
  Area,
  AreaChart,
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
import { AppTeamManagementSection } from "../../components/AppTeamManagementSection";
import { LandingContentManager } from "../../components/LandingContentManager";
import { AppShell } from "../../components/Layout";
import { PhotoInput } from "../../components/PhotoInput";
import { useAuth } from "../../context/AuthContext";

const AVAILABLE_MODULES = [
  { id: "calmi", label: "CALMI Chatbot" },
  { id: "assessments", label: "Wellbeing Check-ins" },
  { id: "mindmates", label: "MINDMATES Community" },
  { id: "counseling", label: "Counselor & Doctor Booking" },
  { id: "urgent_care", label: "5-Min Urgent Support" },
  { id: "surveys", label: "Institutional Surveys" },
  { id: "resource_hub", label: "Resource Hub & Sound Therapy" },
  { id: "analytics", label: "Campus Analytics" },
];

const PIE_COLORS = ["#182B55", "#5E8C61", "#D97706", "#B8A4D9", "#9D174D"];

export function AppAdminDashboard() {
  const { user, refreshUser } = useAuth();
  const [overview, setOverview] = useState<any>(null);
  const [dutyData, setDutyData] = useState<any>(null);
  const [leaves, setLeaves] = useState<any[]>([]);
  const [mailInfo, setMailInfo] = useState<{ mode: string; from_email: string } | null>(null);
  const [msg, setMsg] = useState<string | null>(null);
  const [err, setErr] = useState<string | null>(null);

  // Selected org controls
  const [staffOrg, setStaffOrg] = useState<any>(null);
  const [confirmDeleteOrgId, setConfirmDeleteOrgId] = useState<string | null>(null);
  const [staffForm, setStaffForm] = useState({
    full_name: "",
    email: "",
    role: "professor",
    photo_url: "",
    department: "Computer Science",
    mentoring_class: "SY-A",
    phone_number: "",
    experience_years: 4,
    qualifications: "",
    bio: "",
  });

  // Duty assignment controls
  const [dutyForm, setDutyForm] = useState({
    organization_id: "",
    assigned_user_id: "",
    reason: "Temporary App Team coverage — campus counselor unavailable",
  });

  const loadAll = async () => {
    try {
      const [ov, duties, lvs, prov] = await Promise.all([
        apiRequest<any>("/organizations/app-admin/overview"),
        apiRequest<any>("/organizations/duty-assignments"),
        apiRequest<any[]>("/organizations/leaves"),
        apiRequest<any>("/auth/oauth/providers").catch(() => null),
      ]);
      setOverview(ov);
      setDutyData(duties);
      setLeaves(lvs || []);
      if (prov?.mail) setMailInfo(prov.mail);
      if (!dutyForm.organization_id && ov?.organizations?.length) {
        const needy = ov.organizations.find((o: any) => o.needs_temp_counselor) || ov.organizations[0];
        setDutyForm((f) => ({ ...f, organization_id: needy.id }));
      }
      if (!dutyForm.assigned_user_id && duties?.available_specialists?.length) {
        setDutyForm((f) => ({ ...f, assigned_user_id: duties.available_specialists[0].user_id }));
      }
    } catch (e: any) {
      setErr(e.message || "Failed to load Application Owner Operations data.");
    }
  };

  useEffect(() => {
    loadAll();
  }, []);

  const updateOrg = async (orgId: string, payload: Record<string, any>, successMsg: string) => {
    setErr(null);
    setMsg(null);
    try {
      await apiRequest(`/organizations/app-admin/organizations/${orgId}`, {
        method: "PATCH",
        body: JSON.stringify(payload),
      });
      setMsg(successMsg);
      await loadAll();
    } catch (e: any) {
      setErr(e.message || "Could not update organization.");
    }
  };

  const toggleModule = (org: any, modId: string) => {
    const current: string[] = org.enabled_modules || [];
    const next = current.includes(modId) ? current.filter((m) => m !== modId) : [...current, modId];
    updateOrg(org.id, { enabled_modules: next }, `Updated enabled modules for ${org.name}.`);
  };

  const deleteOrg = async (org: any) => {
    setErr(null);
    setMsg(null);
    try {
      await apiRequest(`/organizations/app-admin/organizations/${org.id}`, { method: "DELETE" });
      setConfirmDeleteOrgId(null);
      setMsg(`Removed organization '${org.name}' from active platform roster.`);
      await loadAll();
    } catch (e: any) {
      setErr(e.message || "Could not remove organization.");
    }
  };

  const createStaffForOrg = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!staffOrg) return;
    setErr(null);
    setMsg(null);
    if (!staffForm.photo_url.trim()) {
      setErr("Profile photo is mandatory for adding faculty, counselors, doctors, or leaders.");
      return;
    }
    try {
      const res = await apiRequest<any>(`/organizations/app-admin/organizations/${staffOrg.id}/staff`, {
        method: "POST",
        body: JSON.stringify({
          ...staffForm,
          experience_years: Number(staffForm.experience_years) || 3,
        }),
      });
      setMsg(
        `Added ${staffForm.full_name} (${staffForm.role}) to ${staffOrg.name}. ID: ${res.application_id} • Default Password: ${res.default_password}`
      );
      setStaffForm({
        full_name: "",
        email: "",
        role: "professor",
        photo_url: "",
        department: "Computer Science",
        mentoring_class: "SY-A",
        phone_number: "",
        experience_years: 4,
        qualifications: "",
        bio: "",
      });
      setStaffOrg(null);
      await loadAll();
    } catch (e: any) {
      setErr(e.message || "Could not create organization member.");
    }
  };

  const assignTempDuty = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!dutyForm.organization_id) return;
    setErr(null);
    setMsg(null);
    try {
      const res = await apiRequest<any>("/organizations/duty-assignments", {
        method: "POST",
        body: JSON.stringify(dutyForm),
      });
      setMsg(`Assigned ${res.specialist_name} (${res.assigned_role}) to cover ${res.organization_name} on ${res.duty_date}.`);
      await loadAll();
    } catch (e: any) {
      setErr(e.message || "Could not assign temporary duty.");
    }
  };

  const reassignDuty = async (dutyId: string) => {
    setErr(null);
    setMsg(null);
    try {
      const res = await apiRequest<any>(`/organizations/duty-assignments/${dutyId}/reassign`, {
        method: "POST",
        body: JSON.stringify({ reason: "Application Owner adjusted daily roster / leave coverage" }),
      });
      setMsg(`Duty transferred for ${res.organization_name}: now covered by ${res.reassigned_to_name}.`);
      await loadAll();
    } catch (e: any) {
      setErr(e.message || "Could not reassign duty (ensure another Present specialist is available).");
    }
  };

  const reviewLeave = async (leaveId: string, status: "approved" | "rejected") => {
    setErr(null);
    setMsg(null);
    try {
      await apiRequest(`/organizations/leaves/${leaveId}`, {
        method: "PATCH",
        body: JSON.stringify({ status }),
      });
      setMsg(`Leave application ${status}.`);
      await loadAll();
    } catch (e: any) {
      setErr(e.message || "Could not review leave.");
    }
  };

  const kpis = overview?.kpis || {};
  const charts = overview?.charts || {};
  const orgs = overview?.organizations || [];
  const roster = overview?.daily_team_roster || [];
  const assignments = dutyData?.assignments || [];

  return (
    <AppShell title="Application Owner Executive Console">
      <div className="space-y-6">
        {/* Welcome / Executive Header */}
        <div className="pastel-card p-6 bg-gradient-to-r from-[#E8E0F5]/80 via-[#E5EFFB]/70 to-[#E4F1E5]/75 flex flex-wrap items-center justify-between gap-4">
          <div>
            <div className="inline-flex items-center gap-1.5 rounded-full bg-white/80 px-3 py-1 text-[11px] font-bold text-[#182B55] mb-2">
              <ShieldCheck className="h-3.5 w-3.5 text-[#5E8C61]" />
              MindSpace Administration Owner Portal • Signed in as {user?.full_name}
              {user?.designation ? ` (${user.designation})` : ""}
            </div>
            <h2 className="font-bold text-2xl text-[#182B55]">Platform Growth, Profit, Org Controls &amp; Daily Support Planning</h2>
            <p className="text-xs text-[#454B59] mt-1">
              Manage enrolled colleges, subscriptions &amp; payment statuses, enable/disable platform modules, assign App Team counselors temporarily, and sanction team leaves.
            </p>
            {mailInfo && (
              <div className="mt-2 inline-flex flex-wrap items-center gap-2 rounded-xl bg-white/85 border border-[#E7E9EF] px-3 py-1.5 text-[11px] text-[#182B55]">
                <strong>Official Team Sender Email:</strong>{" "}
                <span className="font-mono font-bold">{mailInfo.from_email}</span>
                <span className="rounded-full bg-[#E5EFFB] px-2 py-0.5 font-bold uppercase text-[10px]">
                  Mode: {mailInfo.mode === "smtp" ? "Live SMTP" : mailInfo.mode === "resend" ? "Resend API" : "Local Outbox Preview (Add Gmail App Password in .env)"}
                </span>
              </div>
            )}
          </div>
          <button type="button" onClick={loadAll} className="btn-secondary text-xs inline-flex items-center gap-1.5">
            <RefreshCw className="h-3.5 w-3.5" /> Refresh Console
          </button>
        </div>

        {msg && <div className="rounded-2xl bg-[#E4F1E5] p-3.5 text-xs font-semibold text-[#166534]">{msg}</div>}
        {err && <div className="rounded-2xl bg-[#F8E5EF] p-3.5 text-xs font-semibold text-[#9D174D]">{err}</div>}

        {/* Executive KPI Cards */}
        <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
          <div className="pastel-card p-4 bg-white">
            <div className="flex items-center justify-between text-xs text-[#454B59]">
              <span>Enrolled / Live Orgs</span>
              <Building2 className="h-4 w-4 text-[#182B55]" />
            </div>
            <div className="text-2xl font-bold text-[#182B55] mt-1">
              {kpis.total_organizations ?? 0}{" "}
              <span className="text-xs font-semibold text-[#5E8C61]">({kpis.live_organizations ?? 0} Live)</span>
            </div>
          </div>

          <div className="pastel-card p-4 bg-white">
            <div className="flex items-center justify-between text-xs text-[#454B59]">
              <span>Professors / Students</span>
              <Users className="h-4 w-4 text-[#5E8C61]" />
            </div>
            <div className="text-2xl font-bold text-[#182B55] mt-1">
              {kpis.total_professors_registered ?? 0}{" "}
              <span className="text-xs font-semibold text-[#454B59]">Profs • {kpis.total_students_registered ?? 0} Students</span>
            </div>
          </div>

          <div className="pastel-card p-4 bg-white">
            <div className="flex items-center justify-between text-xs text-[#454B59]">
              <span>Monthly Revenue / Est. Profit</span>
              <DollarSign className="h-4 w-4 text-[#D97706]" />
            </div>
            <div className="text-2xl font-bold text-[#182B55] mt-1">
              ₹{(kpis.monthly_revenue_inr ?? 0).toLocaleString()}
              <span className="block text-xs font-semibold text-[#5E8C61]">
                Net Est. Profit: ₹{(kpis.estimated_profit_inr ?? 0).toLocaleString()}
              </span>
            </div>
          </div>

          <div className="pastel-card p-4 bg-white">
            <div className="flex items-center justify-between text-xs text-[#454B59]">
              <span>App Efficiency &amp; Temp Duties</span>
              <Activity className="h-4 w-4 text-[#9D174D]" />
            </div>
            <div className="text-2xl font-bold text-[#182B55] mt-1">
              {kpis.application_efficiency_pct ?? 98.4}%
              <span className="block text-xs font-semibold text-[#454B59]">
                {kpis.active_temp_duties ?? 0} active temp assignment(s)
              </span>
            </div>
          </div>
        </div>

        {/* Application Team & Administrator Owner Management */}
        <AppTeamManagementSection
          currentUser={user}
          onChanged={async () => {
            await loadAll();
            await refreshUser();
          }}
        />

        {/* Public Landing Page, About Us, Contact Us & Admin Notice Board Editor */}
        <LandingContentManager />

        {/* 7 Dedicated Application Management Graphs */}
        <div className="space-y-3">
          <h3 className="font-bold text-lg text-[#182B55]">Application Management Analytics (7 Executive Views)</h3>
          <div className="grid md:grid-cols-2 lg:grid-cols-3 gap-4">
            {/* 1. Revenue vs Cost & Profit */}
            <div className="pastel-card p-4 bg-white lg:col-span-2">
              <div className="text-xs font-bold text-[#182B55] mb-2">1. Monthly Revenue, Operating Cost &amp; Net Profit (INR)</div>
              <div className="h-56">
                <ResponsiveContainer width="100%" height="100%">
                  <AreaChart data={charts.revenue_profit_trend || []}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#E7E9EF" />
                    <XAxis dataKey="month" tick={{ fontSize: 11 }} />
                    <YAxis tick={{ fontSize: 11 }} />
                    <Tooltip />
                    <Legend wrapperStyle={{ fontSize: 11 }} />
                    <Area type="monotone" dataKey="revenue_inr" name="Revenue (₹)" stroke="#182B55" fill="#E5EFFB" />
                    <Area type="monotone" dataKey="profit_inr" name="Profit (₹)" stroke="#5E8C61" fill="#E4F1E5" />
                    <Line type="monotone" dataKey="cost_inr" name="Ops Cost (₹)" stroke="#D97706" />
                  </AreaChart>
                </ResponsiveContainer>
              </div>
            </div>

            {/* 2. Application Efficiency Benchmarks */}
            <div className="pastel-card p-4 bg-white">
              <div className="text-xs font-bold text-[#182B55] mb-2">2. Application Efficiency (%)</div>
              <div className="h-56">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={charts.efficiency_metrics || []} layout="vertical">
                    <CartesianGrid strokeDasharray="3 3" stroke="#E7E9EF" />
                    <XAxis type="number" domain={[0, 100]} tick={{ fontSize: 11 }} />
                    <YAxis dataKey="metric" type="category" width={110} tick={{ fontSize: 10 }} />
                    <Tooltip />
                    <Bar dataKey="pct" name="Score %" fill="#182B55" radius={[0, 6, 6, 0]} />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </div>

            {/* 3. Professors, Students & Specialists by Organization */}
            <div className="pastel-card p-4 bg-white">
              <div className="text-xs font-bold text-[#182B55] mb-2">3. Enrolled Roster by Organization</div>
              <div className="h-56">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={charts.members_by_org || []}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#E7E9EF" />
                    <XAxis dataKey="org" tick={{ fontSize: 10 }} />
                    <YAxis tick={{ fontSize: 11 }} />
                    <Tooltip />
                    <Legend wrapperStyle={{ fontSize: 10 }} />
                    <Bar dataKey="professors" name="Professors" fill="#182B55" radius={[4, 4, 0, 0]} />
                    <Bar dataKey="students" name="Students" fill="#B8A4D9" radius={[4, 4, 0, 0]} />
                    <Bar dataKey="specialists" name="Doctors/Counselors" fill="#5E8C61" radius={[4, 4, 0, 0]} />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </div>

            {/* 4. Subscription Payment Status Breakdown */}
            <div className="pastel-card p-4 bg-white">
              <div className="text-xs font-bold text-[#182B55] mb-2">4. Organization Payment Status</div>
              <div className="h-56">
                <ResponsiveContainer width="100%" height="100%">
                  <PieChart>
                    <Pie data={charts.payment_status_pie || []} dataKey="value" nameKey="name" outerRadius={72} label>
                      {(charts.payment_status_pie || []).map((_: any, idx: number) => (
                        <Cell key={idx} fill={PIE_COLORS[idx % PIE_COLORS.length]} />
                      ))}
                    </Pie>
                    <Tooltip />
                    <Legend wrapperStyle={{ fontSize: 11 }} />
                  </PieChart>
                </ResponsiveContainer>
              </div>
            </div>

            {/* 5. Enabled Platform Module Adoption */}
            <div className="pastel-card p-4 bg-white">
              <div className="text-xs font-bold text-[#182B55] mb-2">5. Module Adoption Across Organizations</div>
              <div className="h-56">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={charts.feature_adoption || []}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#E7E9EF" />
                    <XAxis dataKey="feature" tick={{ fontSize: 10 }} />
                    <YAxis tick={{ fontSize: 11 }} allowDecimals={false} />
                    <Tooltip />
                    <Bar dataKey="count" name="Active Orgs" fill="#5E8C61" radius={[6, 6, 0, 0]} />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </div>

            {/* 6. App Team Live Availability Distribution */}
            <div className="pastel-card p-4 bg-white">
              <div className="text-xs font-bold text-[#182B55] mb-2">6. App Team Live Status Distribution</div>
              <div className="h-52">
                <ResponsiveContainer width="100%" height="100%">
                  <PieChart>
                    <Pie data={charts.team_status_pie || []} dataKey="value" nameKey="name" innerRadius={35} outerRadius={68} label>
                      {(charts.team_status_pie || []).map((_: any, idx: number) => (
                        <Cell key={idx} fill={PIE_COLORS[(idx + 1) % PIE_COLORS.length]} />
                      ))}
                    </Pie>
                    <Tooltip />
                    <Legend wrapperStyle={{ fontSize: 11 }} />
                  </PieChart>
                </ResponsiveContainer>
              </div>
            </div>

            {/* 7. Campus Counselor Coverage vs Temp App Coverage */}
            <div className="pastel-card p-4 bg-white lg:col-span-2">
              <div className="text-xs font-bold text-[#182B55] mb-2">7. Counselor Coverage Across Enrolled Organizations</div>
              <div className="h-52">
                <ResponsiveContainer width="100%" height="100%">
                  <LineChart data={charts.org_coverage_bar || []}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#E7E9EF" />
                    <XAxis dataKey="status" tick={{ fontSize: 11 }} />
                    <YAxis tick={{ fontSize: 11 }} allowDecimals={false} />
                    <Tooltip />
                    <Bar dataKey="count" fill="#182B55" />
                    <Line type="monotone" dataKey="count" name="Organizations" stroke="#9D174D" strokeWidth={2.5} />
                  </LineChart>
                </ResponsiveContainer>
              </div>
            </div>
          </div>
        </div>

        {/* Enrolled Organizations Control Center */}
        <div className="pastel-card p-6 bg-white space-y-4">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div>
              <h3 className="font-bold text-lg text-[#182B55] flex items-center gap-2">
                <Layers className="h-5 w-5 text-[#182B55]" /> Enrolled Organizations, Payment &amp; Feature Module Management
              </h3>
              <p className="text-xs text-[#454B59]">
                Inspect registered professors &amp; students, toggle Live/Paused, manage Payment status &amp; fees, add/remove modules per organization, add staff, or assign a temporary App Counselor when no campus counselor is available.
              </p>
            </div>
          </div>

          {orgs.length === 0 ? (
            <p className="text-xs text-[#454B59]">No client organizations enrolled yet.</p>
          ) : (
            <div className="space-y-4">
              {orgs.map((org: any) => (
                <div key={org.id} className="rounded-2xl border border-[#E7E9EF] bg-[#FAFBFD] p-4 space-y-3 text-xs">
                  <div className="flex flex-wrap items-start justify-between gap-3">
                    <div className="space-y-1">
                      <div className="flex flex-wrap items-center gap-2">
                        <span className="font-bold text-base text-[#182B55]">{org.name}</span>
                        <span className="rounded-full bg-[#E5EFFB] px-2.5 py-0.5 text-[10px] font-bold text-[#182B55]">
                          {org.organization_code}
                        </span>
                        <span
                          className={`rounded-full px-2.5 py-0.5 text-[10px] font-bold ${
                            org.is_live ? "bg-[#E4F1E5] text-[#166534]" : "bg-[#E7E9EF] text-[#454B59]"
                          }`}
                        >
                          {org.is_live ? "LIVE" : "PAUSED"}
                        </span>
                        {org.needs_temp_counselor && (
                          <span className="rounded-full bg-[#FFF2CC] px-2.5 py-0.5 text-[10px] font-bold text-[#92400E]">
                            Needs Temp App Counselor ({org.available_campus_counselors} campus available)
                          </span>
                        )}
                      </div>
                      <div className="text-[#454B59]">
                        {org.org_type} • {org.city}, {org.country} • Contact: <strong>{org.contact_person}</strong> ({org.institution_email})
                      </div>
                      <div className="text-[#182B55] font-semibold">
                        Professors: {org.professor_count} • Students: {org.student_count} • Campus Counselors/Doctors: {org.counselor_doctor_count} • Active Accounts: {org.active_accounts}
                      </div>
                    </div>

                    <div className="flex flex-wrap items-center gap-2">
                      <select
                        value={org.payment_status}
                        onChange={(e) =>
                          updateOrg(org.id, { payment_status: e.target.value }, `Payment status set to ${e.target.value} for ${org.name}.`)
                        }
                        className="rounded-xl border border-[#E7E9EF] bg-white px-2.5 py-1.5 font-semibold"
                      >
                        <option value="paid">Payment: Paid</option>
                        <option value="trial">Payment: Trial</option>
                        <option value="pending">Payment: Pending</option>
                        <option value="overdue">Payment: Overdue</option>
                      </select>

                      <select
                        value={org.subscription_plan}
                        onChange={(e) => {
                          const plan = e.target.value;
                          const fee = plan === "Enterprise Campus" ? 25000 : plan === "Campus Pro" ? 15000 : 0;
                          updateOrg(org.id, { subscription_plan: plan, monthly_fee_inr: fee }, `Plan updated to ${plan} for ${org.name}.`);
                        }}
                        className="rounded-xl border border-[#E7E9EF] bg-white px-2.5 py-1.5 font-semibold"
                      >
                        <option value="Campus Pro">Campus Pro (₹15,000/mo)</option>
                        <option value="Enterprise Campus">Enterprise Campus (₹25,000/mo)</option>
                        <option value="Pilot Free">Pilot Free (₹0/mo)</option>
                      </select>

                      <button
                        type="button"
                        onClick={() => updateOrg(org.id, { is_live: !org.is_live }, `${org.name} marked ${!org.is_live ? "Live" : "Paused"}.`)}
                        className={`rounded-xl px-3 py-1.5 font-bold ${
                          org.is_live ? "bg-[#FFF2CC] text-[#92400E]" : "bg-[#E4F1E5] text-[#166534]"
                        }`}
                      >
                        {org.is_live ? "Pause Org" : "Set Live"}
                      </button>

                      <button
                        type="button"
                        onClick={() => setStaffOrg(org)}
                        className="rounded-xl bg-[#E8E0F5] px-3 py-1.5 font-bold text-[#182B55] inline-flex items-center gap-1"
                      >
                        <UserPlus className="h-3.5 w-3.5" /> Add Staff
                      </button>

                      <button
                        type="button"
                        onClick={() => setDutyForm((f) => ({ ...f, organization_id: org.id }))}
                        className="rounded-xl bg-[#E5EFFB] px-3 py-1.5 font-bold text-[#182B55] inline-flex items-center gap-1"
                      >
                        <PlusCircle className="h-3.5 w-3.5" /> Assign Temp Counselor
                      </button>

                      {confirmDeleteOrgId === org.id ? (
                        <div className="flex items-center gap-1">
                          <button type="button" onClick={() => deleteOrg(org)} className="rounded-xl bg-[#9D174D] text-white px-2.5 py-1.5 font-bold">
                            Confirm Remove
                          </button>
                          <button type="button" onClick={() => setConfirmDeleteOrgId(null)} className="rounded-xl bg-white border px-2 py-1.5">
                            Cancel
                          </button>
                        </div>
                      ) : (
                        <button
                          type="button"
                          onClick={() => setConfirmDeleteOrgId(org.id)}
                          className="rounded-xl bg-[#F8E5EF] px-2.5 py-1.5 text-[#9D174D] font-bold inline-flex items-center gap-1"
                        >
                          <Trash2 className="h-3.5 w-3.5" /> Remove
                        </button>
                      )}
                    </div>
                  </div>

                  {/* Add / Remove Platform Features for Organization */}
                  <div className="pt-2 border-t border-[#E7E9EF] flex flex-wrap items-center gap-2">
                    <span className="font-bold text-[#182B55] mr-1">Enabled Options:</span>
                    {AVAILABLE_MODULES.map((m) => {
                      const active = (org.enabled_modules || []).includes(m.id);
                      return (
                        <button
                          key={m.id}
                          type="button"
                          onClick={() => toggleModule(org, m.id)}
                          className={`rounded-xl px-2.5 py-1 text-[11px] font-semibold border transition ${
                            active
                              ? "bg-[#E4F1E5] border-[#5E8C61] text-[#166534]"
                              : "bg-white border-[#E7E9EF] text-[#454B59] line-through opacity-75"
                          }`}
                        >
                          {active ? "✓ " : "+ "}
                          {m.label}
                        </button>
                      );
                    })}
                  </div>

                  {org.temporary_duties?.length > 0 && (
                    <div className="rounded-xl bg-[#E8E0F5]/55 px-3 py-2 flex flex-wrap items-center gap-2">
                      <strong className="text-[#182B55]">Temporary App Coverage Active:</strong>
                      {org.temporary_duties.map((d: any) => (
                        <span key={d.duty_id} className="rounded-lg bg-white px-2 py-0.5 border border-[#E7E9EF] text-[11px]">
                          {d.specialist_name} ({d.assigned_role}) — {d.duty_date}
                        </span>
                      ))}
                    </div>
                  )}
                </div>
              ))}
            </div>
          )}

          {/* Inline Add Staff to Org Drawer */}
          {staffOrg && (
            <form onSubmit={createStaffForOrg} className="rounded-2xl bg-[#E5EFFB]/60 border border-[#B8A4D9] p-5 space-y-3 text-xs">
              <div className="flex items-center justify-between">
                <h4 className="font-bold text-sm text-[#182B55]">Add Member / Leader to {staffOrg.name}</h4>
                <button type="button" onClick={() => setStaffOrg(null)} className="text-[#454B59] font-bold">
                  Close ✕
                </button>
              </div>
              <div className="grid sm:grid-cols-3 gap-3">
                <input required placeholder="Full Name" value={staffForm.full_name} onChange={(e) => setStaffForm({ ...staffForm, full_name: e.target.value })} className="rounded-xl border bg-white px-3 py-2" />
                <input required type="email" placeholder="Official Email" value={staffForm.email} onChange={(e) => setStaffForm({ ...staffForm, email: e.target.value })} className="rounded-xl border bg-white px-3 py-2" />
                <select value={staffForm.role} onChange={(e) => setStaffForm({ ...staffForm, role: e.target.value })} className="rounded-xl border bg-white px-3 py-2">
                  <option value="principal">Principal</option>
                  <option value="hod">HOD</option>
                  <option value="professor">Professor / Faculty</option>
                  <option value="mentor">Mentor</option>
                  <option value="counselor">Campus Counselor</option>
                  <option value="doctor">Campus Doctor</option>
                </select>
                <input placeholder="Department" value={staffForm.department} onChange={(e) => setStaffForm({ ...staffForm, department: e.target.value })} className="rounded-xl border bg-white px-3 py-2" />
                <input placeholder="Mentoring Class" value={staffForm.mentoring_class} onChange={(e) => setStaffForm({ ...staffForm, mentoring_class: e.target.value })} className="rounded-xl border bg-white px-3 py-2" />
                <input placeholder="Phone Number" value={staffForm.phone_number} onChange={(e) => setStaffForm({ ...staffForm, phone_number: e.target.value })} className="rounded-xl border bg-white px-3 py-2" />
              </div>
              <PhotoInput
                label="Mandatory Profile Photo"
                value={staffForm.photo_url}
                onChange={(val) => setStaffForm({ ...staffForm, photo_url: val })}
                required
              />
              <button type="submit" className="btn-primary text-xs">
                Create Member &amp; Issue MindSpace Credentials
              </button>
            </form>
          )}
        </div>

        {/* Daily Team Planning & Temporary Duty Assignment */}
        <div className="grid lg:grid-cols-2 gap-6">
          <div className="pastel-card p-6 bg-white space-y-4">
            <h3 className="font-bold text-lg text-[#182B55] flex items-center gap-2">
              <CalendarClock className="h-5 w-5 text-[#182B55]" /> Daily App Team Planning &amp; Leave Coverage
            </h3>
            <p className="text-xs text-[#454B59]">
              See live status (Present / On Leave) across our Application Team and temporarily assign Present specialists to organizations without a campus counselor.
            </p>

            <div className="space-y-2">
              {roster.map((m: any) => (
                <div key={m.user_id} className="rounded-xl border border-[#E7E9EF] bg-[#FAFBFD] p-3 text-xs flex flex-wrap items-center justify-between gap-2">
                  <div>
                    <div className="font-bold text-[#182B55]">
                      {m.full_name}{" "}
                      <span className="font-normal text-[#454B59]">
                        ({m.role} • {m.application_id})
                      </span>
                    </div>
                    <div className="text-[11px] text-[#454B59]">
                      {m.assigned_organizations_today?.length > 0
                        ? `Covering today: ${m.assigned_organizations_today.join(", ")}`
                        : "Available for temporary assignment today"}
                    </div>
                  </div>
                  <span
                    className={`rounded-full px-2.5 py-0.5 text-[10px] font-bold uppercase ${
                      m.is_present
                        ? "bg-[#E4F1E5] text-[#166534]"
                        : m.availability_status === "on_leave"
                          ? "bg-[#F8E5EF] text-[#9D174D]"
                          : "bg-[#FFF2CC] text-[#92400E]"
                    }`}
                  >
                    {m.availability_status.replace(/_/g, " ")}
                  </span>
                </div>
              ))}
            </div>

            <form onSubmit={assignTempDuty} className="rounded-2xl bg-[#FFFDF9] border border-[#E7E9EF] p-4 space-y-2.5 text-xs">
              <div className="font-bold text-[#182B55]">Assign App Team Counselor / Doctor to Organization</div>
              <div className="grid sm:grid-cols-2 gap-2">
                <select
                  required
                  value={dutyForm.organization_id}
                  onChange={(e) => setDutyForm({ ...dutyForm, organization_id: e.target.value })}
                  className="rounded-xl border border-[#E7E9EF] bg-white px-2.5 py-2"
                >
                  <option value="">Select Organization...</option>
                  {orgs.map((o: any) => (
                    <option key={o.id} value={o.id}>
                      {o.name} {o.needs_temp_counselor ? "(No Campus Counselor)" : ""}
                    </option>
                  ))}
                </select>
                <select
                  required
                  value={dutyForm.assigned_user_id}
                  onChange={(e) => setDutyForm({ ...dutyForm, assigned_user_id: e.target.value })}
                  className="rounded-xl border border-[#E7E9EF] bg-white px-2.5 py-2"
                >
                  <option value="">Select App Specialist...</option>
                  {(dutyData?.available_specialists || []).map((s: any) => (
                    <option key={s.user_id} value={s.user_id}>
                      {s.full_name} ({s.role} • {s.availability_status})
                    </option>
                  ))}
                </select>
              </div>
              <input
                value={dutyForm.reason}
                onChange={(e) => setDutyForm({ ...dutyForm, reason: e.target.value })}
                placeholder="Duty planning note..."
                className="w-full rounded-xl border border-[#E7E9EF] bg-white px-3 py-2"
              />
              <button type="submit" className="btn-primary text-xs">
                Assign Temporary Duty
              </button>
            </form>

            {assignments.length > 0 && (
              <div className="space-y-2">
                <div className="font-bold text-xs text-[#182B55]">Active Duty Assignments ({assignments.length})</div>
                {assignments.map((d: any) => (
                  <div key={d.id} className="rounded-xl border border-[#E7E9EF] p-3 text-xs flex flex-wrap items-center justify-between gap-2">
                    <div>
                      <div className="font-bold text-[#182B55]">
                        {d.organization_name} → {d.specialist_name} ({d.assigned_role})
                      </div>
                      <div className="text-[11px] text-[#454B59]">
                        {d.duty_date}
                        {d.reassigned_from_name && ` • Reassigned from ${d.reassigned_from_name}`}
                      </div>
                    </div>
                    <button
                      type="button"
                      onClick={() => reassignDuty(d.id)}
                      className="rounded-xl bg-[#F8E5EF] px-3 py-1 text-[11px] font-bold text-[#9D174D]"
                    >
                      Transfer to Present Peer
                    </button>
                  </div>
                ))}
              </div>
            )}
          </div>

          {/* App Team Leave Sanction Queue */}
          <div className="pastel-card p-6 bg-white space-y-4">
            <h3 className="font-bold text-lg text-[#182B55] flex items-center gap-2">
              <CheckCircle2 className="h-5 w-5 text-[#5E8C61]" /> Application Team Leave Sanction Queue
            </h3>
            <p className="text-xs text-[#454B59]">
              All Application Team leave applications report to Administration Owners (Yuvraj Patil, Vidhi Patil, Payal Patil). Emergency leaves auto-transfer active organization duties.
            </p>
            {leaves.length === 0 ? (
              <p className="text-xs text-[#454B59]">No Application Team leave requests submitted yet.</p>
            ) : (
              <div className="space-y-2.5">
                {leaves.map((l) => (
                  <div key={l.id} className="rounded-2xl border border-[#E7E9EF] bg-[#FAFBFD] p-3.5 text-xs space-y-2">
                    <div className="flex flex-wrap items-center justify-between gap-2">
                      <div>
                        <span className="font-bold text-[#182B55]">{l.user_name}</span>{" "}
                        <span className="text-[#454B59]">({l.role})</span>
                        {l.is_emergency && (
                          <span className="ml-2 inline-flex items-center gap-1 rounded-full bg-[#F8E5EF] px-2 py-0.5 text-[10px] font-bold text-[#9D174D]">
                            <AlertTriangle className="h-3 w-3" /> EMERGENCY LEAVE
                          </span>
                        )}
                      </div>
                      <span
                        className={`rounded-full px-2.5 py-0.5 text-[10px] font-bold uppercase ${
                          l.status === "approved"
                            ? "bg-[#E4F1E5] text-[#166534]"
                            : l.status === "rejected"
                              ? "bg-[#F8E5EF] text-[#9D174D]"
                              : "bg-[#FFF2CC] text-[#92400E]"
                        }`}
                      >
                        {l.status}
                      </span>
                    </div>
                    <div className="text-[#454B59]">
                      {l.leave_type} • {l.start_date} → {l.end_date} ({l.days_count}d) • {l.reason}
                    </div>
                    {l.reassigned_to_name && (
                      <div className="rounded-xl bg-[#E5EFFB]/70 px-2.5 py-1.5 text-[11px] font-semibold text-[#182B55]">
                        Auto-Reassigned Active Duty → {l.reassigned_to_name}
                      </div>
                    )}
                    {l.status === "pending" && (
                      <div className="flex gap-2">
                        <button
                          type="button"
                          onClick={() => reviewLeave(l.id, "approved")}
                          className="rounded-xl bg-[#5E8C61] text-white px-3 py-1.5 font-bold"
                        >
                          Approve Leave
                        </button>
                        <button
                          type="button"
                          onClick={() => reviewLeave(l.id, "rejected")}
                          className="rounded-xl bg-[#F8E5EF] text-[#9D174D] px-3 py-1.5 font-bold"
                        >
                          Decline
                        </button>
                      </div>
                    )}
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>
      </div>
    </AppShell>
  );
}
