import React, { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import {
  Activity,
  AlertTriangle,
  CheckCircle2,
  ClipboardCheck,
  Megaphone,
  MessageCircle,
  MessageCircleHeart,
  PhoneCall,
  Send,
  Sparkles,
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
import { useLanguage } from "../../context/LanguageContext";

const PIE_COLORS = ["#182B55", "#B8A4D9", "#5E8C61", "#F4D37B", "#E89EC2"];
const TIMEFRAMES = ANALYTICS_TIMEFRAMES;

const MENTAL_FITNESS_EMOJIS = [
  { emoji: "😄", label: "Mentally Fit", mood: 5, energy: 5, bg: "bg-[#E4F1E5]" },
  { emoji: "🙂", label: "Calm & Steady", mood: 4, energy: 4, bg: "bg-[#E5EFFB]" },
  { emoji: "😐", label: "A Bit Tired", mood: 3, energy: 3, bg: "bg-[#FFF2CC]" },
  { emoji: "😔", label: "Low / Stressed", mood: 2, energy: 2, bg: "bg-[#E8E0F5]" },
  { emoji: "🆘", label: "Need Help Now", mood: 1, energy: 1, bg: "bg-[#F8E5EF]" },
] as const;

export function AvailabilityBar({ current, onUpdated }: { current: string; onUpdated: (s: string) => void }) {
  const { user } = useAuth();
  const [myLeaves, setMyLeaves] = useState<any[]>([]);
  const [showLeaveForm, setShowLeaveForm] = useState(false);
  const [leaveForm, setLeaveForm] = useState({ leave_type: "Casual Leave", start_date: "", end_date: "", reason: "", is_emergency: false });
  const [leaveMsg, setLeaveMsg] = useState<string | null>(null);
  const [leaveErr, setLeaveErr] = useState<string | null>(null);

  const loadLeaves = () => {
    apiRequest<any[]>("/organizations/leaves/my").then(setMyLeaves).catch(() => {});
  };

  useEffect(() => {
    loadLeaves();
  }, []);

  const options = [
    { id: "available", label: "Present (Available)", cls: "bg-[#E4F1E5] text-[#166534]" },
    { id: "lunch_break", label: "On Lunch Break", cls: "bg-[#FFF2CC] text-[#92400E]" },
    { id: "tea_break", label: "On Tea Break", cls: "bg-[#E5EFFB] text-[#182B55]" },
    { id: "on_leave", label: "On Leave", cls: "bg-[#F8E5EF] text-[#9D174D]" },
    { id: "not_available", label: "Not Available", cls: "bg-[#E7E9EF] text-[#454B59]" },
  ];

  const setStatus = async (status: string) => {
    await apiRequest("/organizations/availability", {
      method: "PATCH",
      body: JSON.stringify({ availability_status: status }),
    });
    onUpdated(status);
  };

  const applyLeave = async (e: React.FormEvent) => {
    e.preventDefault();
    setLeaveErr(null);
    setLeaveMsg(null);
    try {
      const res = await apiRequest<any>("/organizations/leaves", {
        method: "POST",
        body: JSON.stringify(leaveForm),
      });
      const transferNote = res.reassigned_to_name
        ? ` Active duties (${res.reassigned_duties_count || 1}) auto-transferred to ${res.reassigned_to_name}.`
        : "";
      setLeaveMsg(
        `${res.is_emergency ? "Emergency leave activated and status set to On Leave." : "Leave application"} Sent to ${res.reported_to}.${transferNote}`
      );
      if (res.is_emergency) {
        onUpdated("on_leave");
      }
      setLeaveForm({ leave_type: "Casual Leave", start_date: "", end_date: "", reason: "", is_emergency: false });
      loadLeaves();
    } catch (err: any) {
      setLeaveErr(err.message || "Could not submit leave application.");
    }
  };

  const approvedCount = myLeaves.filter((l) => l.status === "approved").length;
  const approvedDays = myLeaves.filter((l) => l.status === "approved").reduce((acc, l) => acc + (l.days_count || 1), 0);
  const authorityLabel = user?.is_app_team || user?.role === "app_admin" ? "Yuvraj Patil (Application Admin)" : "Organization Admin";

  return (
    <div className="pastel-card p-4 bg-white space-y-3">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="space-y-0.5">
          <div className="text-xs font-bold text-[#182B55]">
            Live Profile Status (Switch between Present, Break, or On Leave before Logout / upon Resuming):
          </div>
          {approvedCount > 0 && (
            <div className="text-[11px] font-semibold text-[#166534]">
              ✓ {approvedCount} Leave Application Approved ({approvedDays} day(s)) — Remember to set status to "On Leave" before logout, and change back to "Present (Available)" when you return.
            </div>
          )}
        </div>
        <div className="flex flex-wrap items-center gap-1.5">
          {options.map((opt) => (
            <button
              key={opt.id}
              type="button"
              onClick={() => setStatus(opt.id)}
              className={`rounded-xl px-3 py-1.5 text-xs font-bold border transition ${
                current === opt.id ? `${opt.cls} border-[#182B55] ring-1 ring-[#182B55]` : "bg-white border-[#E7E9EF] text-[#454B59]"
              }`}
            >
              {opt.label}
            </button>
          ))}
          <button
            type="button"
            onClick={() => setShowLeaveForm(!showLeaveForm)}
            className="rounded-xl border border-[#B8A4D9] bg-[#E8E0F5]/65 px-3 py-1.5 text-xs font-bold text-[#182B55]"
          >
            {showLeaveForm ? "Hide Leave Form" : "Apply for Leave"}
          </button>
        </div>
      </div>

      {showLeaveForm && (
        <form onSubmit={applyLeave} className="rounded-2xl bg-[#FAFBFD] border border-[#E7E9EF] p-3.5 space-y-2.5 text-xs">
          <div className="font-bold text-[#182B55]">Submit Leave Application (Reports to {authorityLabel})</div>
          {leaveMsg && <div className="rounded-xl bg-[#E4F1E5] p-2 text-[#166534] font-semibold">{leaveMsg}</div>}
          {leaveErr && <div className="rounded-xl bg-[#F8E5EF] p-2 text-[#9D174D] font-semibold">{leaveErr}</div>}
          <div className="grid sm:grid-cols-4 gap-2">
            <select value={leaveForm.leave_type} onChange={(e) => setLeaveForm({ ...leaveForm, leave_type: e.target.value })} className="rounded-xl border border-[#E7E9EF] bg-white px-2.5 py-2">
              <option>Casual Leave</option>
              <option>Medical Leave</option>
              <option>Personal Leave</option>
              <option>Academic Conference</option>
            </select>
            <input required type="date" value={leaveForm.start_date} onChange={(e) => setLeaveForm({ ...leaveForm, start_date: e.target.value })} className="rounded-xl border border-[#E7E9EF] bg-white px-2.5 py-2" />
            <input required type="date" value={leaveForm.end_date} onChange={(e) => setLeaveForm({ ...leaveForm, end_date: e.target.value })} className="rounded-xl border border-[#E7E9EF] bg-white px-2.5 py-2" />
            <button type="submit" className="btn-primary text-xs justify-center py-2">Send Leave Request</button>
          </div>
          <label className="flex items-center gap-2 text-xs text-[#182B55] bg-[#FFF2CC]/70 border border-[#E7E9EF] rounded-xl px-3 py-2 cursor-pointer">
            <input
              type="checkbox"
              checked={leaveForm.is_emergency}
              onChange={(e) => setLeaveForm({ ...leaveForm, is_emergency: e.target.checked })}
              className="rounded border-[#B8A4D9]"
            />
            <span>
              <strong>Emergency Leave</strong> — Immediately set status to On Leave &amp; auto-adjust active duties to another Present counselor/doctor
            </span>
          </label>
          <input required minLength={5} placeholder="Reason for leave..." value={leaveForm.reason} onChange={(e) => setLeaveForm({ ...leaveForm, reason: e.target.value })} className="w-full rounded-xl border border-[#E7E9EF] bg-white px-3 py-2" />
          {myLeaves.length > 0 && (
            <div className="pt-1 space-y-1 border-t border-[#E7E9EF]">
              <div className="font-bold text-[#182B55]">Your Leave Status:</div>
              {myLeaves.slice(0, 4).map((l) => (
                <div key={l.id} className="flex flex-wrap justify-between gap-2 text-[11px]">
                  <span>
                    {l.is_emergency && <span className="mr-1 rounded-full bg-[#F8E5EF] px-1.5 py-0.5 font-bold text-[#9D174D]">EMERGENCY</span>}
                    {l.leave_type} ({l.start_date} → {l.end_date}, {l.days_count}d)
                    {l.reassigned_to_name && <span className="ml-1 text-[#182B55] font-semibold">• Duty reassigned → {l.reassigned_to_name}</span>}
                  </span>
                  <span className={`font-bold capitalize ${l.status === "approved" ? "text-[#166534]" : l.status === "rejected" ? "text-[#9D174D]" : "text-[#92400E]"}`}>
                    {l.status === "approved" ? `Approved (${l.days_count}d)${l.reviewer_name ? ` by ${l.reviewer_name}` : ""}` : l.status}
                  </span>
                </div>
              ))}
            </div>
          )}
        </form>
      )}
    </div>
  );
}

function WellbeingGauge({ pct }: { pct: number }) {
  const clamped = Math.max(0, Math.min(100, pct));
  const r = 46;
  const circ = 2 * Math.PI * r;
  const dash = (clamped / 100) * circ;
  return (
    <div className="flex items-center gap-4">
      <svg width="116" height="116" className="shrink-0">
        <circle cx="58" cy="58" r={r} fill="none" stroke="#E7E9EF" strokeWidth="11" />
        <circle
          cx="58"
          cy="58"
          r={r}
          fill="none"
          stroke={clamped >= 70 ? "#5E8C61" : clamped >= 50 ? "#182B55" : "#D9779B"}
          strokeWidth="11"
          strokeLinecap="round"
          strokeDasharray={`${dash} ${circ}`}
          transform="rotate(-90 58 58)"
        />
        <text x="58" y="55" textAnchor="middle" className="fill-[#182B55] text-xl font-extrabold">
          {Math.round(clamped)}%
        </text>
        <text x="58" y="72" textAnchor="middle" className="fill-[#454B59] text-[10px] font-semibold">
          of 100%
        </text>
      </svg>
      <div>
        <div className="text-sm font-extrabold text-[#182B55]">Overall Wellbeing Index</div>
        <div className="text-xs text-[#454B59] mt-0.5">
          {clamped >= 75 ? "Healthy & balanced rhythm" : clamped >= 55 ? "Moderate load — keep taking small resets" : "Elevated strain — try a remedy or talk with a counselor"}
        </div>
      </div>
    </div>
  );
}

export function MemberDashboard({ variant }: { variant: "individual" | "student" }) {
  const { user } = useAuth();
  const { t } = useLanguage();
  const [range, setRange] = useState<string>("2w");
  const [analytics, setAnalytics] = useState<any>(null);
  const [announcements, setAnnouncements] = useState<any[]>([]);
  const [surveys, setSurveys] = useState<any[]>([]);
  const [surveyAnswers, setSurveyAnswers] = useState<Record<string, Record<string, string>>>({});
  const [urgentResult, setUrgentResult] = useState<any>(null);
  const [checkin, setCheckin] = useState({
    mood_score: 4,
    energy_score: 4,
    sleep_hours: 7,
    study_balance_score: 4,
    reflection_note: "",
  });
  const [savedNotice, setSavedNotice] = useState<string | null>(null);

  const loadData = (r = range) => {
    apiRequest(`/analytics/personal?range=${r}`).then(setAnalytics).catch(() => {});
    apiRequest<any[]>("/analytics/announcements").then(setAnnouncements).catch(() => {});
    apiRequest<any[]>("/institutional/surveys").then(setSurveys).catch(() => {});
  };

  useEffect(() => {
    loadData(range);
  }, [range]);

  const submitCheckin = async (e: React.FormEvent) => {
    e.preventDefault();
    setSavedNotice(null);
    await apiRequest("/analytics/checkins", {
      method: "POST",
      body: JSON.stringify(checkin),
    });
    setSavedNotice("Daily check-in updated! Your 100% wellbeing visuals refreshed.");
    setCheckin((prev) => ({ ...prev, reflection_note: "" }));
    loadData(range);
  };

  const triggerUrgent = async (role: "doctor" | "counselor" | "desk_mentor") => {
    const res = await apiRequest<any>("/counseling/urgent-request", {
      method: "POST",
      body: JSON.stringify({ requested_role: role, note: "Urgent 5-minute assistance requested from dashboard" }),
    });
    setUrgentResult(res);
  };

  const submitCampusSurvey = async (surveyId: string) => {
    const answers = surveyAnswers[surveyId] || {};
    await apiRequest(`/institutional/surveys/${surveyId}/submit`, {
      method: "POST",
      body: JSON.stringify({ answers }),
    });
    loadData(range);
  };

  const summary = analytics?.summary || {};
  const fitnessBadge = analytics?.mental_fitness_badge;
  const trends = analytics?.weekly_trends || [];
  const pieData = analytics?.wellbeing_pie_breakdown || [];
  const improveBars = analytics?.improvement_areas || [];
  const remedyChart = analytics?.remedy_progress_chart || [];

  const logEmojiMood = async (opt: (typeof MENTAL_FITNESS_EMOJIS)[number]) => {
    if (opt.emoji === "🆘") {
      await triggerUrgent("counselor");
      return;
    }
    await apiRequest("/analytics/checkins", {
      method: "POST",
      body: JSON.stringify({
        mood_score: opt.mood,
        energy_score: opt.energy,
        sleep_hours: checkin.sleep_hours || 7,
        study_balance_score: opt.mood,
        reflection_note: `Mental fitness emoji check-in: ${opt.emoji} (${opt.label})`,
      }),
    });
    setSavedNotice(`Logged ${opt.emoji} ${opt.label}! Your mental fitness charts & progress score updated.`);
    loadData(range);
  };

  return (
    <AppShell title={variant === "student" ? `${t("yourWellbeing")} — Student Space` : `${t("yourWellbeing")} — Personal Space`}>
      <div className="space-y-6">
        {/* Welcome Banner + 100% Wellbeing Gauge */}
        <div className="pastel-card p-6 sm:p-8 bg-gradient-to-r from-[#E8E0F5]/65 via-[#E5EFFB]/65 to-[#E4F1E5]/60 grid lg:grid-cols-12 gap-6 items-center">
          <div className="lg:col-span-7 flex items-center gap-4">
            <div className="hidden sm:block h-20 w-20 rounded-3xl p-1 border border-white bg-gradient-to-br from-[#E8E0F5] via-[#F8E5EF] to-[#E5EFFB] shadow-sm shrink-0 ms-robot-float">
              <img src="/assets/robots/calmi-landing.png" alt="CALMI Mascot" className="h-full w-full rounded-2xl object-cover bg-white" />
            </div>
            <div className="space-y-2">
              <div className="flex flex-wrap items-center gap-2">
                <h2 className="text-2xl sm:text-3xl font-extrabold text-[#182B55]">
                  Welcome, {user?.full_name?.split(" ")[0]}
                </h2>
                {fitnessBadge && (
                  <span className="inline-flex items-center gap-1.5 rounded-full bg-white/95 border border-[#E7E9EF] px-3 py-1 text-xs font-extrabold text-[#182B55] shadow-sm">
                    <span className="text-base">{fitnessBadge.emoji}</span>
                    <span>{fitnessBadge.level}</span>
                  </span>
                )}
              </div>
              <p className="text-xs sm:text-sm text-[#454B59]">
                {fitnessBadge?.plain_summary ||
                  "Track your 100% wellbeing health visually, listen to nature sound remedies, or reach our care team in under 5 minutes."}
              </p>
              <div className="flex flex-wrap gap-2 pt-1">
                <Link to="/resources" className="btn-primary py-2 px-4 text-xs">
                  <Sparkles className="h-3.5 w-3.5" /> Sound & Visual Remedies
                </Link>
                <Link to="/assessments" className="btn-secondary py-2 px-4 text-xs">
                  <ClipboardCheck className="h-3.5 w-3.5" /> 3-Session Check-in
                </Link>
                <Link to="/calmi" className="btn-secondary py-2 px-4 text-xs">
                  <MessageCircleHeart className="h-3.5 w-3.5" /> Ask CALMI
                </Link>
              </div>
            </div>
          </div>

          <div className="lg:col-span-5 rounded-3xl bg-white/90 border border-[#E7E9EF] p-4">
            <WellbeingGauge pct={summary.wellbeing_percentage ?? 75} />
          </div>
        </div>

        {/* Urgent 5-Minute Care Action Strip */}
        <div className="pastel-card p-5 bg-[#F8E5EF]/50 flex flex-wrap items-center justify-between gap-4">
          <div className="flex items-center gap-2.5 text-xs sm:text-sm text-[#182B55]">
            <AlertTriangle className="h-5 w-5 text-[#9D174D] shrink-0" />
            <div>
              <strong>Need Urgent Support (Attended within 5 minutes)?</strong>
              <span className="block text-xs text-[#454B59]">
                Auto-routes to an available campus specialist—or escalates instantly to the MindSpace Platform Team if away.
              </span>
            </div>
          </div>
          <div className="flex flex-wrap gap-2">
            <button type="button" onClick={() => triggerUrgent("doctor")} className="rounded-xl bg-[#182B55] text-white px-3.5 py-2 text-xs font-bold">
              Urgent Doctor
            </button>
            <button type="button" onClick={() => triggerUrgent("counselor")} className="rounded-xl bg-[#6D569C] text-white px-3.5 py-2 text-xs font-bold">
              Urgent Counselor
            </button>
            <button type="button" onClick={() => triggerUrgent("desk_mentor")} className="rounded-xl bg-white border border-[#E7E9EF] text-[#182B55] px-3.5 py-2 text-xs font-bold">
              Urgent Mentor
            </button>
          </div>
        </div>

        {urgentResult && (
          <div className="pastel-card p-5 bg-[#E4F1E5]/75 space-y-2 text-xs sm:text-sm text-[#182B55]">
            <div className="font-bold flex items-center gap-2">
              <CheckCircle2 className="h-5 w-5 text-[#166534]" />
              Urgent Request Dispatched — 5-Minute Response SLA Active
            </div>
            <div>{urgentResult.escalation_note}</div>
            {urgentResult.assigned_specialist && (
              <div className="flex flex-wrap items-center justify-between gap-3 rounded-2xl bg-white p-3 border border-[#E7E9EF]">
                <div className="flex items-center gap-2.5">
                  <img src={urgentResult.assigned_specialist.photo_url} alt="" className="h-10 w-10 rounded-xl object-cover" />
                  <div>
                    <div className="font-bold">{urgentResult.assigned_specialist.full_name}</div>
                    <div className="text-xs text-[#454B59]">{urgentResult.assigned_specialist.phone_number}</div>
                  </div>
                </div>
                <a href={`tel:${urgentResult.assigned_specialist.phone_number.replace(/\s+/g, "")}`} className="btn-primary py-2 px-4 text-xs">
                  <PhoneCall className="h-3.5 w-3.5" /> Call Immediately
                </a>
              </div>
            )}
          </div>
        )}

        {/* Timeframe Selector */}
        <div className="flex flex-wrap items-center justify-between gap-3">
          <h3 className="font-bold text-lg text-[#182B55]">Visual Wellbeing Analytics (5+ Reports)</h3>
          <div className="flex flex-wrap gap-1.5 bg-white p-1 rounded-2xl border border-[#E7E9EF]">
            {TIMEFRAMES.map((tf) => (
              <button
                key={tf.id}
                type="button"
                onClick={() => setRange(tf.id)}
                className={`px-3 py-1.5 rounded-xl text-xs font-bold transition ${
                  range === tf.id ? "bg-[#182B55] text-white" : "text-[#454B59] hover:bg-[#E8E0F5]/50"
                }`}
              >
                {tf.label}
              </button>
            ))}
          </div>
        </div>

        {/* 6 Visual Analytics Grid: Pie Chart, Line Graph, Visual Improvement Meters, Sleep Area, Remedy Calmness Bar, Daily Pulse */}
        <div className="grid lg:grid-cols-12 gap-6">
          {/* 1. Pie / Donut Report */}
          <div className="lg:col-span-5 pastel-card p-6 space-y-3">
            <h4 className="font-bold text-base text-[#182B55]">Wellbeing Balance Pie Report</h4>
            <div className="h-60">
              <ResponsiveContainer width="100%" height="100%">
                <PieChart>
                  <Pie data={pieData} dataKey="value" nameKey="name" innerRadius={45} outerRadius={80} label>
                    {pieData.map((_: any, i: number) => (
                      <Cell key={i} fill={PIE_COLORS[i % PIE_COLORS.length]} />
                    ))}
                  </Pie>
                  <Tooltip />
                  <Legend />
                </PieChart>
              </ResponsiveContainer>
            </div>
          </div>

          {/* 2. Mood, Energy & Balance Line Graph */}
          <div className="lg:col-span-7 pastel-card p-6 space-y-3">
            <h4 className="font-bold text-base text-[#182B55]">Mood, Energy & Study Balance Graph ({range.toUpperCase()})</h4>
            <div className="h-60">
              <ResponsiveContainer width="100%" height="100%">
                <LineChart data={trends}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#E7E9EF" />
                  <XAxis dataKey="date" tick={{ fontSize: 10 }} />
                  <YAxis domain={[0, 6]} tick={{ fontSize: 11 }} />
                  <Tooltip />
                  <Legend />
                  <Line type="monotone" dataKey="mood" name="Mood" stroke="#182B55" strokeWidth={2.5} />
                  <Line type="monotone" dataKey="energy" name="Energy" stroke="#B8A4D9" strokeWidth={2.5} />
                  <Line type="monotone" dataKey="study_balance" name="Study Balance" stroke="#5E8C61" strokeWidth={2} />
                </LineChart>
              </ResponsiveContainer>
            </div>
          </div>

          {/* 3. Visual What to Improve Bars (Zero Wall of Text) */}
          <div className="lg:col-span-6 pastel-card p-6 space-y-4">
            <h4 className="font-bold text-base text-[#182B55]">What to Improve — Visual Progress Bars</h4>
            <div className="space-y-3.5">
              {improveBars.map((bar: any) => (
                <div key={bar.domain} className="space-y-1">
                  <div className="flex justify-between items-center text-xs font-bold text-[#182B55]">
                    <span>{bar.domain}</span>
                    <div className="flex items-center gap-2">
                      <span>{bar.current_pct}% / {bar.target_pct}%</span>
                      <Link to={bar.action_url} className="rounded-lg bg-[#E5EFFB] px-2 py-0.5 text-[10px] hover:bg-[#E8E0F5]">
                        {bar.action_label} →
                      </Link>
                    </div>
                  </div>
                  <div className="w-full h-3 rounded-full bg-[#E7E9EF] overflow-hidden">
                    <div className="h-full rounded-full transition-all" style={{ width: `${bar.current_pct}%`, backgroundColor: bar.color }} />
                  </div>
                </div>
              ))}
            </div>
          </div>

          {/* 4. Sleep Hours Area Chart */}
          <div className="lg:col-span-6 pastel-card p-6 space-y-3">
            <h4 className="font-bold text-base text-[#182B55]">Sleep Routine Trend (Hours)</h4>
            <div className="h-52">
              <ResponsiveContainer width="100%" height="100%">
                <AreaChart data={trends}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#E7E9EF" />
                  <XAxis dataKey="date" tick={{ fontSize: 10 }} />
                  <YAxis domain={[0, 12]} tick={{ fontSize: 11 }} />
                  <Tooltip />
                  <Area type="monotone" dataKey="sleep_hours" name="Sleep hrs" stroke="#182B55" fill="#E5EFFB" />
                </AreaChart>
              </ResponsiveContainer>
            </div>
          </div>

          {/* 5. Overall Wellbeing % Trend Bar + Remedy Calmness */}
          <div className="lg:col-span-7 pastel-card p-6 space-y-3">
            <h4 className="font-bold text-base text-[#182B55]">Daily Wellbeing % & Remedy Calmness Ratings</h4>
            <div className="h-52">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={remedyChart.length > 0 ? remedyChart : trends}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#E7E9EF" />
                  <XAxis dataKey={remedyChart.length > 0 ? "title" : "date"} tick={{ fontSize: 10 }} />
                  <YAxis domain={[0, 100]} tick={{ fontSize: 11 }} />
                  <Tooltip />
                  <Bar
                    dataKey={remedyChart.length > 0 ? "calmness_pct" : "wellbeing_pct"}
                    name={remedyChart.length > 0 ? "Remedy Calmness %" : "Wellbeing %"}
                    fill="#B8A4D9"
                    radius={[6, 6, 0, 0]}
                  />
                </BarChart>
              </ResponsiveContainer>
            </div>
          </div>

          {/* 6. Daily Quick Check-in Form */}
          <form onSubmit={submitCheckin} className="lg:col-span-5 pastel-card p-6 space-y-3">
            <h4 className="font-bold text-base text-[#182B55]">{t("dailyCheckin")}</h4>
            {savedNotice && <div className="rounded-xl bg-[#E4F1E5] p-2.5 text-xs text-[#182B55]">{savedNotice}</div>}
            <div className="space-y-2 text-xs">
              <div>
                <div className="flex justify-between font-semibold"><span>Mood</span><span>{checkin.mood_score}/5</span></div>
                <input type="range" min={1} max={5} value={checkin.mood_score} onChange={(e) => setCheckin({ ...checkin, mood_score: Number(e.target.value) })} className="w-full accent-[#182B55]" />
              </div>
              <div>
                <div className="flex justify-between font-semibold"><span>Energy</span><span>{checkin.energy_score}/5</span></div>
                <input type="range" min={1} max={5} value={checkin.energy_score} onChange={(e) => setCheckin({ ...checkin, energy_score: Number(e.target.value) })} className="w-full accent-[#182B55]" />
              </div>
              <div>
                <div className="flex justify-between font-semibold"><span>Study Balance</span><span>{checkin.study_balance_score}/5</span></div>
                <input type="range" min={1} max={5} value={checkin.study_balance_score} onChange={(e) => setCheckin({ ...checkin, study_balance_score: Number(e.target.value) })} className="w-full accent-[#182B55]" />
              </div>
              <input type="number" step="0.5" min={0} max={16} value={checkin.sleep_hours} onChange={(e) => setCheckin({ ...checkin, sleep_hours: Number(e.target.value) })} placeholder="Sleep hours" className="w-full rounded-xl border border-[#E7E9EF] px-3 py-2 text-sm" />
            </div>
            <button type="submit" className="w-full btn-primary py-2 text-xs">Update Visual Score</button>
          </form>
        </div>

        {/* Interactive Mental Health Emoji Fitness Detector */}
        <div className="pastel-card p-6 space-y-3 bg-gradient-to-r from-[#FFFDF9] to-[#E5EFFB]/45">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div>
              <h3 className="font-bold text-base text-[#182B55]">Mental Fitness Emoji Check — How is your mind right now?</h3>
              <p className="text-xs text-[#454B59]">
                Tap an emoji below to record your instant mental fitness level and update your personal progress tracker.
              </p>
            </div>
            {fitnessBadge && (
              <div className="rounded-2xl bg-white border border-[#E7E9EF] px-3.5 py-2 text-xs font-bold text-[#182B55]">
                Current Status: <span className="text-base mr-1">{fitnessBadge.emoji}</span> {fitnessBadge.level} ({fitnessBadge.score_pct}%)
              </div>
            )}
          </div>
          <div className="grid grid-cols-2 sm:grid-cols-5 gap-3">
            {MENTAL_FITNESS_EMOJIS.map((opt) => (
              <button
                key={opt.label}
                type="button"
                onClick={() => logEmojiMood(opt)}
                className={`${opt.bg} rounded-2xl border border-[#E7E9EF] p-3 text-center hover:scale-[1.02] transition-transform`}
              >
                <div className="text-2xl">{opt.emoji}</div>
                <div className="text-xs font-bold text-[#182B55] mt-1">{opt.label}</div>
              </button>
            ))}
          </div>
        </div>

        {/* Full 9-Chart Personal Wellbeing Suite + Progress Tracker + 7-Format Export */}
        <ComprehensiveAnalyticsSuite
          mode="personal"
          showAuthoritySuggestions={false}
          data={analytics}
          range={range}
          onRangeChange={setRange}
          title={`${variant === "student" ? "Student" : "Personal"} Wellbeing & Progress Report`}
        />

        {/* Campus Surveys & Announcements */}
        {(surveys.length > 0 || announcements.length > 0) && (
          <div className="grid lg:grid-cols-2 gap-6">
            {surveys.length > 0 && (
              <div className="pastel-card p-6 space-y-4">
                <h3 className="font-bold text-base text-[#182B55]">Active Campus Surveys</h3>
                {surveys.map((sv) => (
                  <div key={sv.id} className="rounded-2xl bg-[#FFF2CC]/45 p-4 space-y-3 text-xs">
                    <div className="font-bold text-sm text-[#182B55]">{sv.title}</div>
                    <p className="text-[#454B59]">{sv.description}</p>
                    {sv.submitted_by_me ? (
                      <div className="rounded-xl bg-[#E4F1E5] px-3 py-2 font-bold text-[#166534]">Submitted — Thank you!</div>
                    ) : (
                      <div className="space-y-2">
                        {sv.questions.map((q: any) => (
                          <div key={q.id}>
                            <label className="block font-semibold mb-1">{q.prompt}</label>
                            <input
                              value={surveyAnswers[sv.id]?.[q.id] || ""}
                              onChange={(e) =>
                                setSurveyAnswers((prev) => ({
                                  ...prev,
                                  [sv.id]: { ...(prev[sv.id] || {}), [q.id]: e.target.value },
                                }))
                              }
                              className="w-full rounded-xl border border-[#E7E9EF] bg-white px-3 py-1.5 text-xs"
                            />
                          </div>
                        ))}
                        <button type="button" onClick={() => submitCampusSurvey(sv.id)} className="btn-primary py-1.5 px-3 text-xs">
                          Submit Survey
                        </button>
                      </div>
                    )}
                  </div>
                ))}
              </div>
            )}

            <div className="pastel-card p-6 space-y-3 bg-[#E5EFFB]/35">
              <h3 className="font-bold text-base text-[#182B55] flex items-center gap-2">
                <Megaphone className="h-4 w-4" /> Campus Wellbeing Updates
              </h3>
              {announcements.map((ev) => (
                <div key={ev.id} className="rounded-2xl bg-white p-3.5 border border-[#E7E9EF] space-y-1 text-xs">
                  <div className="font-bold text-[#182B55]">{ev.title}</div>
                  <div className="text-[#454B59]">{ev.description}</div>
                </div>
              ))}
            </div>
          </div>
        )}
      </div>
    </AppShell>
  );
}

export function ProfessorDashboard() {
  const { user, refreshUser } = useAuth();
  const [range, setRange] = useState<string>("2w");
  const [viewMode, setViewMode] = useState<string>("academic_year_wise");
  const [academicYear, setAcademicYear] = useState<string>("2025-2026");
  const [studyYear, setStudyYear] = useState<string>("all");
  const [sup, setSup] = useState<any>(null);
  const [orgData, setOrgData] = useState<any>(null);
  const [availability, setAvailability] = useState(user?.availability_status || "available");
  const [escalateNote, setEscalateNote] = useState<Record<string, string>>({});
  const [hodReport, setHodReport] = useState({ title: "", summary_text: "", report_type: "wellbeing_summary" as const });
  const [surveyForm, setSurveyForm] = useState({ title: "", description: "", q1: "", q2: "" });
  const [notice, setNotice] = useState<string | null>(null);

  const load = (r = range, v = viewMode, ay = academicYear, sy = studyYear) => {
    const q = `range=${r}&view_mode=${v}&academic_year=${encodeURIComponent(ay)}&study_year=${sy}`;
    apiRequest(`/institutional/supervision?${q}`).then(setSup).catch(() => {});
    apiRequest(`/analytics/organization?${q}`).then(setOrgData).catch(() => {});
  };

  useEffect(() => {
    load(range, viewMode, academicYear, studyYear);
  }, [range, viewMode, academicYear, studyYear]);

  const escalate = async (studentUserId: string) => {
    const note = escalateNote[studentUserId] || "Requesting counselor follow-up and supportive check-in.";
    await apiRequest(`/institutional/supervision/${studentUserId}/escalate`, {
      method: "POST",
      body: JSON.stringify({ note }),
    });
    setNotice("Student escalated to assigned Counselor & Doctor for supportive follow-up.");
    load(range);
  };

  const sendToHod = async (e: React.FormEvent) => {
    e.preventDefault();
    const stats = sup?.supervision_stats || {};
    await apiRequest("/institutional/hierarchy/reports", {
      method: "POST",
      body: JSON.stringify({
        target_tier: "hod",
        report_type: hodReport.report_type,
        title: hodReport.title,
        summary_text: hodReport.summary_text,
        metrics_json: {
          thriving_count: stats.thriving_count || 0,
          needs_attention_count: stats.needs_attention_count || 0,
          overall_wellbeing_pct: stats.overall_wellbeing_pct || 0,
        },
      }),
    });
    setNotice("Report / department request submitted to your HOD.");
    setHodReport({ title: "", summary_text: "", report_type: "wellbeing_summary" });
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
    setNotice("Campus survey published for organization students.");
    setSurveyForm({ title: "", description: "", q1: "", q2: "" });
  };

  const stats = sup?.supervision_stats || {};
  const charts = sup?.visual_charts || {};

  return (
    <AppShell title="Professor Mentor Supervision & Wellbeing Overview">
      <div className="space-y-6">
        <AvailabilityBar
          current={availability}
          onUpdated={(s) => {
            setAvailability(s);
            refreshUser();
          }}
        />

        {notice && <div className="rounded-2xl bg-[#E4F1E5] p-3.5 text-xs text-[#182B55]">{notice}</div>}

        <HierarchyMemberCreator
          allowedRoles={[{ value: "student", label: "Student" }]}
          defaultRole="student"
          defaultClass={user?.mentoring_class || "SY-Comp-A"}
          title="Enroll / Create Student Account"
          subtitle="Professors can create Student accounts directly (auto-issuing Student Application ID & emailed password), or students can self-register using the Student College Code."
          onCreated={() => load(range)}
        />

        {/* Supervision Share KPIs */}
        <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
          <div className="pastel-card p-5 bg-[#E5EFFB]/60">
            <div className="text-xs text-[#454B59]">Assigned Cohort Share</div>
            <div className="text-2xl font-extrabold text-[#182B55] mt-1">
              {stats.my_supervised_students ?? 0} / {stats.total_department_students ?? 0} ({stats.supervision_share_pct ?? 100}%)
            </div>
            <div className="text-[11px] text-[#454B59] mt-0.5">{user?.mentoring_class || "Assigned Dept Batch"}</div>
          </div>
          <div className="pastel-card p-5 bg-[#E4F1E5]/60">
            <div className="text-xs text-[#454B59]">Cohort Overall Wellbeing</div>
            <div className="text-2xl font-extrabold text-[#182B55] mt-1">{stats.overall_wellbeing_pct ?? 75}%</div>
          </div>
          <div className="pastel-card p-5 bg-[#E8E0F5]/60">
            <div className="text-xs text-[#454B59]">Thriving Students</div>
            <div className="text-2xl font-extrabold text-[#182B55] mt-1">{stats.thriving_count ?? 0} ({stats.thriving_pct ?? 0}%)</div>
          </div>
          <div className="pastel-card p-5 bg-[#F8E5EF]/60">
            <div className="text-xs text-[#454B59]">Needs Attention</div>
            <div className="text-2xl font-extrabold text-[#182B55] mt-1">{stats.needs_attention_count ?? 0} ({stats.needs_attention_pct ?? 0}%)</div>
          </div>
        </div>

        {/* Timeframes & Cohort Visuals */}
        <div className="flex flex-wrap justify-between items-center gap-2">
          <h3 className="font-bold text-lg text-[#182B55]">Cohort Visual Analytics ({sup?.department})</h3>
          <div className="flex gap-1.5 bg-white p-1 rounded-2xl border border-[#E7E9EF]">
            {TIMEFRAMES.map((tf) => (
              <button key={tf.id} type="button" onClick={() => setRange(tf.id)} className={`px-3 py-1.5 rounded-xl text-xs font-bold ${range === tf.id ? "bg-[#182B55] text-white" : "text-[#454B59]"}`}>
                {tf.label}
              </button>
            ))}
          </div>
        </div>

        <div className="grid lg:grid-cols-12 gap-6">
          <div className="lg:col-span-4 pastel-card p-6 space-y-2">
            <h4 className="font-bold text-sm text-[#182B55]">Cohort Status Breakdown</h4>
            <div className="h-52">
              <ResponsiveContainer width="100%" height="100%">
                <PieChart>
                  <Pie data={charts.status_pie || []} dataKey="value" nameKey="name" outerRadius={70} label>
                    {(charts.status_pie || []).map((_: any, i: number) => (
                      <Cell key={i} fill={PIE_COLORS[i % PIE_COLORS.length]} />
                    ))}
                  </Pie>
                  <Tooltip />
                </PieChart>
              </ResponsiveContainer>
            </div>
          </div>
          <div className="lg:col-span-4 pastel-card p-6 space-y-2">
            <h4 className="font-bold text-sm text-[#182B55]">Domain Average %</h4>
            <div className="h-52">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={charts.domain_averages || []}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#E7E9EF" />
                  <XAxis dataKey="domain" tick={{ fontSize: 10 }} />
                  <YAxis domain={[0, 100]} />
                  <Tooltip />
                  <Bar dataKey="pct" fill="#182B55" radius={[6, 6, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          </div>
          <div className="lg:col-span-4 pastel-card p-6 space-y-2">
            <h4 className="font-bold text-sm text-[#182B55]">1W / 2W / Year / All-Time %</h4>
            <div className="h-52">
              <ResponsiveContainer width="100%" height="100%">
                <LineChart data={charts.timeframe_comparison || []}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#E7E9EF" />
                  <XAxis dataKey="period" tick={{ fontSize: 10 }} />
                  <YAxis domain={[0, 100]} />
                  <Tooltip />
                  <Line type="monotone" dataKey="wellbeing_pct" stroke="#B8A4D9" strokeWidth={2.5} />
                </LineChart>
              </ResponsiveContainer>
            </div>
          </div>
        </div>

        {/* Full 9-Chart Dynamic Analytics Suite + Academic-Year Filters + Authority Recommendations */}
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
          title={`Professor & Mentor Cohort Analytics (${sup?.department || "Department"})`}
        />

        {/* Assigned Students Cards with Visual Metrics, Next Step, Escalate & Chat */}
        <div className="pastel-card p-6 space-y-4">
          <h3 className="font-bold text-lg text-[#182B55]">Supervised Students — Detailed Visual Report & Next Steps</h3>
          <div className="grid md:grid-cols-2 gap-4">
            {(sup?.assigned_students || []).map((st: any) => (
              <div key={st.student_user_id} className="rounded-2xl border border-[#E7E9EF] p-5 space-y-3 bg-[#FFFDF9]">
                <div className="flex justify-between items-start">
                  <div>
                    <div className="font-bold text-base text-[#182B55]">{st.student_name}</div>
                    <div className="text-xs text-[#454B59]">
                      Counselor: {st.counselor_name} • Doctor: {st.doctor_name}
                    </div>
                  </div>
                  <span className={`rounded-full px-3 py-1 text-xs font-bold ${st.wellbeing_pct >= 72 ? "bg-[#E4F1E5]" : st.wellbeing_pct >= 55 ? "bg-[#FFF2CC]" : "bg-[#F8E5EF]"}`}>
                    {st.wellbeing_pct}% ({st.status_band})
                  </span>
                </div>

                {/* Mini visual metrics */}
                <div className="grid grid-cols-4 gap-2 text-center text-[11px]">
                  <div className="rounded-xl bg-[#E5EFFB]/70 p-2"><div className="font-bold">{st.mood_pct}%</div><div>Mood</div></div>
                  <div className="rounded-xl bg-[#E8E0F5]/70 p-2"><div className="font-bold">{st.energy_pct}%</div><div>Energy</div></div>
                  <div className="rounded-xl bg-[#E4F1E5]/70 p-2"><div className="font-bold">{st.sleep_hours}h</div><div>Sleep</div></div>
                  <div className="rounded-xl bg-[#FFF2CC]/70 p-2"><div className="font-bold">{st.calmness_pct}%</div><div>Calmness</div></div>
                </div>

                <div className="rounded-xl bg-white border border-[#E7E9EF] p-2.5 text-xs text-[#454B59]">
                  <strong>Next Step ({st.issue_status}):</strong> {st.next_step_note}
                </div>

                <div className="flex flex-wrap gap-2">
                  <input
                    placeholder="Add referral note for counselor/doctor..."
                    value={escalateNote[st.student_user_id] || ""}
                    onChange={(e) => setEscalateNote({ ...escalateNote, [st.student_user_id]: e.target.value })}
                    className="flex-1 rounded-xl border border-[#E7E9EF] px-3 py-1.5 text-xs"
                  />
                  <button type="button" onClick={() => escalate(st.student_user_id)} className="btn-primary py-1.5 px-3 text-xs">
                    Assign Counselor
                  </button>
                  <Link to="/community" className="btn-secondary py-1.5 px-3 text-xs">
                    <MessageCircle className="h-3.5 w-3.5" /> Chat
                  </Link>
                </div>
              </div>
            ))}
          </div>
        </div>

        {/* Send Summary / Meet Request to HOD + Campus Survey */}
        <div className="grid lg:grid-cols-2 gap-6">
          <form onSubmit={sendToHod} className="pastel-card p-6 space-y-3">
            <h3 className="font-bold text-lg text-[#182B55]">Report Student Summary or Meet Request to HOD</h3>
            <select value={hodReport.report_type} onChange={(e) => setHodReport({ ...hodReport, report_type: e.target.value as any })} className="w-full rounded-xl border border-[#E7E9EF] bg-white px-3 py-2 text-sm">
              <option value="wellbeing_summary">Healthy vs Needs-Attention Student Summary</option>
              <option value="resource_request">Department Requirement / Counseling Meet Request</option>
            </select>
            <input required placeholder="Report or request title..." value={hodReport.title} onChange={(e) => setHodReport({ ...hodReport, title: e.target.value })} className="w-full rounded-xl border border-[#E7E9EF] px-3 py-2 text-sm" />
            <textarea required rows={3} placeholder="Details for your HOD (e.g., arrange counseling meet or resource needed)..." value={hodReport.summary_text} onChange={(e) => setHodReport({ ...hodReport, summary_text: e.target.value })} className="w-full rounded-xl border border-[#E7E9EF] px-3 py-2 text-sm" />
            <button type="submit" className="btn-primary text-xs">
              <Send className="h-3.5 w-3.5" /> Send Report to HOD
            </button>
          </form>

          <form onSubmit={createSurvey} className="pastel-card p-6 space-y-3">
            <h3 className="font-bold text-lg text-[#182B55]">Conduct Student Wellbeing Survey</h3>
            <input required placeholder="Survey Title" value={surveyForm.title} onChange={(e) => setSurveyForm({ ...surveyForm, title: e.target.value })} className="w-full rounded-xl border border-[#E7E9EF] px-3 py-2 text-sm" />
            <input placeholder="Short description" value={surveyForm.description} onChange={(e) => setSurveyForm({ ...surveyForm, description: e.target.value })} className="w-full rounded-xl border border-[#E7E9EF] px-3 py-2 text-sm" />
            <input required placeholder="Question 1" value={surveyForm.q1} onChange={(e) => setSurveyForm({ ...surveyForm, q1: e.target.value })} className="w-full rounded-xl border border-[#E7E9EF] px-3 py-2 text-sm" />
            <input placeholder="Question 2 (optional)" value={surveyForm.q2} onChange={(e) => setSurveyForm({ ...surveyForm, q2: e.target.value })} className="w-full rounded-xl border border-[#E7E9EF] px-3 py-2 text-sm" />
            <button type="submit" className="btn-secondary text-xs">Publish Survey to Students</button>
          </form>
        </div>
      </div>
    </AppShell>
  );
}
