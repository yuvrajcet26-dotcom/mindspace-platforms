import React, { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import {
  Building2,
  CalendarOff,
  Check,
  ClipboardList,
  Copy,
  Download,
  MailPlus,
  ShieldAlert,
  ShieldCheck,
  UserCheck,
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
import { HierarchyMemberCreator } from "../../components/HierarchyMemberCreator";
import { ANALYTICS_TIMEFRAMES, ComprehensiveAnalyticsSuite } from "../../components/ComprehensiveAnalyticsSuite";
import { AppShell } from "../../components/Layout";
import { PhotoInput } from "../../components/PhotoInput";
import { useAuth } from "../../context/AuthContext";
import { AvailabilityBar } from "../individual/MemberDashboards";

const PIE_COLORS = ["#182B55", "#B8A4D9", "#5E8C61", "#F4D37B", "#E89EC2"];
const TIMEFRAMES = ANALYTICS_TIMEFRAMES;

export function OrgAdminDashboard() {
  const { user, refreshUser } = useAuth();
  const [range, setRange] = useState<string>("2w");
  const [viewMode, setViewMode] = useState<string>("academic_year_wise");
  const [academicYear, setAcademicYear] = useState<string>("2025-2026");
  const [studyYear, setStudyYear] = useState<string>("all");
  const [data, setData] = useState<any>(null);
  const [sup, setSup] = useState<any>(null);
  const [reports, setReports] = useState<any[]>([]);
  const [surveys, setSurveys] = useState<any[]>([]);
  const [orgMeta, setOrgMeta] = useState<any>(null);
  const [availability, setAvailability] = useState(user?.availability_status || "available");
  const [surveyForm, setSurveyForm] = useState({ title: "", description: "", q1: "", q2: "" });
  const [notice, setNotice] = useState<string | null>(null);

  const load = (r = range, v = viewMode, ay = academicYear, sy = studyYear) => {
    const q = `range=${r}&view_mode=${v}&academic_year=${encodeURIComponent(ay)}&study_year=${sy}`;
    apiRequest(`/analytics/organization?${q}`).then(setData).catch(() => {});
    apiRequest(`/institutional/supervision?${q}`).then(setSup).catch(() => {});
    apiRequest<any[]>("/institutional/hierarchy/reports").then(setReports).catch(() => {});
    apiRequest<any[]>("/institutional/surveys").then(setSurveys).catch(() => {});
    apiRequest<any>("/organizations/my").then(setOrgMeta).catch(() => {});
  };

  const resendRoleCodes = async () => {
    try {
      const res = await apiRequest<any>("/organizations/role-codes/email", { method: "POST" });
      setNotice(`All role-specific college affiliation codes emailed to ${res.institution_email}.`);
    } catch {
      setNotice("Could not email role codes right now.");
    }
  };

  useEffect(() => {
    load(range, viewMode, academicYear, studyYear);
  }, [range, viewMode, academicYear, studyYear]);

  const createSurvey = async (e: React.FormEvent) => {
    e.preventDefault();
    await apiRequest("/institutional/surveys", {
      method: "POST",
      body: JSON.stringify({
        title: surveyForm.title,
        description: surveyForm.description,
        questions: [surveyForm.q1, surveyForm.q2].filter(Boolean),
      }),
    });
    setNotice("Institutional wellbeing survey published to all campus students.");
    setSurveyForm({ title: "", description: "", q1: "", q2: "" });
    load(range);
  };

  const counts = data?.counts || {};
  const trends = data?.semester_trends || [];
  const resEng = data?.resource_engagement || [];
  const liveDist = data?.live_wellbeing_distribution;
  const charts = sup?.visual_charts || {};

  return (
    <AppShell title="Organization Administrator Dashboard">
      <div className="space-y-6">
        <AvailabilityBar
          current={availability}
          onUpdated={(s) => {
            setAvailability(s);
            refreshUser();
          }}
        />

        {notice && <div className="rounded-2xl bg-[#E4F1E5] p-3.5 text-xs font-semibold text-[#182B55]">{notice}</div>}

        <div className="pastel-card p-4 bg-[#E4F1E5]/70 flex items-start gap-3 text-xs sm:text-sm text-[#182B55]">
          <ShieldCheck className="h-5 w-5 shrink-0 mt-0.5" />
          <div>
            <strong>Privacy & Anonymity Enforced:</strong>{" "}
            {data?.privacy_guarantee || "Only aggregated, anonymized campus insights are displayed."}
          </div>
        </div>

        {/* Role-Specific College Codes & Organization Hierarchy Actions */}
        {orgMeta && (
          <div className="pastel-card p-6 bg-white space-y-4">
            <div className="flex flex-wrap items-center justify-between gap-3">
              <div>
                <h2 className="font-bold text-lg text-[#182B55] flex items-center gap-2">
                  <Building2 className="h-5 w-5" /> Role-Specific College Affiliation Codes — {orgMeta.name}
                </h2>
                <p className="text-xs text-[#454B59]">
                  Unique code for each role (Student, Doctor, Counselor, Professor, Mentor, HOD, Principal, Admin). Share each role&apos;s code strictly with that group so members can self-register, or create accounts directly below.
                </p>
              </div>
              <div className="flex flex-wrap gap-2">
                <button type="button" onClick={resendRoleCodes} className="btn-secondary text-xs py-2 px-3">
                  <MailPlus className="h-3.5 w-3.5" /> Email Codes to Admin
                </button>
                <Link to="/org/users" className="btn-primary text-xs py-2 px-3">
                  <UserCheck className="h-3.5 w-3.5" /> Approve &amp; Manage Members ({counts.pending_approvals ?? 0} Pending)
                </Link>
              </div>
            </div>
            <div className="grid grid-cols-2 sm:grid-cols-4 gap-2.5 text-xs">
              {Object.entries(orgMeta.role_codes || {}).map(([roleKey, code]: any) => (
                <div key={roleKey} className="rounded-2xl bg-[#FAFBFD] border border-[#E7E9EF] p-3 space-y-1">
                  <div className="text-[10px] font-bold uppercase text-[#6D569C]">{roleKey.replace(/_/g, " ")} Code</div>
                  <div className="font-mono font-extrabold text-[#182B55] flex items-center justify-between gap-1">
                    <span className="truncate">{code}</span>
                    <button
                      type="button"
                      onClick={() => {
                        navigator.clipboard?.writeText(code);
                        setNotice(`Copied ${roleKey} code: ${code}`);
                      }}
                      className="text-[#454B59] hover:text-[#182B55]"
                      title="Copy Code"
                    >
                      <Copy className="h-3.5 w-3.5" />
                    </button>
                  </div>
                </div>
              ))}
            </div>
          </div>
        )}

        <HierarchyMemberCreator
          allowedRoles={[
            { value: "principal", label: "Organization Principal" },
            { value: "hod", label: "Head of Department (HOD)" },
            { value: "professor", label: "Professor / Faculty" },
            { value: "mentor", label: "Class Mentor" },
            { value: "counselor", label: "Campus Counselor" },
            { value: "doctor", label: "Campus Doctor" },
            { value: "student", label: "Student" },
            { value: "org_admin", label: "Co-Organization Admin" },
          ]}
          defaultRole="principal"
          title="Create Organization Principal & Leadership Authorities"
          subtitle="Create a Principal (who can create HODs), HODs (who create Professors & Doctors), or Professors, Counselors, Doctors, and Students directly."
          onCreated={() => load(range)}
        />

        {/* KPI Cards */}
        <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
          <div className="pastel-card p-5 bg-[#E5EFFB]/50">
            <div className="text-xs text-[#454B59]">Registered Students</div>
            <div className="text-2xl font-extrabold text-[#182B55] mt-1">{counts.total_students ?? 0}</div>
          </div>
          <div className="pastel-card p-5 bg-[#E8E0F5]/50">
            <div className="text-xs text-[#454B59]">Registered Professors</div>
            <div className="text-2xl font-extrabold text-[#182B55] mt-1">{counts.total_professors ?? 0}</div>
          </div>
          <div className="pastel-card p-5 bg-[#E4F1E5]/50">
            <div className="text-xs text-[#454B59]">Overall Campus Wellbeing</div>
            <div className="text-2xl font-extrabold text-[#182B55] mt-1">{counts.overall_wellbeing_pct ?? 74.5}%</div>
          </div>
          <div className="pastel-card p-5 bg-[#FFF2CC]/70">
            <div className="text-xs text-[#454B59]">Pending Approvals</div>
            <div className="text-2xl font-extrabold text-[#182B55] mt-1">{counts.pending_approvals ?? 0}</div>
          </div>
        </div>

        <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
          <div className="pastel-card p-4">
            <div className="text-xs text-[#454B59]">Active Accounts</div>
            <div className="text-xl font-bold text-[#182B55]">{counts.active_accounts ?? 0}</div>
          </div>
          <div className="pastel-card p-4">
            <div className="text-xs text-[#454B59]">Check-in Participation</div>
            <div className="text-xl font-bold text-[#182B55]">{counts.completed_checkins ?? 0}</div>
          </div>
          <div className="pastel-card p-4">
            <div className="text-xs text-[#454B59]">Counseling Appointments</div>
            <div className="text-xl font-bold text-[#182B55]">{counts.appointments_total ?? 0}</div>
          </div>
          <div className="pastel-card p-4">
            <div className="text-xs text-[#454B59]">Custom Survey Responses</div>
            <div className="text-xl font-bold text-[#182B55]">{counts.custom_survey_participants ?? 0}</div>
          </div>
        </div>

        {/* Timeframe Selector */}
        <div className="flex flex-wrap justify-between items-center gap-3">
          <h2 className="font-bold text-lg text-[#182B55]">6-Chart Campus Wellbeing Visual Suite</h2>
          <div className="flex flex-wrap gap-1.5 bg-white p-1 rounded-2xl border border-[#E7E9EF]">
            {TIMEFRAMES.map((tf) => (
              <button
                key={tf.id}
                type="button"
                onClick={() => setRange(tf.id)}
                className={`px-3 py-1.5 rounded-xl text-xs font-bold ${
                  range === tf.id ? "bg-[#182B55] text-white" : "text-[#454B59]"
                }`}
              >
                {tf.label}
              </button>
            ))}
          </div>
        </div>

        {/* 6 Charts */}
        <div className="grid md:grid-cols-2 lg:grid-cols-3 gap-6">
          <div className="pastel-card p-5 space-y-2">
            <div className="flex justify-between items-center">
              <h3 className="font-bold text-sm text-[#182B55]">1. Semester Trends (Start / Mid / End)</h3>
              <span className="rounded-full bg-[#FFF2CC] px-2 py-0.5 text-[10px] font-bold">Demo Curve</span>
            </div>
            <div className="h-56">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={trends}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#E7E9EF" />
                  <XAxis dataKey="period_label" tick={{ fontSize: 10 }} />
                  <YAxis tick={{ fontSize: 10 }} />
                  <Tooltip />
                  <Legend />
                  <Bar dataKey="mild_pct" name="Steady %" fill="#9ED5A2" radius={[6, 6, 0, 0]} />
                  <Bar dataKey="moderate_pct" name="Moderate %" fill="#F4D37B" radius={[6, 6, 0, 0]} />
                  <Bar dataKey="elevated_pct" name="Elevated %" fill="#E89EC2" radius={[6, 6, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          </div>

          <div className="pastel-card p-5 space-y-2">
            <h3 className="font-bold text-sm text-[#182B55]">2. Start → Mid → Current Trajectory</h3>
            <div className="h-56">
              <ResponsiveContainer width="100%" height="100%">
                <AreaChart data={data?.timeframe_trend || []}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#E7E9EF" />
                  <XAxis dataKey="label" tick={{ fontSize: 10 }} />
                  <YAxis domain={[0, 100]} />
                  <Tooltip />
                  <Area type="monotone" dataKey="wellbeing_pct" name="Wellbeing %" stroke="#182B55" fill="#E5EFFB" />
                  <Area type="monotone" dataKey="participation_pct" name="Participation %" stroke="#5E8C61" fill="#E4F1E5" />
                </AreaChart>
              </ResponsiveContainer>
            </div>
          </div>

          <div className="pastel-card p-5 space-y-2">
            <h3 className="font-bold text-sm text-[#182B55]">3. 1W / 2W / Year / All-Time Curve</h3>
            <div className="h-56">
              <ResponsiveContainer width="100%" height="100%">
                <LineChart data={charts.timeframe_comparison || []}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#E7E9EF" />
                  <XAxis dataKey="period" tick={{ fontSize: 10 }} />
                  <YAxis domain={[0, 100]} />
                  <Tooltip />
                  <Line type="monotone" dataKey="wellbeing_pct" name="Wellbeing %" stroke="#B8A4D9" strokeWidth={2.5} />
                </LineChart>
              </ResponsiveContainer>
            </div>
          </div>

          <div className="pastel-card p-5 space-y-2">
            <h3 className="font-bold text-sm text-[#182B55]">4. Aggregated Campus Status Split</h3>
            <div className="h-56">
              <ResponsiveContainer width="100%" height="100%">
                <PieChart>
                  <Pie data={charts.status_pie || []} dataKey="value" nameKey="name" outerRadius={68} label>
                    {(charts.status_pie || []).map((_: any, i: number) => (
                      <Cell key={i} fill={PIE_COLORS[i % PIE_COLORS.length]} />
                    ))}
                  </Pie>
                  <Tooltip />
                </PieChart>
              </ResponsiveContainer>
            </div>
          </div>

          <div className="pastel-card p-5 space-y-2">
            <h3 className="font-bold text-sm text-[#182B55]">5. Domain Balance Averages (%)</h3>
            <div className="h-56">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={charts.domain_averages || []}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#E7E9EF" />
                  <XAxis dataKey="domain" tick={{ fontSize: 10 }} />
                  <YAxis domain={[0, 100]} />
                  <Tooltip />
                  <Bar dataKey="pct" name="Score %" fill="#182B55" radius={[6, 6, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          </div>

          <div className="pastel-card p-5 space-y-2">
            <h3 className="font-bold text-sm text-[#182B55]">6. Resource Hub Engagement</h3>
            <div className="h-56">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={resEng}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#E7E9EF" />
                  <XAxis dataKey="category" tick={{ fontSize: 9 }} />
                  <YAxis />
                  <Tooltip />
                  <Bar dataKey="interactions" name="Engagements" fill="#F4D37B" radius={[6, 6, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          </div>
        </div>

        {/* Full 9-Chart Dynamic Multi-Dimension Analytics Suite + Authority Actions + 7-Format Export */}
        <ComprehensiveAnalyticsSuite
          mode="authority"
          showAuthoritySuggestions
          data={data}
          range={range}
          onRangeChange={setRange}
          viewMode={viewMode}
          onViewModeChange={setViewMode}
          academicYear={academicYear}
          onAcademicYearChange={setAcademicYear}
          studyYear={studyYear}
          onStudyYearChange={setStudyYear}
          title="Campus Wellbeing & Academic-Year Analytics Suite"
        />

        {/* K-Anonymity Check + Principal/HOD Hierarchy Reports + Survey Launcher */}
        <div className="grid lg:grid-cols-12 gap-6">
          <div className="lg:col-span-6 space-y-6">
            <div className="pastel-card p-6 space-y-3">
              <h3 className="font-bold text-base text-[#182B55]">Live Campus Cohort Suppression Check</h3>
              {liveDist?.suppressed ? (
                <div className="rounded-2xl bg-[#FFF2CC]/70 p-4 text-xs text-[#182B55] flex gap-2">
                  <ShieldAlert className="h-5 w-5 shrink-0" />
                  <div>
                    <div className="font-bold">Group Suppressed for Privacy (n = {liveDist.cohort_size})</div>
                    <p className="text-[#454B59] mt-1">{liveDist.reason}</p>
                  </div>
                </div>
              ) : (
                <div className="text-xs text-[#454B59]">
                  Cohort Size: {liveDist?.cohort_size ?? 0} — Low: {liveDist?.distribution?.LOW ?? 0}, Moderate:{" "}
                  {liveDist?.distribution?.MODERATE ?? 0}, High/Safety: {liveDist?.distribution?.HIGH_OR_SAFETY ?? 0}
                </div>
              )}
            </div>

            <div className="pastel-card p-6 space-y-3">
              <h3 className="font-bold text-base text-[#182B55]">Principal & HOD Institutional Reports ({reports.length})</h3>
              {reports.length === 0 ? (
                <p className="text-xs text-[#454B59]">No reports forwarded by Principal or HODs yet.</p>
              ) : (
                reports.slice(0, 5).map((r) => (
                  <div key={r.id} className="rounded-2xl border border-[#E7E9EF] p-3.5 bg-[#FFFDF9] text-xs space-y-1">
                    <div className="flex justify-between font-bold text-[#182B55]">
                      <span>{r.title}</span>
                      <span className="capitalize rounded-full bg-[#E5EFFB] px-2 py-0.5 text-[10px]">
                        {r.status.replace(/_/g, " ")}
                      </span>
                    </div>
                    <div className="text-[#454B59]">
                      From {r.sender_name} ({r.sender_role}) • {r.department}
                    </div>
                    <p className="text-[#454B59]">{r.summary_text}</p>
                  </div>
                ))
              )}
            </div>
          </div>

          <form onSubmit={createSurvey} className="lg:col-span-6 pastel-card p-6 space-y-3 h-fit">
            <h3 className="font-bold text-lg text-[#182B55] flex items-center gap-2">
              <ClipboardList className="h-5 w-5" /> Conduct Campus Wellbeing Survey
            </h3>
            <p className="text-xs text-[#454B59]">
              Send custom feedback & pulse surveys to students belonging to your organization.
            </p>
            <input required placeholder="Survey Title" value={surveyForm.title} onChange={(e) => setSurveyForm({ ...surveyForm, title: e.target.value })} className="w-full rounded-2xl border border-[#E7E9EF] px-3 py-2 text-sm" />
            <input placeholder="Short description" value={surveyForm.description} onChange={(e) => setSurveyForm({ ...surveyForm, description: e.target.value })} className="w-full rounded-2xl border border-[#E7E9EF] px-3 py-2 text-sm" />
            <input required placeholder="Question 1" value={surveyForm.q1} onChange={(e) => setSurveyForm({ ...surveyForm, q1: e.target.value })} className="w-full rounded-2xl border border-[#E7E9EF] px-3 py-2 text-sm" />
            <input placeholder="Question 2 (optional)" value={surveyForm.q2} onChange={(e) => setSurveyForm({ ...surveyForm, q2: e.target.value })} className="w-full rounded-2xl border border-[#E7E9EF] px-3 py-2 text-sm" />
            <button type="submit" className="btn-primary text-xs">Publish Campus Survey</button>
            {surveys.length > 0 && (
              <div className="pt-2 text-xs text-[#454B59] space-y-1">
                <strong>Published Surveys:</strong>{" "}
                {surveys.map((s) => `${s.title} (${s.response_count} responses)`).join(" • ")}
              </div>
            )}
          </form>
        </div>
      </div>
    </AppShell>
  );
}

export function OrgUserManagementPage() {
  const [members, setMembers] = useState<any[]>([]);
  const [invites, setInvites] = useState<any[]>([]);
  const [leaves, setLeaves] = useState<any[]>([]);
  const [inviteForm, setInviteForm] = useState({ email: "", intended_role: "student", department: "Computer Science" });
  const [broadcast, setBroadcast] = useState({ title: "", message: "", target_role: "all" });
  const [staffForm, setStaffForm] = useState({
    full_name: "",
    username: "",
    email: "",
    password: "",
    role: "professor" as "professor" | "mentor" | "counselor" | "doctor" | "hod" | "principal" | "student",
    photo_url: "",
    phone_number: "+91-98200-00001",
    department: "Computer Engineering",
    mentoring_class: "TE-Comp-A",
    org_subrole: "mentor",
    experience_years: 6,
    qualifications: "M.Tech / Ph.D.",
    bio: "",
  });
  const [notice, setNotice] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [staffSubmitting, setStaffSubmitting] = useState(false);

  const load = () => {
    apiRequest<any[]>("/organizations/members").then(setMembers).catch(() => {});
    apiRequest<any[]>("/organizations/invitations").then(setInvites).catch(() => {});
    apiRequest<any[]>("/organizations/leaves").then(setLeaves).catch(() => {});
  };

  useEffect(() => {
    load();
  }, []);

  const addStaff = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setNotice(null);
    const needsPhoto = ["professor", "counselor", "doctor", "hod", "principal"].includes(staffForm.role);
    if (needsPhoto && (!staffForm.photo_url.trim() || staffForm.photo_url.trim().length < 5)) {
      setError(`Profile photo is mandatory for ${staffForm.role}.`);
      return;
    }
    setStaffSubmitting(true);
    try {
      const cleanUsername = staffForm.username.trim()
        ? staffForm.username.trim().toLowerCase().replace(/\s+/g, "_").replace(/[^a-zA-Z0-9_.-]/g, "_")
        : null;
      const res = await apiRequest<any>("/organizations/staff", {
        method: "POST",
        body: JSON.stringify({
          full_name: staffForm.full_name.trim(),
          username: cleanUsername,
          email: staffForm.email.trim().toLowerCase(),
          password: staffForm.password.trim() || null,
          role: staffForm.role,
          photo_url: staffForm.photo_url.trim(),
          phone_number: (staffForm.phone_number || "+91-98200-00001").trim(),
          department: (staffForm.department || "Computer Engineering").trim(),
          mentoring_class: staffForm.role === "professor" ? staffForm.mentoring_class : null,
          org_subrole: staffForm.role === "professor" ? staffForm.org_subrole : staffForm.role,
          experience_years: Number.isFinite(Number(staffForm.experience_years)) ? Number(staffForm.experience_years) : 5,
          qualifications: (staffForm.qualifications || "M.Phil / PhD / MD").trim(),
          bio: (staffForm.bio || `${staffForm.role.toUpperCase()} — ${staffForm.department}`).trim(),
        }),
      });
      setNotice(
        `Added ${res.full_name} (${res.role})! Generated MindSpace ID: ${res.application_id} — default password & ID emailed (${res.delivery?.mode || "sent"}).`
      );
      setStaffForm({
        ...staffForm,
        full_name: "",
        username: "",
        email: "",
        password: "",
        photo_url: "",
        bio: "",
      });
      load();
    } catch (err: any) {
      setError(err.message || "Could not add staff member.");
    } finally {
      setStaffSubmitting(false);
    }
  };

  const updateStatus = async (membershipId: string, status: string, role?: string) => {
    await apiRequest(`/organizations/members/${membershipId}`, {
      method: "PATCH",
      body: JSON.stringify({ status, role_in_org: role }),
    });
    setNotice(`Membership updated to ${status}.`);
    load();
  };

  const removeMember = async (membershipId: string, fullName: string) => {
    await apiRequest(`/organizations/members/${membershipId}`, { method: "DELETE" });
    setNotice(`Removed ${fullName} from organization.`);
    load();
  };

  const decideLeave = async (leaveId: string, status: "approved" | "rejected") => {
    await apiRequest(`/organizations/leaves/${leaveId}`, {
      method: "PATCH",
      body: JSON.stringify({ status }),
    });
    setNotice(`Leave application marked ${status}.`);
    load();
  };

  const sendInvite = async (e: React.FormEvent) => {
    e.preventDefault();
    const res = await apiRequest<any>("/organizations/invitations", {
      method: "POST",
      body: JSON.stringify(inviteForm),
    });
    setNotice(`Invitation sent to ${res.email}. Token: ${res.invitation_token} (Mode: ${res.delivery.mode})`);
    setInviteForm({ email: "", intended_role: "student", department: "Computer Science" });
    load();
  };

  const sendBroadcast = async (e: React.FormEvent) => {
    e.preventDefault();
    const res = await apiRequest<{ sent_count: number }>("/organizations/notifications/broadcast", {
      method: "POST",
      body: JSON.stringify(broadcast),
    });
    setNotice(`Notification delivered to ${res.sent_count} approved member(s).`);
    setBroadcast({ title: "", message: "", target_role: "all" });
  };

  return (
    <AppShell title="Organization Staff, Faculty, Counselors, Doctors & Approvals">
      <div className="space-y-6">
        {notice && <div className="rounded-2xl bg-[#E4F1E5] p-3.5 text-xs font-semibold text-[#182B55]">{notice}</div>}
        {error && <div className="rounded-2xl bg-[#F8E5EF] p-3.5 text-xs font-semibold text-[#9D174D]">{error}</div>}

        {/* Add Multiple Professors, Counselors, Doctors, HODs, Principals */}
        <form onSubmit={addStaff} className="pastel-card p-6 space-y-4 bg-[#E5EFFB]/35">
          <h2 className="font-bold text-lg text-[#182B55] flex items-center gap-2">
            <UserPlus className="h-5 w-5" /> Add Professors, Counselors, Doctors, HODs & Principals (Mandatory Photo)
          </h2>
          <PhotoInput
            label={
              ["professor", "counselor", "doctor", "hod", "principal"].includes(staffForm.role)
                ? "Staff / Faculty Profile Photo (Mandatory)"
                : "Profile Photo (Optional for Students/Mentors)"
            }
            required={["professor", "counselor", "doctor", "hod", "principal"].includes(staffForm.role)}
            value={staffForm.photo_url}
            onChange={(val) => setStaffForm({ ...staffForm, photo_url: val })}
          />
          <div className="grid sm:grid-cols-2 lg:grid-cols-4 gap-3">
            <input required placeholder="Full Name *" value={staffForm.full_name} onChange={(e) => setStaffForm({ ...staffForm, full_name: e.target.value })} className="rounded-xl border border-[#E7E9EF] bg-white px-3 py-2 text-sm" />
            <input placeholder="User ID (Auto MindSpace ID if blank)" value={staffForm.username} onChange={(e) => setStaffForm({ ...staffForm, username: e.target.value })} className="rounded-xl border border-[#E7E9EF] bg-white px-3 py-2 text-sm" />
            <input required type="email" placeholder="Official Email *" value={staffForm.email} onChange={(e) => setStaffForm({ ...staffForm, email: e.target.value })} className="rounded-xl border border-[#E7E9EF] bg-white px-3 py-2 text-sm" />
            <input type="password" placeholder="Default Password (Auto if blank)" value={staffForm.password} onChange={(e) => setStaffForm({ ...staffForm, password: e.target.value })} className="rounded-xl border border-[#E7E9EF] bg-white px-3 py-2 text-sm" />
          </div>
          <div className="grid sm:grid-cols-2 lg:grid-cols-4 gap-3">
            <select value={staffForm.role} onChange={(e) => setStaffForm({ ...staffForm, role: e.target.value as any })} className="rounded-xl border border-[#E7E9EF] bg-white px-3 py-2 text-sm font-semibold">
              <option value="professor">Professor / Class Mentor</option>
              <option value="mentor">Mentor</option>
              <option value="counselor">Campus Counselor</option>
              <option value="doctor">Campus Doctor</option>
              <option value="hod">Head of Department (HOD)</option>
              <option value="principal">Principal</option>
              <option value="student">Student</option>
            </select>
            <input required placeholder="Department" value={staffForm.department} onChange={(e) => setStaffForm({ ...staffForm, department: e.target.value })} className="rounded-xl border border-[#E7E9EF] bg-white px-3 py-2 text-sm" />
            <input required minLength={5} placeholder="Phone Number (min 5 digits)" value={staffForm.phone_number} onChange={(e) => setStaffForm({ ...staffForm, phone_number: e.target.value })} className="rounded-xl border border-[#E7E9EF] bg-white px-3 py-2 text-sm" />
            <input placeholder="Qualifications (e.g. M.D. / Ph.D.)" value={staffForm.qualifications} onChange={(e) => setStaffForm({ ...staffForm, qualifications: e.target.value })} className="rounded-xl border border-[#E7E9EF] bg-white px-3 py-2 text-sm" />
          </div>
          {staffForm.role === "professor" && (
            <div className="grid sm:grid-cols-2 gap-3">
              <input placeholder="Mentoring Class (e.g. TE-Comp-B)" value={staffForm.mentoring_class} onChange={(e) => setStaffForm({ ...staffForm, mentoring_class: e.target.value })} className="rounded-xl border border-[#E7E9EF] bg-white px-3 py-2 text-sm" />
              <select value={staffForm.org_subrole} onChange={(e) => setStaffForm({ ...staffForm, org_subrole: e.target.value })} className="rounded-xl border border-[#E7E9EF] bg-white px-3 py-2 text-sm">
                <option value="mentor">Role in Org: Trusted Student Mentor</option>
                <option value="counselor">Role in Org: Faculty Counselor</option>
                <option value="professor">Role in Org: Academic Professor</option>
              </select>
            </div>
          )}
          {error && <div className="rounded-xl bg-[#F8E5EF] px-3.5 py-2.5 text-xs font-semibold text-[#9D174D]">{error}</div>}
          {notice && <div className="rounded-xl bg-[#E4F1E5] px-3.5 py-2.5 text-xs font-semibold text-[#166534]">{notice}</div>}
          <div className="grid sm:grid-cols-4 gap-3 items-center">
            <input type="number" min={0} max={60} placeholder="Experience Years" value={staffForm.experience_years} onChange={(e) => setStaffForm({ ...staffForm, experience_years: Number(e.target.value) })} className="rounded-xl border border-[#E7E9EF] bg-white px-3 py-2 text-sm" />
            <input placeholder="Short specialty / support bio" value={staffForm.bio} onChange={(e) => setStaffForm({ ...staffForm, bio: e.target.value })} className="sm:col-span-2 rounded-xl border border-[#E7E9EF] bg-white px-3 py-2 text-sm" />
            <button type="submit" disabled={staffSubmitting} className="btn-primary text-xs justify-center py-2.5">
              <UserPlus className="h-4 w-4" /> {staffSubmitting ? "Creating..." : "Create Staff Account"}
            </button>
          </div>
        </form>

        {/* Invitations & Broadcast */}
        <div className="grid lg:grid-cols-2 gap-6">
          <form onSubmit={sendInvite} className="pastel-card p-6 space-y-3">
            <h2 className="font-bold text-lg text-[#182B55] flex items-center gap-2">
              <MailPlus className="h-5 w-5" /> Invite Student or Professor
            </h2>
            <input required type="email" placeholder="Institution email" value={inviteForm.email} onChange={(e) => setInviteForm({ ...inviteForm, email: e.target.value })} className="w-full rounded-2xl border border-[#E7E9EF] px-4 py-2.5 text-sm" />
            <div className="grid grid-cols-2 gap-3">
              <select value={inviteForm.intended_role} onChange={(e) => setInviteForm({ ...inviteForm, intended_role: e.target.value })} className="rounded-2xl border border-[#E7E9EF] bg-white px-3 py-2 text-sm">
                <option value="student">Student</option>
                <option value="professor">Professor</option>
                <option value="counselor">Counselor</option>
                <option value="doctor">Doctor</option>
                <option value="hod">HOD</option>
                <option value="principal">Principal</option>
              </select>
              <input placeholder="Department" value={inviteForm.department} onChange={(e) => setInviteForm({ ...inviteForm, department: e.target.value })} className="rounded-2xl border border-[#E7E9EF] px-3 py-2 text-sm" />
            </div>
            <button type="submit" className="btn-primary text-xs py-2.5">Send Invitation</button>
          </form>

          <form onSubmit={sendBroadcast} className="pastel-card p-6 space-y-3">
            <h2 className="font-bold text-lg text-[#182B55] flex items-center gap-2">
              <Users className="h-5 w-5" /> Campus Notification Broadcast
            </h2>
            <input required placeholder="Notification title" value={broadcast.title} onChange={(e) => setBroadcast({ ...broadcast, title: e.target.value })} className="w-full rounded-2xl border border-[#E7E9EF] px-4 py-2.5 text-sm" />
            <textarea required rows={2} placeholder="Message for members..." value={broadcast.message} onChange={(e) => setBroadcast({ ...broadcast, message: e.target.value })} className="w-full rounded-2xl border border-[#E7E9EF] px-4 py-2.5 text-sm" />
            <div className="flex gap-3">
              <select value={broadcast.target_role} onChange={(e) => setBroadcast({ ...broadcast, target_role: e.target.value })} className="rounded-2xl border border-[#E7E9EF] bg-white px-3 py-2 text-sm">
                <option value="all">All Approved Members</option>
                <option value="student">Students Only</option>
                <option value="professor">Professors Only</option>
                <option value="counselor">Counselors Only</option>
                <option value="doctor">Doctors Only</option>
                <option value="hod">HODs Only</option>
              </select>
              <button type="submit" className="btn-primary text-xs py-2.5">Send Notification</button>
            </div>
          </form>
        </div>

        {/* Leave Applications Approval Queue */}
        <div className="pastel-card p-6 space-y-3">
          <h2 className="font-bold text-lg text-[#182B55] flex items-center gap-2">
            <CalendarOff className="h-5 w-5" /> Campus Leave Applications Reported to Organization Admin ({leaves.length})
          </h2>
          <p className="text-xs text-[#454B59]">
            All leave applications from Principal, HOD, Professors, Doctors, Counselors, and Mentors in your organization route here for approval. Approved employees set status to On Leave before logout and Present on return.
          </p>
          {leaves.length === 0 ? (
            <p className="text-xs text-[#454B59]">No leave applications submitted yet.</p>
          ) : (
            <div className="space-y-2">
              {leaves.map((lv) => (
                <div key={lv.id} className="rounded-2xl border border-[#E7E9EF] p-3.5 flex flex-wrap justify-between items-center gap-3 text-xs">
                  <div>
                    <div className="font-bold text-[#182B55]">
                      {lv.full_name} ({lv.role.replace(/_/g, " ")}) — <span className="capitalize">{lv.leave_type.replace(/_/g, " ")}</span> • <span className="font-mono text-[10px]">{lv.application_id}</span>
                    </div>
                    <div className="text-[#454B59]">
                      {lv.start_date} to {lv.end_date} ({lv.days_count} day(s)) • {lv.reason} • Live status: <strong className="capitalize">{lv.availability_status === "available" ? "Present" : lv.availability_status?.replace(/_/g, " ")}</strong>
                    </div>
                  </div>
                  <div className="flex items-center gap-2">
                    <span className={`rounded-full px-2.5 py-0.5 text-[11px] font-bold capitalize ${lv.status === "approved" ? "bg-[#E4F1E5] text-[#166534]" : lv.status === "rejected" ? "bg-[#F8E5EF] text-[#9D174D]" : "bg-[#FFF2CC] text-[#92400E]"}`}>
                      {lv.status === "approved" ? `${lv.days_count}d Leave Approved` : lv.status}
                    </span>
                    {lv.status === "pending" && (
                      <>
                        <button type="button" onClick={() => decideLeave(lv.id, "approved")} className="rounded-xl bg-[#E4F1E5] px-2.5 py-1 font-bold text-[#182B55]">
                          Approve Leave
                        </button>
                        <button type="button" onClick={() => decideLeave(lv.id, "rejected")} className="rounded-xl bg-[#F8E5EF] px-2.5 py-1 font-bold text-[#9D174D]">
                          Reject
                        </button>
                      </>
                    )}
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>

        {/* Members Table */}
        <div className="pastel-card p-6 space-y-4 overflow-x-auto">
          <h2 className="font-bold text-lg text-[#182B55] flex items-center gap-2">
            <UserCheck className="h-5 w-5" /> Students, Faculty, Doctors, Counselors & Approvals
          </h2>
          <table className="w-full text-left text-xs sm:text-sm">
            <thead>
              <tr className="border-b border-[#E7E9EF] text-[#454B59]">
                <th className="py-2 pr-3">Name</th>
                <th className="py-2 pr-3">Email</th>
                <th className="py-2 pr-3">Role / Class</th>
                <th className="py-2 pr-3">Status</th>
                <th className="py-2 pr-3">Actions</th>
              </tr>
            </thead>
            <tbody>
              {members.map((m) => (
                <tr key={m.membership_id} className="border-b border-[#E7E9EF]/60">
                  <td className="py-3 pr-3 font-semibold text-[#182B55]">{m.full_name}</td>
                  <td className="py-3 pr-3 text-[#454B59]">{m.email}</td>
                  <td className="py-3 pr-3 capitalize">
                    {m.role_in_org.replace(/_/g, " ")}
                    {m.mentoring_class ? ` (${m.mentoring_class})` : ""}
                    {m.org_subrole ? ` • ${m.org_subrole}` : ""}
                  </td>
                  <td className="py-3 pr-3">
                    <span className={`rounded-full px-2.5 py-0.5 text-xs font-semibold ${m.status === "approved" ? "bg-[#E4F1E5]" : m.status === "pending" ? "bg-[#FFF2CC]" : "bg-[#F8E5EF]"}`}>
                      {m.status}
                    </span>
                  </td>
                  <td className="py-3 pr-3 flex flex-wrap gap-1.5">
                    {m.role_in_org !== "org_admin" && (
                      <>
                        {m.status !== "approved" && (
                          <button type="button" onClick={() => updateStatus(m.membership_id, "approved")} className="rounded-xl bg-[#E4F1E5] px-2.5 py-1 text-xs font-semibold">Approve</button>
                        )}
                        {m.status !== "suspended" && (
                          <button type="button" onClick={() => updateStatus(m.membership_id, "suspended")} className="rounded-xl bg-[#F8E5EF] px-2.5 py-1 text-xs font-semibold">Suspend</button>
                        )}
                        <select
                          value={m.role_in_org}
                          onChange={(e) => updateStatus(m.membership_id, m.status, e.target.value)}
                          className="rounded-xl bg-[#E5EFFB] px-2 py-1 text-xs font-semibold"
                        >
                          <option value="student">Student</option>
                          <option value="professor">Professor</option>
                          <option value="mentor">Mentor</option>
                          <option value="counselor">Counselor</option>
                          <option value="doctor">Doctor</option>
                          <option value="hod">HOD</option>
                          <option value="principal">Principal</option>
                        </select>
                        <button
                          type="button"
                          onClick={() => removeMember(m.membership_id, m.full_name)}
                          className="rounded-xl bg-[#9D174D] text-white px-2.5 py-1 text-xs font-semibold"
                        >
                          Remove
                        </button>
                      </>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>

        <div className="pastel-card p-6 space-y-2">
          <h3 className="font-bold text-base text-[#182B55]">Recent Invitations ({invites.length})</h3>
          {invites.map((i) => (
            <div key={i.id} className="flex justify-between text-xs border-b border-[#E7E9EF]/60 py-2">
              <span>{i.email} ({i.intended_role})</span>
              <span className="font-semibold capitalize">{i.status}</span>
            </div>
          ))}
        </div>
      </div>
    </AppShell>
  );
}

export function OrgAnalyticsReportsPage() {
  const [range, setRange] = useState<string>("2w");
  const [viewMode, setViewMode] = useState<string>("academic_year_wise");
  const [academicYear, setAcademicYear] = useState<string>("2025-2026");
  const [studyYear, setStudyYear] = useState<string>("all");
  const [data, setData] = useState<any>(null);

  useEffect(() => {
    const q = `range=${range}&view_mode=${viewMode}&academic_year=${encodeURIComponent(academicYear)}&study_year=${studyYear}`;
    apiRequest(`/analytics/organization?${q}`).then(setData).catch(() => {});
  }, [range, viewMode, academicYear, studyYear]);

  return (
    <AppShell title="Institutional Analytics & Anonymized Reports">
      <div className="space-y-6">
        <div className="pastel-card p-5 bg-[#E4F1E5]/60 flex items-start gap-3">
          <ShieldCheck className="h-5 w-5 text-[#182B55] shrink-0 mt-0.5" />
          <div>
            <h2 className="text-lg font-bold text-[#182B55]">Anonymized Campus Wellbeing Report</h2>
            <p className="text-xs text-[#454B59] mt-0.5">
              {data?.privacy_guarantee ||
                "All institutional metrics are strictly anonymized and aggregated (minimum group size k=5). Individual student answers, PHQ/GAD-informed responses, and CALMI transcripts are never accessible here."}
            </p>
          </div>
        </div>

        {!data ? (
          <div className="pastel-card p-8 text-center text-sm text-[#454B59]">Loading dynamic campus analytics...</div>
        ) : (
          <ComprehensiveAnalyticsSuite
            mode="authority"
            showAuthoritySuggestions
            data={data}
            range={range}
            onRangeChange={setRange}
            viewMode={viewMode}
            onViewModeChange={setViewMode}
            academicYear={academicYear}
            onAcademicYearChange={setAcademicYear}
            studyYear={studyYear}
            onStudyYearChange={setStudyYear}
            title="Anonymized Campus Wellbeing Report (9 Views)"
          />
        )}
      </div>
    </AppShell>
  );
}

export function OrgSettingsPage() {
  const [org, setOrg] = useState<any>(null);
  const [logs, setLogs] = useState<any[]>([]);
  const [senderEmail, setSenderEmail] = useState("");
  const [autoApprove, setAutoApprove] = useState(false);
  const [website, setWebsite] = useState("");
  const [copied, setCopied] = useState(false);
  const [savedMsg, setSavedMsg] = useState<string | null>(null);

  useEffect(() => {
    apiRequest<any>("/organizations/my")
      .then((res) => {
        setOrg(res);
        setSenderEmail(res.sender_email || "");
        setAutoApprove(Boolean(res.auto_approve_domain));
        setWebsite(res.website || "");
      })
      .catch(() => {});
    apiRequest<any[]>("/organizations/audit-logs").then(setLogs).catch(() => {});
  }, []);

  const save = async (e: React.FormEvent) => {
    e.preventDefault();
    await apiRequest("/organizations/settings", {
      method: "PATCH",
      body: JSON.stringify({
        sender_email: senderEmail || null,
        auto_approve_domain: autoApprove,
        website: website || null,
      }),
    });
    setSavedMsg("Organization settings updated.");
  };

  const copyCode = () => {
    if (!org?.organization_code) return;
    navigator.clipboard.writeText(org.organization_code);
    setCopied(true);
    setTimeout(() => setCopied(false), 2000);
  };

  return (
    <AppShell title="Organization Settings">
      <div className="space-y-6 max-w-4xl">
        {org && (
          <div className="pastel-card p-6 bg-[#E5EFFB]/60 flex flex-wrap items-center justify-between gap-4">
            <div className="flex items-center gap-3">
              {org.logo_url ? (
                <img src={org.logo_url} alt={org.name} className="h-12 w-12 rounded-2xl object-cover border border-[#E7E9EF] bg-white" />
              ) : (
                <Building2 className="h-7 w-7 text-[#182B55]" />
              )}
              <div>
                <div className="font-bold text-lg text-[#182B55]">{org.name}</div>
                <div className="text-xs text-[#454B59]">{org.org_type} • {org.city}, {org.country}</div>
              </div>
            </div>
            <div className="flex items-center gap-2 bg-white rounded-2xl px-4 py-2 border border-[#E7E9EF]">
              <span className="text-xs text-[#454B59]">Campus Code:</span>
              <span className="font-mono font-bold text-[#182B55]">{org.organization_code}</span>
              <button type="button" onClick={copyCode} className="p-1 text-[#182B55]">
                {copied ? <Check className="h-4 w-4" /> : <Copy className="h-4 w-4" />}
              </button>
            </div>
          </div>
        )}

        <form onSubmit={save} className="pastel-card p-6 space-y-4">
          <h2 className="font-bold text-lg text-[#182B55]">Email Sender & Verification Settings</h2>
          {savedMsg && <div className="rounded-2xl bg-[#E4F1E5] p-3 text-xs text-[#182B55]">{savedMsg}</div>}
          <div>
            <label className="block text-xs font-semibold mb-1">Organization Outgoing Sender Email (for invites & confirmations)</label>
            <input type="email" value={senderEmail} onChange={(e) => setSenderEmail(e.target.value)} className="w-full rounded-2xl border border-[#E7E9EF] px-4 py-2.5 text-sm" />
          </div>
          <div>
            <label className="block text-xs font-semibold mb-1">Institution Website</label>
            <input value={website} onChange={(e) => setWebsite(e.target.value)} className="w-full rounded-2xl border border-[#E7E9EF] px-4 py-2.5 text-sm" />
          </div>
          <label className="flex items-center gap-2 text-xs text-[#454B59]">
            <input type="checkbox" checked={autoApprove} onChange={(e) => setAutoApprove(e.target.checked)} />
            Auto-approve student/professor accounts whose email matches the institution domain
          </label>
          <button type="submit" className="btn-primary text-xs">Save Settings</button>
        </form>

        <div className="pastel-card p-6 space-y-3">
          <h3 className="font-bold text-base text-[#182B55]">Security Audit Trail (Recent Actions)</h3>
          {logs.slice(0, 10).map((l) => (
            <div key={l.id} className="flex justify-between text-xs border-b border-[#E7E9EF]/60 py-2">
              <span className="font-semibold text-[#182B55]">{l.action} ({l.resource_type})</span>
              <span className="text-[#454B59]">{new Date(l.created_at).toLocaleString()}</span>
            </div>
          ))}
        </div>
      </div>
    </AppShell>
  );
}
