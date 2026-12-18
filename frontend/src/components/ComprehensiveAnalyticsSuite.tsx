import React from "react";
import { TrendingUp } from "lucide-react";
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
  PolarAngleAxis,
  PolarGrid,
  Radar,
  RadarChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { AnalyticsExportBar, AnalyticsExportPayload } from "./AnalyticsExportBar";

export const ANALYTICS_TIMEFRAMES = [
  { id: "live", label: "Live" },
  { id: "1w", label: "1 Week" },
  { id: "2w", label: "2 Weeks" },
  { id: "1m", label: "1 Month" },
  { id: "1y", label: "1 Year" },
  { id: "all_time", label: "All Time" },
] as const;

export const VIEW_MODES = [
  { id: "academic_year_wise", label: "Academic Year-Wise" },
  { id: "year_wise", label: "Year-Wise" },
  { id: "semester_wise", label: "Semester-Wise" },
  { id: "month_wise", label: "Month-Wise Progress" },
] as const;

export const ACADEMIC_YEARS = ["2025-2026", "2024-2025", "2023-2024"];

export const STUDY_YEARS = [
  { id: "all", label: "All Study Years" },
  { id: "FY", label: "First Year (FE)" },
  { id: "SY", label: "Second Year (SE)" },
  { id: "TY", label: "Third Year (TE)" },
  { id: "Final", label: "Last Year (Final)" },
];

const PIE_COLORS = ["#5E8C61", "#F4D37B", "#E89EC2", "#182B55", "#B8A4D9"];

export function ComprehensiveAnalyticsSuite({
  mode,
  data,
  range,
  onRangeChange,
  viewMode = "academic_year_wise",
  onViewModeChange,
  academicYear = "2025-2026",
  onAcademicYearChange,
  studyYear = "all",
  onStudyYearChange,
  showAuthoritySuggestions = false,
  title,
}: {
  mode: "authority" | "personal";
  data: any;
  range: string;
  onRangeChange: (r: string) => void;
  viewMode?: string;
  onViewModeChange?: (v: string) => void;
  academicYear?: string;
  onAcademicYearChange?: (y: string) => void;
  studyYear?: string;
  onStudyYearChange?: (y: string) => void;
  showAuthoritySuggestions?: boolean;
  title?: string;
}) {
  if (!data) return null;

  const charts = data.charts_9 || {};
  const counts = data.counts || data.summary || {};
  const badge = mode === "personal" ? data.mental_fitness_badge : data.plain_summary;

  const exportPayload: AnalyticsExportPayload =
    mode === "authority"
      ? {
          title: title || `MINDSPACE Campus Wellbeing Report (${academicYear})`,
          subtitle: `${data.organization?.name || "Organization"} • Window: ${range.toUpperCase()} • Grouping: ${viewMode.replace(/_/g, " ")} • Filter: ${studyYear}`,
          plainSummary: badge?.easy_read || "Aggregated and anonymized campus wellbeing insights.",
          kpis: [
            { label: "Overall Score", value: `${counts.overall_wellbeing_pct ?? 74}%` },
            { label: "Students Enrolled", value: counts.total_students ?? 0 },
            { label: "Stress Intensity", value: `${counts.stress_intensity_pct ?? 28}%` },
            { label: "Progress Change", value: `${(counts.progress_delta_pct ?? 0) >= 0 ? "+" : ""}${counts.progress_delta_pct ?? 0}%` },
          ],
          bars: (charts.study_year_comparison || []).map((y: any) => ({ label: y.year_label, value: y.wellbeing_pct })),
          suggestions: showAuthoritySuggestions ? data.authority_improvements || [] : undefined,
          rawJson: data,
        }
      : {
          title: title || "My Personal MINDSPACE Wellbeing Report",
          subtitle: `Window: ${range.toUpperCase()} • Non-Diagnostic Personal Reflection Summary`,
          plainSummary: badge?.plain_summary || "Your mood, sleep, energy, and stress balance summary.",
          kpis: [
            { label: "Wellbeing Score", value: `${counts.wellbeing_percentage ?? 72}%` },
            { label: "Daily Check-ins", value: counts.total_daily_checkins ?? 0 },
            { label: "Avg Sleep", value: `${counts.avg_sleep_hours ?? 7}h` },
            { label: "Calmness Rate", value: `${counts.avg_remedy_calmness ?? 72}%` },
          ],
          bars: (data.wellbeing_pie_breakdown || []).map((p: any) => ({ label: p.name, value: p.value })),
          rawJson: data,
        };

  return (
    <div className="space-y-6">
      {/* Dynamic Timeframe, Academic Year, Year-Wise & Multi-Format Export Controls */}
      <div className="pastel-card p-5 bg-white space-y-4">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <h2 className="font-bold text-lg text-[#182B55]">
              {title || (mode === "authority" ? "Dynamic 9-Graph Wellbeing & Progress Analytics" : "Your 9-View Personal Progress & Emotional Analytics")}
            </h2>
            <p className="text-xs text-[#454B59]">
              Every plot, curve intensity, student level, and improvement indicator updates live when you switch time ranges or academic cohorts.
            </p>
          </div>
          <AnalyticsExportBar payload={exportPayload} prefix={mode === "authority" ? "mindspace-campus-report" : "mindspace-my-wellbeing"} />
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <span className="text-[11px] font-bold text-[#454B59] mr-1">Time Window:</span>
          {ANALYTICS_TIMEFRAMES.map((tf) => (
            <button
              key={tf.id}
              type="button"
              onClick={() => onRangeChange(tf.id)}
              className={`px-3 py-1.5 rounded-xl text-xs font-bold border transition ${
                range === tf.id ? "bg-[#182B55] text-white border-[#182B55]" : "bg-[#FAFBFD] border-[#E7E9EF] text-[#454B59] hover:bg-[#E8E0F5]/40"
              }`}
            >
              {tf.label}
            </button>
          ))}
        </div>

        {mode === "authority" && onViewModeChange && (
          <div className="grid sm:grid-cols-3 gap-2.5 pt-2 border-t border-[#E7E9EF] text-xs">
            <div>
              <label className="block text-[10px] font-bold uppercase text-[#6D569C] mb-1">Grouping Mode</label>
              <select value={viewMode} onChange={(e) => onViewModeChange(e.target.value)} className="w-full rounded-xl border border-[#E7E9EF] bg-[#FAFBFD] px-3 py-2 font-semibold text-[#182B55]">
                {VIEW_MODES.map((m) => (
                  <option key={m.id} value={m.id}>{m.label}</option>
                ))}
              </select>
            </div>
            {onAcademicYearChange && (
              <div>
                <label className="block text-[10px] font-bold uppercase text-[#6D569C] mb-1">Academic Year</label>
                <select value={academicYear} onChange={(e) => onAcademicYearChange(e.target.value)} className="w-full rounded-xl border border-[#E7E9EF] bg-[#FAFBFD] px-3 py-2 font-semibold text-[#182B55]">
                  {ACADEMIC_YEARS.map((ay) => (
                    <option key={ay} value={ay}>Academic Year {ay}</option>
                  ))}
                </select>
              </div>
            )}
            {onStudyYearChange && (
              <div>
                <label className="block text-[10px] font-bold uppercase text-[#6D569C] mb-1">Class / Year Level</label>
                <select value={studyYear} onChange={(e) => onStudyYearChange(e.target.value)} className="w-full rounded-xl border border-[#E7E9EF] bg-[#FAFBFD] px-3 py-2 font-semibold text-[#182B55]">
                  {STUDY_YEARS.map((sy) => (
                    <option key={sy.id} value={sy.id}>{sy.label}</option>
                  ))}
                </select>
              </div>
            )}
          </div>
        )}
      </div>

      {/* Ultra-Simple 10th-Pass Plain Summary Strip + Emoji Indicator */}
      {badge && (
        <div className="pastel-card p-5 bg-gradient-to-r from-[#E4F1E5]/75 via-[#FFF2CC]/55 to-[#E5EFFB]/75 flex flex-wrap items-center justify-between gap-4">
          <div className="flex items-center gap-3.5">
            <div className="h-14 w-14 rounded-2xl bg-white border border-[#E7E9EF] flex items-center justify-center text-3xl shrink-0">
              {badge.emoji || "🙂"}
            </div>
            <div>
              <div className="text-xs font-bold uppercase text-[#6D569C]">Simple Visual Status ({range.toUpperCase()})</div>
              <div className="text-base sm:text-lg font-extrabold text-[#182B55]">
                {badge.headline || badge.level}
              </div>
              <p className="text-xs sm:text-sm text-[#454B59]">{badge.easy_read || badge.plain_summary}</p>
            </div>
          </div>
          <div className="flex items-center gap-3">
            <div className="rounded-2xl bg-white border border-[#E7E9EF] px-4 py-2 text-center">
              <div className="text-[10px] font-bold text-[#454B59]">SCORE</div>
              <div className="text-xl font-extrabold text-[#182B55]">{badge.score_out_of_100 ?? badge.score_pct ?? 74}/100</div>
            </div>
            <div className="rounded-2xl bg-white border border-[#E7E9EF] px-4 py-2 text-center">
              <div className="text-[10px] font-bold text-[#454B59]">PROGRESS</div>
              <div className={`text-lg font-extrabold inline-flex items-center gap-1 ${(badge.progress_delta_pct ?? 0) >= 0 ? "text-[#166534]" : "text-[#9D174D]"}`}>
                <TrendingUp className="h-4 w-4" /> {(badge.progress_delta_pct ?? 0) >= 0 ? "+" : ""}{badge.progress_delta_pct ?? 0}%
              </div>
            </div>
          </div>
        </div>
      )}

      {/* Authority-Only Concrete Improvement Recommendations */}
      {showAuthoritySuggestions && data.authority_improvements?.length > 0 && (
        <div className="pastel-card p-5 bg-[#FFF2CC]/55 border border-[#E7E9EF] space-y-3">
          <div className="font-bold text-base text-[#182B55]">
            Required Actions to Improve Student Wellbeing (For Authorities Only)
          </div>
          <div className="grid md:grid-cols-3 gap-3">
            {data.authority_improvements.map((imp: any, idx: number) => (
              <div key={idx} className="rounded-2xl bg-white border border-[#E7E9EF] p-3.5 text-xs space-y-1.5">
                <div className="flex items-center justify-between gap-2">
                  <span className="font-bold text-[#182B55]">{imp.area}</span>
                  <span className="rounded-full bg-[#F8E5EF] px-2 py-0.5 font-extrabold text-[#9D174D]">
                    +{imp.needed_gain_pct}% Needed
                  </span>
                </div>
                <div className="text-[11px] font-semibold text-[#5E8C61]">
                  Now: {imp.current_pct}% → Goal: {imp.target_pct}%
                </div>
                <p className="text-[#454B59] leading-relaxed">{imp.action}</p>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* 9-GRAPH ANALYTICS GRID */}
      {mode === "authority" ? (
        <div className="grid md:grid-cols-2 lg:grid-cols-3 gap-4">
          <div className="pastel-card p-4 bg-white">
            <div className="text-xs font-bold text-[#182B55] mb-2">1. Wellbeing Trend Over Time ({range.toUpperCase()})</div>
            <div className="h-52">
              <ResponsiveContainer width="100%" height="100%">
                <LineChart data={charts.wellbeing_timeline || []}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#E7E9EF" />
                  <XAxis dataKey="label" tick={{ fontSize: 10 }} />
                  <YAxis domain={[30, 100]} tick={{ fontSize: 10 }} />
                  <Tooltip />
                  <Legend wrapperStyle={{ fontSize: 10 }} />
                  <Line type="monotone" dataKey="wellbeing_pct" name="Calm & Fit %" stroke="#182B55" strokeWidth={2.5} />
                  <Line type="monotone" dataKey="participation_pct" name="Participation %" stroke="#5E8C61" strokeWidth={2} />
                </LineChart>
              </ResponsiveContainer>
            </div>
          </div>

          <div className="pastel-card p-4 bg-white">
            <div className="text-xs font-bold text-[#182B55] mb-2">2. Student Levels: Good vs Stress vs Help ({viewMode.replace(/_/g, " ")})</div>
            <div className="h-52">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={charts.student_levels_bar || []}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#E7E9EF" />
                  <XAxis dataKey="bucket" tick={{ fontSize: 9 }} />
                  <YAxis tick={{ fontSize: 10 }} />
                  <Tooltip />
                  <Legend wrapperStyle={{ fontSize: 10 }} />
                  <Bar dataKey="calm_pct" stackId="a" name="Doing Well 😊" fill="#9ED5A2" />
                  <Bar dataKey="moderate_pct" stackId="a" name="Some Stress 😐" fill="#F4D37B" />
                  <Bar dataKey="urgent_pct" stackId="a" name="Needs Help 😟" fill="#E89EC2" />
                </BarChart>
              </ResponsiveContainer>
            </div>
          </div>

          <div className="pastel-card p-4 bg-white">
            <div className="text-xs font-bold text-[#182B55] mb-2">3. Stress Intensity Curve ({academicYear})</div>
            <div className="h-52">
              <ResponsiveContainer width="100%" height="100%">
                <AreaChart data={charts.stress_intensity_curve || []}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#E7E9EF" />
                  <XAxis dataKey="label" tick={{ fontSize: 10 }} />
                  <YAxis domain={[0, 100]} tick={{ fontSize: 10 }} />
                  <Tooltip />
                  <Legend wrapperStyle={{ fontSize: 10 }} />
                  <Area type="monotone" dataKey="academic_load" name="Study Pressure" stroke="#D9779B" fill="#F8E5EF" />
                  <Area type="monotone" dataKey="calmness_score" name="Calmness Score" stroke="#5E8C61" fill="#E4F1E5" />
                </AreaChart>
              </ResponsiveContainer>
            </div>
          </div>

          <div className="pastel-card p-4 bg-white">
            <div className="text-xs font-bold text-[#182B55] mb-2">4. First Year to Last Year Breakdown ({academicYear})</div>
            <div className="h-52">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={charts.study_year_comparison || []}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#E7E9EF" />
                  <XAxis dataKey="year_label" tick={{ fontSize: 9 }} />
                  <YAxis domain={[0, 100]} tick={{ fontSize: 10 }} />
                  <Tooltip />
                  <Legend wrapperStyle={{ fontSize: 10 }} />
                  <Bar dataKey="wellbeing_pct" name="Wellbeing %" fill="#182B55" radius={[4, 4, 0, 0]} />
                  <Bar dataKey="stress_pct" name="Stress %" fill="#F4D37B" radius={[4, 4, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          </div>

          <div className="pastel-card p-4 bg-white">
            <div className="text-xs font-bold text-[#182B55] mb-2">5. Progress Tracker: Earlier vs Current (%)</div>
            <div className="h-52">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={charts.progress_tracker || []}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#E7E9EF" />
                  <XAxis dataKey="metric" tick={{ fontSize: 9 }} />
                  <YAxis domain={[0, 100]} tick={{ fontSize: 10 }} />
                  <Tooltip />
                  <Legend wrapperStyle={{ fontSize: 10 }} />
                  <Bar dataKey="earlier_pct" name="Earlier %" fill="#B8A4D9" radius={[4, 4, 0, 0]} />
                  <Bar dataKey="current_pct" name="Now %" fill="#5E8C61" radius={[4, 4, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          </div>

          <div className="pastel-card p-4 bg-white">
            <div className="text-xs font-bold text-[#182B55] mb-2">6. Sleep Hours vs Daily Study Hours</div>
            <div className="h-52">
              <ResponsiveContainer width="100%" height="100%">
                <LineChart data={charts.sleep_vs_workload || []}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#E7E9EF" />
                  <XAxis dataKey="label" tick={{ fontSize: 10 }} />
                  <YAxis domain={[2, 11]} tick={{ fontSize: 10 }} />
                  <Tooltip />
                  <Legend wrapperStyle={{ fontSize: 10 }} />
                  <Line type="monotone" dataKey="avg_sleep_hours" name="Sleep (hrs)" stroke="#5E8C61" strokeWidth={2.5} />
                  <Line type="monotone" dataKey="study_load_hours" name="Study Load (hrs)" stroke="#9D174D" strokeWidth={2} />
                </LineChart>
              </ResponsiveContainer>
            </div>
          </div>

          <div className="pastel-card p-4 bg-white">
            <div className="text-xs font-bold text-[#182B55] mb-2">7. Simple Student Level Split (%)</div>
            <div className="h-52">
              <ResponsiveContainer width="100%" height="100%">
                <PieChart>
                  <Pie data={charts.student_level_pie || []} dataKey="value" nameKey="name" innerRadius={35} outerRadius={68} label>
                    {(charts.student_level_pie || []).map((_: any, i: number) => (
                      <Cell key={i} fill={PIE_COLORS[i % PIE_COLORS.length]} />
                    ))}
                  </Pie>
                  <Tooltip />
                  <Legend wrapperStyle={{ fontSize: 10 }} />
                </PieChart>
              </ResponsiveContainer>
            </div>
          </div>

          <div className="pastel-card p-4 bg-white">
            <div className="text-xs font-bold text-[#182B55] mb-2">8. Self-Help Remedies & Support Used</div>
            <div className="h-52">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={charts.remedy_engagement || []}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#E7E9EF" />
                  <XAxis dataKey="category" tick={{ fontSize: 9 }} />
                  <YAxis tick={{ fontSize: 10 }} />
                  <Tooltip />
                  <Bar dataKey="interactions" name="Sessions" fill="#182B55" radius={[6, 6, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          </div>

          <div className="pastel-card p-4 bg-white">
            <div className="text-xs font-bold text-[#182B55] mb-2">9. Six-Pillar Wellbeing Balance vs Goal</div>
            <div className="h-52">
              <ResponsiveContainer width="100%" height="100%">
                <RadarChart data={charts.wellbeing_radar || []}>
                  <PolarGrid stroke="#E7E9EF" />
                  <PolarAngleAxis dataKey="pillar" tick={{ fontSize: 9 }} />
                  <Radar name="Current" dataKey="score" stroke="#182B55" fill="#B8A4D9" fillOpacity={0.55} />
                  <Radar name="Target" dataKey="target" stroke="#5E8C61" fill="#E4F1E5" fillOpacity={0.3} />
                  <Legend wrapperStyle={{ fontSize: 10 }} />
                  <Tooltip />
                </RadarChart>
              </ResponsiveContainer>
            </div>
          </div>
        </div>
      ) : (
        /* Personal / Student 9-View Plain Graphs */
        <div className="grid md:grid-cols-2 lg:grid-cols-3 gap-4">
          <div className="pastel-card p-4 bg-white">
            <div className="text-xs font-bold text-[#182B55] mb-2">1. Your Wellbeing Score Trend ({range.toUpperCase()})</div>
            <div className="h-52">
              <ResponsiveContainer width="100%" height="100%">
                <AreaChart data={data.weekly_trends || []}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#E7E9EF" />
                  <XAxis dataKey="date" tick={{ fontSize: 9 }} />
                  <YAxis domain={[0, 100]} tick={{ fontSize: 10 }} />
                  <Tooltip />
                  <Area type="monotone" dataKey="wellbeing_pct" name="My Wellbeing %" stroke="#182B55" fill="#E5EFFB" />
                </AreaChart>
              </ResponsiveContainer>
            </div>
          </div>

          <div className="pastel-card p-4 bg-white">
            <div className="text-xs font-bold text-[#182B55] mb-2">2. Mood, Energy & Study Balance</div>
            <div className="h-52">
              <ResponsiveContainer width="100%" height="100%">
                <LineChart data={data.weekly_trends || []}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#E7E9EF" />
                  <XAxis dataKey="date" tick={{ fontSize: 9 }} />
                  <YAxis domain={[0, 6]} tick={{ fontSize: 10 }} />
                  <Tooltip />
                  <Legend wrapperStyle={{ fontSize: 10 }} />
                  <Line type="monotone" dataKey="mood" name="Mood" stroke="#182B55" strokeWidth={2.5} />
                  <Line type="monotone" dataKey="energy" name="Energy" stroke="#B8A4D9" strokeWidth={2} />
                  <Line type="monotone" dataKey="study_balance" name="Study Balance" stroke="#5E8C61" strokeWidth={2} />
                </LineChart>
              </ResponsiveContainer>
            </div>
          </div>

          <div className="pastel-card p-4 bg-white">
            <div className="text-xs font-bold text-[#182B55] mb-2">3. Calm vs Pressure Intensity</div>
            <div className="h-52">
              <ResponsiveContainer width="100%" height="100%">
                <AreaChart data={data.weekly_trends || []}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#E7E9EF" />
                  <XAxis dataKey="date" tick={{ fontSize: 9 }} />
                  <YAxis domain={[0, 100]} tick={{ fontSize: 10 }} />
                  <Tooltip />
                  <Legend wrapperStyle={{ fontSize: 10 }} />
                  <Area type="monotone" dataKey="stress_intensity" name="Stress Load %" stroke="#D9779B" fill="#F8E5EF" />
                  <Area type="monotone" dataKey="wellbeing_pct" name="Calm %" stroke="#5E8C61" fill="#E4F1E5" />
                </AreaChart>
              </ResponsiveContainer>
            </div>
          </div>

          <div className="pastel-card p-4 bg-white">
            <div className="text-xs font-bold text-[#182B55] mb-2">4. Wellbeing Balance Pie Chart</div>
            <div className="h-52">
              <ResponsiveContainer width="100%" height="100%">
                <PieChart>
                  <Pie data={data.wellbeing_pie_breakdown || []} dataKey="value" nameKey="name" innerRadius={32} outerRadius={64} label>
                    {(data.wellbeing_pie_breakdown || []).map((_: any, i: number) => (
                      <Cell key={i} fill={PIE_COLORS[i % PIE_COLORS.length]} />
                    ))}
                  </Pie>
                  <Tooltip />
                </PieChart>
              </ResponsiveContainer>
            </div>
          </div>

          <div className="pastel-card p-4 bg-white">
            <div className="text-xs font-bold text-[#182B55] mb-2">5. Progress Tracker: Earlier vs Now</div>
            <div className="h-52">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={data.personal_progress_compare || []}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#E7E9EF" />
                  <XAxis dataKey="metric" tick={{ fontSize: 9 }} />
                  <YAxis domain={[0, 100]} tick={{ fontSize: 10 }} />
                  <Tooltip />
                  <Legend wrapperStyle={{ fontSize: 10 }} />
                  <Bar dataKey="earlier_pct" name="Earlier %" fill="#B8A4D9" radius={[4, 4, 0, 0]} />
                  <Bar dataKey="current_pct" name="Now %" fill="#5E8C61" radius={[4, 4, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          </div>

          <div className="pastel-card p-4 bg-white">
            <div className="text-xs font-bold text-[#182B55] mb-2">6. Sleep Hours Pattern</div>
            <div className="h-52">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={data.weekly_trends || []}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#E7E9EF" />
                  <XAxis dataKey="date" tick={{ fontSize: 9 }} />
                  <YAxis domain={[0, 12]} tick={{ fontSize: 10 }} />
                  <Tooltip />
                  <Bar dataKey="sleep_hours" name="Sleep Hours" fill="#B8A4D9" radius={[6, 6, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          </div>

          <div className="pastel-card p-4 bg-white">
            <div className="text-xs font-bold text-[#182B55] mb-2">7. Wellness Habits Radar vs Target</div>
            <div className="h-52">
              <ResponsiveContainer width="100%" height="100%">
                <RadarChart data={data.pillar_radar || []}>
                  <PolarGrid stroke="#E7E9EF" />
                  <PolarAngleAxis dataKey="pillar" tick={{ fontSize: 9 }} />
                  <Radar name="You" dataKey="score" stroke="#182B55" fill="#E5EFFB" fillOpacity={0.7} />
                  <Radar name="Target" dataKey="target" stroke="#5E8C61" fill="#E4F1E5" fillOpacity={0.3} />
                  <Tooltip />
                </RadarChart>
              </ResponsiveContainer>
            </div>
          </div>

          <div className="pastel-card p-4 bg-white">
            <div className="text-xs font-bold text-[#182B55] mb-2">8. Remedy & Yoga Sessions</div>
            <div className="h-52">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={data.resource_usage_by_category?.length ? data.resource_usage_by_category : [{ category: "Try Remedies", count: 0 }]}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#E7E9EF" />
                  <XAxis dataKey="category" tick={{ fontSize: 9 }} />
                  <YAxis allowDecimals={false} tick={{ fontSize: 10 }} />
                  <Tooltip />
                  <Bar dataKey="count" name="Sessions" fill="#5E8C61" radius={[6, 6, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          </div>

          <div className="pastel-card p-4 bg-white">
            <div className="text-xs font-bold text-[#182B55] mb-2">9. Calmness % After Remedies</div>
            <div className="h-52">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={data.remedy_progress_chart?.length ? data.remedy_progress_chart : [{ title: "Sound/Yoga", calmness_pct: counts.avg_remedy_calmness ?? 72 }]}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#E7E9EF" />
                  <XAxis dataKey="title" tick={{ fontSize: 9 }} />
                  <YAxis domain={[0, 100]} tick={{ fontSize: 10 }} />
                  <Tooltip />
                  <Bar dataKey="calmness_pct" name="Calmness %" fill="#F4D37B" radius={[6, 6, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
