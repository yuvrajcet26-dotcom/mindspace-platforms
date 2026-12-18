import React, { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import {
  Activity,
  ArrowUpRight,
  Building2,
  CheckCircle2,
  ClipboardList,
  MessageCircle,
  Send,
  ShieldCheck,
  Users,
  XCircle,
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
import { useAuth } from "../../context/AuthContext";
import { AvailabilityBar } from "../individual/MemberDashboards";

const PIE_COLORS = ["#182B55", "#B8A4D9", "#5E8C61", "#F4D37B", "#E89EC2"];
const TIMEFRAMES = ANALYTICS_TIMEFRAMES;

function StatusBadge({ status }: { status: string }) {
  const map: Record<string, string> = {
    available: "bg-[#E4F1E5] text-[#166534]",
    lunch_break: "bg-[#FFF2CC] text-[#92400E]",
    tea_break: "bg-[#E5EFFB] text-[#182B55]",
    on_leave: "bg-[#F8E5EF] text-[#9D174D]",
    not_available: "bg-[#E7E9EF] text-[#454B59]",
    approved: "bg-[#E4F1E5] text-[#166534]",
    rejected: "bg-[#F8E5EF] text-[#9D174D]",
    submitted: "bg-[#FFF2CC] text-[#92400E]",
    pending: "bg-[#FFF2CC] text-[#92400E]",
    escalated_to_principal: "bg-[#E8E0F5] text-[#182B55]",
    forwarded_to_admin: "bg-[#E5EFFB] text-[#182B55]",
  };
  return (
    <span className={`rounded-full px-2.5 py-0.5 text-[11px] font-bold capitalize ${map[status] || "bg-[#E7E9EF] text-[#182B55]"}`}>
      {status.replace(/_/g, " ")}
    </span>
  );
}

export function HodDashboard() {
  const { user, refreshUser } = useAuth();
  const [range, setRange] = useState<string>("2w");
  const [viewMode, setViewMode] = useState<string>("academic_year_wise");
  const [academicYear, setAcademicYear] = useState<string>("2025-2026");
  const [studyYear, setStudyYear] = useState<string>("all");
  const [sup, setSup] = useState<any>(null);
  const [orgData, setOrgData] = useState<any>(null);
  const [reports, setReports] = useState<any[]>([]);
  const [availability, setAvailability] = useState(user?.availability_status || "available");
  const [principalForm, setPrincipalForm] = useState({
    report_type: "department_analytics" as "department_analytics" | "resource_request",
    title: "",
    summary_text: "",
  });
  const [notice, setNotice] = useState<string | null>(null);

  const load = (r = range, v = viewMode, ay = academicYear, sy = studyYear) => {
    const q = `range=${r}&view_mode=${v}&academic_year=${encodeURIComponent(ay)}&study_year=${sy}`;
    apiRequest(`/institutional/supervision?${q}`).then(setSup).catch(() => {});
    apiRequest(`/analytics/organization?${q}`).then(setOrgData).catch(() => {});
    apiRequest<any[]>("/institutional/hierarchy/reports").then(setReports).catch(() => {});
  };

  useEffect(() => {
    load(range, viewMode, academicYear, studyYear);
  }, [range, viewMode, academicYear, studyYear]);

  const decideReport = async (reportId: string, action: "approve" | "reject" | "escalate_to_principal") => {
    await apiRequest(`/institutional/hierarchy/reports/${reportId}/decide`, {
      method: "PATCH",
      body: JSON.stringify({ action }),
    });
    setNotice(
      action === "escalate_to_principal"
        ? "Report & permission request escalated to the Principal."
        : `Department report marked ${action}d.`
    );
    load(range);
  };

  const sendToPrincipal = async (e: React.FormEvent) => {
    e.preventDefault();
    const stats = sup?.supervision_stats || {};
    await apiRequest("/institutional/hierarchy/reports", {
      method: "POST",
      body: JSON.stringify({
        target_tier: "principal",
        report_type: principalForm.report_type,
        title: principalForm.title,
        summary_text: principalForm.summary_text,
        department: sup?.department,
        metrics_json: {
          department: sup?.department || "Department",
          total_students: stats.total_department_students ?? 0,
          overall_wellbeing_pct: stats.overall_wellbeing_pct ?? 0,
          thriving_pct: stats.thriving_pct ?? 0,
          needs_attention_pct: stats.needs_attention_pct ?? 0,
          staff_count: (sup?.department_staff || []).length,
        },
      }),
    });
    setNotice("Department analytics & request sent to the Principal.");
    setPrincipalForm({ report_type: "department_analytics", title: "", summary_text: "" });
    load(range);
  };

  const stats = sup?.supervision_stats || {};
  const charts = sup?.visual_charts || {};
  const staff = sup?.department_staff || [];
  const resEng = orgData?.resource_engagement || [];
  const trends = orgData?.semester_trends || [];

  return (
    <AppShell title={`Head of Department (HOD) — ${sup?.department || "Department Supervision"}`}>
      <div className="space-y-6">
        <AvailabilityBar
          current={availability}
          onUpdated={(s) => {
            setAvailability(s);
            refreshUser();
          }}
        />

        {notice && <div className="rounded-2xl bg-[#E4F1E5] p-3.5 text-xs font-semibold text-[#182B55]">{notice}</div>}

        <HierarchyMemberCreator
          allowedRoles={[
            { value: "professor", label: "Faculty / Professor" },
            { value: "doctor", label: "Organization Doctor" },
            { value: "counselor", label: "Campus Counselor" },
            { value: "mentor", label: "Department Mentor" },
          ]}
          defaultRole="professor"
          title="Create Department Faculty, Professors & Organization Doctors"
          subtitle="HODs can create Professors, Faculties, Doctors, and Counselors within their department (credentials emailed automatically)."
          onCreated={() => load(range)}
        />

        {/* KPI Cards */}
        <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
          <div className="pastel-card p-5 bg-[#E5EFFB]/60">
            <div className="text-xs text-[#454B59]">Department Students</div>
            <div className="text-2xl font-extrabold text-[#182B55] mt-1">{stats.total_department_students ?? 0}</div>
            <div className="text-[11px] text-[#454B59] mt-0.5">Divided across {staff.length} mentors/specialists</div>
          </div>
          <div className="pastel-card p-5 bg-[#E4F1E5]/60">
            <div className="text-xs text-[#454B59]">Dept Overall Wellbeing</div>
            <div className="text-2xl font-extrabold text-[#182B55] mt-1">{stats.overall_wellbeing_pct ?? 0}%</div>
            <div className="text-[11px] text-[#454B59] mt-0.5">{stats.thriving_pct ?? 0}% Thriving</div>
          </div>
          <div className="pastel-card p-5 bg-[#F8E5EF]/60">
            <div className="text-xs text-[#454B59]">Students Needing Support</div>
            <div className="text-2xl font-extrabold text-[#182B55] mt-1">
              {stats.needs_attention_count ?? 0} ({stats.needs_attention_pct ?? 0}%)
            </div>
            <div className="text-[11px] text-[#454B59] mt-0.5">Routed via Professors & Counselors</div>
          </div>
          <div className="pastel-card p-5 bg-[#FFF2CC]/60">
            <div className="text-xs text-[#454B59]">Incoming Staff Reports</div>
            <div className="text-2xl font-extrabold text-[#182B55] mt-1">
              {reports.filter((r) => r.status === "submitted").length}
            </div>
            <div className="text-[11px] text-[#454B59] mt-0.5">Awaiting HOD review</div>
          </div>
        </div>

        {/* Timeframe Switcher */}
        <div className="flex flex-wrap justify-between items-center gap-3">
          <h2 className="font-bold text-lg text-[#182B55]">Department Wellbeing Visual Analytics (6 Views)</h2>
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

        {/* 6 Visual Analytics Plots */}
        <div className="grid md:grid-cols-2 lg:grid-cols-3 gap-6">
          <div className="pastel-card p-5 space-y-2">
            <h3 className="font-bold text-sm text-[#182B55]">1. Cohort Wellbeing Distribution %</h3>
            <div className="h-52">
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
            <h3 className="font-bold text-sm text-[#182B55]">2. Domain Balance Averages (%)</h3>
            <div className="h-52">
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
            <h3 className="font-bold text-sm text-[#182B55]">3. 1W / 2W / Year / All-Time Curve</h3>
            <div className="h-52">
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
            <h3 className="font-bold text-sm text-[#182B55]">4. Staff Supervision Share (%)</h3>
            <div className="h-52">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={staff}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#E7E9EF" />
                  <XAxis dataKey="full_name" tick={{ fontSize: 9 }} />
                  <YAxis domain={[0, 100]} />
                  <Tooltip />
                  <Bar dataKey="student_share_pct" name="Cohort Share %" fill="#5E8C61" radius={[6, 6, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          </div>

          <div className="pastel-card p-5 space-y-2">
            <h3 className="font-bold text-sm text-[#182B55]">5. Semester Phase Comparison</h3>
            <div className="h-52">
              <ResponsiveContainer width="100%" height="100%">
                <AreaChart data={trends}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#E7E9EF" />
                  <XAxis dataKey="period_label" tick={{ fontSize: 10 }} />
                  <YAxis />
                  <Tooltip />
                  <Area type="monotone" dataKey="mild_pct" name="Steady %" stroke="#5E8C61" fill="#E4F1E5" />
                  <Area type="monotone" dataKey="elevated_pct" name="Elevated %" stroke="#D9779B" fill="#F8E5EF" />
                </AreaChart>
              </ResponsiveContainer>
            </div>
          </div>

          <div className="pastel-card p-5 space-y-2">
            <h3 className="font-bold text-sm text-[#182B55]">6. Remedy & Resource Engagement</h3>
            <div className="h-52">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={resEng}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#E7E9EF" />
                  <XAxis dataKey="category" tick={{ fontSize: 9 }} />
                  <YAxis />
                  <Tooltip />
                  <Bar dataKey="interactions" name="Sessions" fill="#F4D37B" radius={[6, 6, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          </div>
        </div>

        {/* Full 9-Chart Dynamic Multi-Dimension Analytics Suite + Authority Actions + 7-Format Export */}
        <ComprehensiveAnalyticsSuite
          mode="authority"
          showAuthoritySuggestions
          data={orgData}
          range={range}
          onRangeChange={setRange}
          viewMode={viewMode}
          onViewModeChange={setViewMode}
          academicYear={academicYear}
          onAcademicYearChange={setAcademicYear}
          studyYear={studyYear}
          onStudyYearChange={setStudyYear}
          title={`HOD Department Wellbeing Report (${sup?.department || "Department"})`}
        />

        {/* Supervised Staff Roster */}
        <div className="pastel-card p-6 space-y-4">
          <div className="flex items-center justify-between flex-wrap gap-2">
            <h3 className="font-bold text-lg text-[#182B55] flex items-center gap-2">
              <Users className="h-5 w-5" /> Department Faculty, Counselors & Doctors Supervised
            </h3>
            <Link to="/community" className="btn-secondary text-xs py-1.5 px-3">
              <MessageCircle className="h-3.5 w-3.5" /> Department & 1-on-1 Chat
            </Link>
          </div>
          <div className="grid md:grid-cols-3 gap-4">
            {staff.map((st: any) => (
              <div key={st.user_id} className="rounded-2xl border border-[#E7E9EF] bg-[#FFFDF9] p-4 flex gap-3 items-start">
                <img
                  src={st.photo_url || "/assets/team/mentor_desk.png"}
                  alt={st.full_name}
                  className="h-12 w-12 rounded-xl object-cover border border-[#E7E9EF] shrink-0"
                />
                <div className="min-w-0 flex-1 space-y-1">
                  <div className="font-bold text-sm text-[#182B55] truncate">{st.full_name}</div>
                  <div className="text-[11px] text-[#454B59] capitalize">
                    {st.role} • {st.org_subrole || st.mentoring_class || st.department}
                  </div>
                  <div className="flex flex-wrap items-center gap-2 pt-1">
                    <StatusBadge status={st.availability_status || "available"} />
                    <span className="text-[11px] font-bold text-[#182B55]">
                      {st.assigned_students_count} students ({st.student_share_pct}%)
                    </span>
                  </div>
                </div>
              </div>
            ))}
          </div>
        </div>

        {/* Reports from Professors/Counselors/Doctors + Escalate to Principal + Send Overall Dept Analytics */}
        <div className="grid lg:grid-cols-12 gap-6">
          <div className="lg:col-span-7 pastel-card p-6 space-y-4">
            <h3 className="font-bold text-lg text-[#182B55]">
              Incoming Professor / Counselor / Doctor Reports & Meet Requests ({reports.length})
            </h3>
            {reports.length === 0 ? (
              <p className="text-xs text-[#454B59]">No department reports submitted yet.</p>
            ) : (
              <div className="space-y-3 max-h-96 overflow-y-auto pr-1">
                {reports.map((r) => (
                  <div key={r.id} className="rounded-2xl border border-[#E7E9EF] p-4 bg-[#FFFDF9] space-y-2">
                    <div className="flex flex-wrap justify-between items-start gap-2">
                      <div>
                        <div className="font-bold text-sm text-[#182B55]">{r.title}</div>
                        <div className="text-[11px] text-[#454B59] capitalize">
                          From {r.sender_name} ({r.sender_role}) • {r.report_type.replace(/_/g, " ")}
                        </div>
                      </div>
                      <StatusBadge status={r.status} />
                    </div>
                    <p className="text-xs text-[#454B59]">{r.summary_text}</p>
                    <div className="flex flex-wrap gap-2 pt-1">
                      <button
                        type="button"
                        onClick={() => decideReport(r.id, "approve")}
                        className="rounded-xl bg-[#E4F1E5] px-3 py-1.5 text-xs font-bold text-[#182B55] inline-flex items-center gap-1"
                      >
                        <CheckCircle2 className="h-3.5 w-3.5" /> Approve
                      </button>
                      <button
                        type="button"
                        onClick={() => decideReport(r.id, "escalate_to_principal")}
                        className="rounded-xl bg-[#E8E0F5] px-3 py-1.5 text-xs font-bold text-[#182B55] inline-flex items-center gap-1"
                      >
                        <ArrowUpRight className="h-3.5 w-3.5" /> Request Principal Permission
                      </button>
                      <button
                        type="button"
                        onClick={() => decideReport(r.id, "reject")}
                        className="rounded-xl bg-[#F8E5EF] px-3 py-1.5 text-xs font-bold text-[#9D174D] inline-flex items-center gap-1"
                      >
                        <XCircle className="h-3.5 w-3.5" /> Decline
                      </button>
                    </div>
                  </div>
                ))}
              </div>
            )}
          </div>

          <form onSubmit={sendToPrincipal} className="lg:col-span-5 pastel-card p-6 space-y-3 bg-[#E5EFFB]/45 h-fit">
            <h3 className="font-bold text-lg text-[#182B55] flex items-center gap-2">
              <Send className="h-5 w-5" /> Report Department Analytics to Principal
            </h3>
            <p className="text-xs text-[#454B59]">
              Send overall department cohort wellbeing analytics or request Principal permission for workshops & meets.
            </p>
            <select
              value={principalForm.report_type}
              onChange={(e) => setPrincipalForm({ ...principalForm, report_type: e.target.value as any })}
              className="w-full rounded-2xl border border-[#E7E9EF] bg-white px-3 py-2 text-sm"
            >
              <option value="department_analytics">Department Overall Wellbeing Analytics</option>
              <option value="resource_request">Principal Permission / Department Support Request</option>
            </select>
            <input
              required
              placeholder="Subject / Report Title..."
              value={principalForm.title}
              onChange={(e) => setPrincipalForm({ ...principalForm, title: e.target.value })}
              className="w-full rounded-2xl border border-[#E7E9EF] bg-white px-3 py-2.5 text-sm"
            />
            <textarea
              required
              rows={4}
              placeholder="Summary of healthy vs elevated student trends, resolved counselor cases, or requested approvals..."
              value={principalForm.summary_text}
              onChange={(e) => setPrincipalForm({ ...principalForm, summary_text: e.target.value })}
              className="w-full rounded-2xl border border-[#E7E9EF] bg-white px-3 py-2.5 text-sm"
            />
            <button type="submit" className="btn-primary text-xs w-full justify-center">
              <ArrowUpRight className="h-4 w-4" /> Submit to Principal
            </button>
          </form>
        </div>

        {/* Centralized Org Admin Leave Routing Notice */}
        <div className="pastel-card p-5 bg-[#E8E0F5]/40 text-xs text-[#182B55]">
          <strong>Leave Application Governance:</strong> All campus leave requests (HOD, Principal, Professor, Doctor, Counselor, and Mentor) are routed directly to your <strong>Organization Administrator</strong> for review. Use <strong>Apply for Leave</strong> at the top of this page to submit yours.
        </div>
      </div>
    </AppShell>
  );
}

export function PrincipalDashboard() {
  const { user, refreshUser } = useAuth();
  const [range, setRange] = useState<string>("2w");
  const [viewMode, setViewMode] = useState<string>("academic_year_wise");
  const [academicYear, setAcademicYear] = useState<string>("2025-2026");
  const [studyYear, setStudyYear] = useState<string>("all");
  const [orgData, setOrgData] = useState<any>(null);
  const [sup, setSup] = useState<any>(null);
  const [reports, setReports] = useState<any[]>([]);
  const [surveys, setSurveys] = useState<any[]>([]);
  const [availability, setAvailability] = useState(user?.availability_status || "available");
  const [adminReport, setAdminReport] = useState({ title: "", summary_text: "" });
  const [surveyForm, setSurveyForm] = useState({ title: "", description: "", q1: "", q2: "" });
  const [notice, setNotice] = useState<string | null>(null);

  const load = (r = range, v = viewMode, ay = academicYear, sy = studyYear) => {
    const q = `range=${r}&view_mode=${v}&academic_year=${encodeURIComponent(ay)}&study_year=${sy}`;
    apiRequest(`/analytics/organization?${q}`).then(setOrgData).catch(() => {});
    apiRequest(`/institutional/supervision?${q}`).then(setSup).catch(() => {});
    apiRequest<any[]>("/institutional/hierarchy/reports").then(setReports).catch(() => {});
    apiRequest<any[]>("/institutional/surveys").then(setSurveys).catch(() => {});
  };

  useEffect(() => {
    load(range, viewMode, academicYear, studyYear);
  }, [range, viewMode, academicYear, studyYear]);

  const decideReport = async (reportId: string, action: "approve" | "reject" | "forward_to_admin") => {
    await apiRequest(`/institutional/hierarchy/reports/${reportId}/decide`, {
      method: "PATCH",
      body: JSON.stringify({ action }),
    });
    setNotice(
      action === "forward_to_admin"
        ? "Department analytics forwarded to the College Administrator."
        : `HOD report ${action}d by Principal.`
    );
    load(range);
  };

  const forwardInstitutionalSummary = async (e: React.FormEvent) => {
    e.preventDefault();
    const counts = orgData?.counts || {};
    await apiRequest("/institutional/hierarchy/reports", {
      method: "POST",
      body: JSON.stringify({
        target_tier: "org_admin",
        report_type: "department_analytics",
        title: adminReport.title,
        summary_text: adminReport.summary_text,
        department: "All Departments",
        metrics_json: {
          total_students: counts.total_students ?? 0,
          total_professors: counts.total_professors ?? 0,
          overall_wellbeing_pct: counts.overall_wellbeing_pct ?? 74.5,
          appointments_total: counts.appointments_total ?? 0,
        },
      }),
    });
    setNotice("Institutional cross-department summary forwarded to Organization Admin.");
    setAdminReport({ title: "", summary_text: "" });
    load(range);
  };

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
    setNotice("Campus-wide student survey published!");
    setSurveyForm({ title: "", description: "", q1: "", q2: "" });
    load(range);
  };

  const counts = orgData?.counts || {};
  const charts = sup?.visual_charts || {};

  return (
    <AppShell title="Principal Institutional Wellbeing Governance">
      <div className="space-y-6">
        <AvailabilityBar
          current={availability}
          onUpdated={(s) => {
            setAvailability(s);
            refreshUser();
          }}
        />

        {notice && <div className="rounded-2xl bg-[#E4F1E5] p-3.5 text-xs font-semibold text-[#182B55]">{notice}</div>}

        <HierarchyMemberCreator
          allowedRoles={[
            { value: "hod", label: "Head of Department (HOD)" },
            { value: "professor", label: "Professor / Faculty" },
            { value: "doctor", label: "Organization Doctor" },
            { value: "counselor", label: "Campus Counselor" },
            { value: "mentor", label: "Mentor" },
          ]}
          defaultRole="hod"
          title="Create Organization HODs (Across Departments)"
          subtitle="Principals can create Department HODs and institutional leadership accounts across departments."
          onCreated={() => load(range)}
        />

        <div className="pastel-card p-4 bg-[#E4F1E5]/70 flex items-center gap-3 text-xs text-[#182B55]">
          <ShieldCheck className="h-5 w-5 shrink-0" />
          <span>
            {orgData?.privacy_guarantee || "All Principal analytics use aggregated department figures with strict student privacy."}
          </span>
        </div>

        {/* Executive KPI Cards */}
        <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
          <div className="pastel-card p-5 bg-[#E5EFFB]/60">
            <div className="text-xs text-[#454B59]">Campus Students</div>
            <div className="text-2xl font-extrabold text-[#182B55] mt-1">{counts.total_students ?? 0}</div>
          </div>
          <div className="pastel-card p-5 bg-[#E8E0F5]/60">
            <div className="text-xs text-[#454B59]">Professors & Faculty</div>
            <div className="text-2xl font-extrabold text-[#182B55] mt-1">{counts.total_professors ?? 0}</div>
          </div>
          <div className="pastel-card p-5 bg-[#E4F1E5]/60">
            <div className="text-xs text-[#454B59]">Institutional Wellbeing</div>
            <div className="text-2xl font-extrabold text-[#182B55] mt-1">{counts.overall_wellbeing_pct ?? 74.5}%</div>
          </div>
          <div className="pastel-card p-5 bg-[#FFF2CC]/60">
            <div className="text-xs text-[#454B59]">HOD Escalations</div>
            <div className="text-2xl font-extrabold text-[#182B55] mt-1">{reports.length}</div>
          </div>
        </div>

        {/* Timeframe Controls */}
        <div className="flex flex-wrap justify-between items-center gap-3">
          <h2 className="font-bold text-lg text-[#182B55] flex items-center gap-2">
            <Activity className="h-5 w-5" /> Campus-Wide Multi-Timeframe Analytics (6 Charts)
          </h2>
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

        {/* 6 Visual Plots */}
        <div className="grid md:grid-cols-2 lg:grid-cols-3 gap-6">
          <div className="pastel-card p-5 space-y-2">
            <h3 className="font-bold text-sm text-[#182B55]">1. Campus Cohort Balance</h3>
            <div className="h-52">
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
            <h3 className="font-bold text-sm text-[#182B55]">2. Start → Mid → Current Trajectory</h3>
            <div className="h-52">
              <ResponsiveContainer width="100%" height="100%">
                <AreaChart data={orgData?.timeframe_trend || []}>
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
            <h3 className="font-bold text-sm text-[#182B55]">3. 1W / 2W / Year / All-Time %</h3>
            <div className="h-52">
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
            <h3 className="font-bold text-sm text-[#182B55]">4. Domain Averages Across Campus</h3>
            <div className="h-52">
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
            <h3 className="font-bold text-sm text-[#182B55]">5. Semester Participation vs Stress</h3>
            <div className="h-52">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={orgData?.semester_trends || []}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#E7E9EF" />
                  <XAxis dataKey="period_label" tick={{ fontSize: 10 }} />
                  <YAxis />
                  <Tooltip />
                  <Bar dataKey="mild_pct" name="Steady %" fill="#9ED5A2" />
                  <Bar dataKey="elevated_pct" name="Elevated %" fill="#E89EC2" />
                </BarChart>
              </ResponsiveContainer>
            </div>
          </div>

          <div className="pastel-card p-5 space-y-2">
            <h3 className="font-bold text-sm text-[#182B55]">6. Resource Hub Categories</h3>
            <div className="h-52">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={orgData?.resource_engagement || []}>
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
          data={orgData}
          range={range}
          onRangeChange={setRange}
          viewMode={viewMode}
          onViewModeChange={setViewMode}
          academicYear={academicYear}
          onAcademicYearChange={setAcademicYear}
          studyYear={studyYear}
          onStudyYearChange={setStudyYear}
          title="Principal Campus-Wide Wellbeing & Academic-Year Analytics"
        />

        {/* HOD Reports + Forward to Org Admin */}
        <div className="grid lg:grid-cols-12 gap-6">
          <div className="lg:col-span-7 pastel-card p-6 space-y-4">
            <h3 className="font-bold text-lg text-[#182B55] flex items-center gap-2">
              <Building2 className="h-5 w-5" /> HOD Department Reports & Permission Requests ({reports.length})
            </h3>
            {reports.length === 0 ? (
              <p className="text-xs text-[#454B59]">No HOD submissions awaiting Principal review.</p>
            ) : (
              <div className="space-y-3 max-h-96 overflow-y-auto pr-1">
                {reports.map((r) => (
                  <div key={r.id} className="rounded-2xl border border-[#E7E9EF] bg-[#FFFDF9] p-4 space-y-2">
                    <div className="flex flex-wrap justify-between items-start gap-2">
                      <div>
                        <div className="font-bold text-sm text-[#182B55]">{r.title}</div>
                        <div className="text-[11px] text-[#454B59]">
                          Department: <strong>{r.department}</strong> • By {r.sender_name} ({r.sender_role})
                        </div>
                      </div>
                      <StatusBadge status={r.status} />
                    </div>
                    <p className="text-xs text-[#454B59]">{r.summary_text}</p>
                    <div className="flex flex-wrap gap-2 pt-1">
                      <button
                        type="button"
                        onClick={() => decideReport(r.id, "approve")}
                        className="rounded-xl bg-[#E4F1E5] px-3 py-1.5 text-xs font-bold text-[#182B55]"
                      >
                        Grant Permission / Approve
                      </button>
                      <button
                        type="button"
                        onClick={() => decideReport(r.id, "forward_to_admin")}
                        className="rounded-xl bg-[#E5EFFB] px-3 py-1.5 text-xs font-bold text-[#182B55]"
                      >
                        Forward to College Admin
                      </button>
                      <button
                        type="button"
                        onClick={() => decideReport(r.id, "reject")}
                        className="rounded-xl bg-[#F8E5EF] px-3 py-1.5 text-xs font-bold text-[#9D174D]"
                      >
                        Decline
                      </button>
                    </div>
                  </div>
                ))}
              </div>
            )}
          </div>

          <form onSubmit={forwardInstitutionalSummary} className="lg:col-span-5 pastel-card p-6 space-y-3 bg-[#E8E0F5]/45 h-fit">
            <h3 className="font-bold text-lg text-[#182B55]">Send Overall Analytics to College Admin</h3>
            <p className="text-xs text-[#454B59]">
              Aggregate every department's wellbeing & counseling metrics for the Organization Admin dashboard.
            </p>
            <input
              required
              placeholder="Institutional Summary Title"
              value={adminReport.title}
              onChange={(e) => setAdminReport({ ...adminReport, title: e.target.value })}
              className="w-full rounded-2xl border border-[#E7E9EF] bg-white px-3 py-2.5 text-sm"
            />
            <textarea
              required
              rows={4}
              placeholder="Cross-department highlights, approved counselor meets, and resource allocation..."
              value={adminReport.summary_text}
              onChange={(e) => setAdminReport({ ...adminReport, summary_text: e.target.value })}
              className="w-full rounded-2xl border border-[#E7E9EF] bg-white px-3 py-2.5 text-sm"
            />
            <button type="submit" className="btn-primary text-xs w-full justify-center">
              <Send className="h-4 w-4" /> Forward to College Admin
            </button>
          </form>
        </div>

        {/* Surveys + Leaves */}
        <div className="grid lg:grid-cols-2 gap-6">
          <form onSubmit={createSurvey} className="pastel-card p-6 space-y-3">
            <h3 className="font-bold text-lg text-[#182B55] flex items-center gap-2">
              <ClipboardList className="h-5 w-5" /> Conduct Campus-Wide Wellbeing Survey
            </h3>
            <input required placeholder="Survey Title" value={surveyForm.title} onChange={(e) => setSurveyForm({ ...surveyForm, title: e.target.value })} className="w-full rounded-2xl border border-[#E7E9EF] px-3 py-2 text-sm" />
            <input placeholder="Description" value={surveyForm.description} onChange={(e) => setSurveyForm({ ...surveyForm, description: e.target.value })} className="w-full rounded-2xl border border-[#E7E9EF] px-3 py-2 text-sm" />
            <input required placeholder="Question 1" value={surveyForm.q1} onChange={(e) => setSurveyForm({ ...surveyForm, q1: e.target.value })} className="w-full rounded-2xl border border-[#E7E9EF] px-3 py-2 text-sm" />
            <input placeholder="Question 2 (optional)" value={surveyForm.q2} onChange={(e) => setSurveyForm({ ...surveyForm, q2: e.target.value })} className="w-full rounded-2xl border border-[#E7E9EF] px-3 py-2 text-sm" />
            <button type="submit" className="btn-secondary text-xs">Publish Campus Survey</button>
            {surveys.length > 0 && (
              <div className="pt-2 space-y-1 text-xs text-[#454B59]">
                <strong>Active Surveys:</strong>{" "}
                {surveys.map((s) => `${s.title} (${s.response_count} responses)`).join(" • ")}
              </div>
            )}
          </form>

          <div className="pastel-card p-6 bg-[#E5EFFB]/45 space-y-2 text-xs text-[#182B55] h-fit">
            <h3 className="font-bold text-base">Leave Applications & Status</h3>
            <p className="text-[#454B59]">
              All campus leave requests (including Principal, HOD, Professor, Doctor, and Counselor) are submitted directly to the Organization Administrator.
            </p>
            <p className="text-[#454B59]">
              Use <strong>Apply for Leave</strong> at the top bar to submit your leave and toggle between <strong>On Leave</strong> (before logout) and <strong>Present (Available)</strong> when resuming.
            </p>
          </div>
        </div>
      </div>
    </AppShell>
  );
}
