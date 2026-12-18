import React, { useEffect, useState } from "react";
import { Link, useSearchParams } from "react-router-dom";
import {
  AlertTriangle,
  ArrowLeft,
  ArrowRight,
  Calendar,
  CheckCircle2,
  ClipboardCheck,
  HeartHandshake,
  MessageCircleHeart,
  PauseCircle,
  PhoneCall,
  Sparkles,
} from "lucide-react";
import { apiRequest } from "../../api/client";
import { AppShell } from "../../components/Layout";
import { useLanguage } from "../../context/LanguageContext";

export function AssessmentsPage() {
  const [params] = useSearchParams();
  const { language } = useLanguage();
  const [tracks, setTracks] = useState<any[]>([]);
  const [activeTrack, setActiveTrack] = useState<string | null>(params.get("track"));
  const [assessmentData, setAssessmentData] = useState<any>(null);
  const [customSurvey, setCustomSurvey] = useState<any>(null);
  const [currentIndex, setCurrentIndex] = useState(0);
  const [selectedValue, setSelectedValue] = useState<number | null>(null);
  const [safetyOverlay, setSafetyOverlay] = useState<any>(null);
  const [completionResult, setCompletionResult] = useState<any>(null);
  const [pausedMsg, setPausedMsg] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    apiRequest<any[]>("/assessments/tracks").then(setTracks).catch(() => {});
  }, []);

  useEffect(() => {
    const t = params.get("track");
    if (t === "custom_survey") {
      openCustomSurvey();
    } else if (t === "mindspace_informed" || t === "standard_reference") {
      startTrack(t);
    }
  }, [params]);

  const startTrack = async (track: "mindspace_informed" | "standard_reference") => {
    setLoading(true);
    setCompletionResult(null);
    setPausedMsg(null);
    setSafetyOverlay(null);
    setCustomSurvey(null);
    setActiveTrack(track);
    try {
      const res = await apiRequest<any>("/assessments/start", {
        method: "POST",
        body: JSON.stringify({ track, semester_phase: "mid" }),
      });
      setAssessmentData(res);
      const activeSessionNum = res.assessment.current_session_number;
      const sessionQuestions = res.questions.filter((q: any) => q.session_number === activeSessionNum);
      const firstUnanswered = sessionQuestions.findIndex((q: any) => !res.responses[q.id]);
      const idx = firstUnanswered >= 0 ? firstUnanswered : 0;
      setCurrentIndex(idx);
      const q = sessionQuestions[idx];
      setSelectedValue(q && res.responses[q.id] ? res.responses[q.id].choice_value : null);
    } finally {
      setLoading(false);
    }
  };

  const openCustomSurvey = async () => {
    setLoading(true);
    setCompletionResult(null);
    setPausedMsg(null);
    setSafetyOverlay(null);
    setAssessmentData(null);
    setActiveTrack("custom_survey");
    try {
      const res = await apiRequest<any>("/assessments/custom-survey/questions");
      setCustomSurvey(res);
      const firstUnanswered = res.questions.findIndex((q: any) => !res.saved_responses[q.id]);
      const idx = firstUnanswered >= 0 ? firstUnanswered : 0;
      setCurrentIndex(idx);
      const q = res.questions[idx];
      setSelectedValue(q && res.saved_responses[q.id] ? res.saved_responses[q.id].choice_value : null);
    } finally {
      setLoading(false);
    }
  };

  // Render Track Selection Hub
  if (!activeTrack) {
    return (
      <AppShell title="Wellbeing Check-ins & Surveys">
        <div className="space-y-6">
          <div className="pastel-card p-6 bg-gradient-to-r from-[#E5EFFB]/70 via-white to-[#E8E0F5]/55 flex flex-wrap items-center justify-between gap-4">
            <div>
              <h2 className="text-xl font-bold text-[#182B55]">Choose a Reflection Track</h2>
              <p className="text-sm text-[#454B59] mt-1">
                One question at a time, zero diagnostic labels, and pause-and-resume anytime. Your tracks are stored separately.
              </p>
            </div>
            <div className="flex items-center gap-2.5">
              <img src="/assets/robots/calmi-thinking.png" alt="CALMI Guide" className="h-14 w-14 rounded-2xl object-cover border border-[#E7E9EF] ms-robot-float" />
              <span className="rounded-full bg-white border border-[#E7E9EF] px-3 py-1 text-xs font-semibold text-[#182B55]">Take your time</span>
            </div>
          </div>
          <div className="grid md:grid-cols-3 gap-6">
            {tracks.map((tr) => (
              <div key={tr.track} className="pastel-card p-6 flex flex-col justify-between space-y-4">
                <div className="space-y-2">
                  <span className="inline-block rounded-full bg-[#E8E0F5] px-3 py-1 text-[11px] font-bold text-[#182B55]">
                    {tr.sessions} Session{tr.sessions > 1 ? "s" : ""} • {tr.total_questions} Questions
                  </span>
                  <h3 className="text-lg font-bold text-[#182B55]">{tr.title}</h3>
                  <p className="text-xs text-[#454B59] leading-relaxed">{tr.subtitle}</p>
                  <div className="rounded-xl bg-[#FAFBFD] border border-[#E7E9EF] p-2.5 text-[11px] text-[#454B59]">
                    {tr.disclaimer}
                  </div>
                </div>
                <button
                  type="button"
                  onClick={() =>
                    tr.track === "custom_survey"
                      ? openCustomSurvey()
                      : startTrack(tr.track)
                  }
                  className="btn-primary w-full text-xs"
                >
                  <ClipboardCheck className="h-4 w-4" /> Start / Resume
                </button>
              </div>
            ))}
          </div>
        </div>
      </AppShell>
    );
  }

  // Immediate Safety Check-in Screen
  if (safetyOverlay) {
    return (
      <AppShell title="You Are Not Alone — Immediate Support">
        <div className="mx-auto max-w-2xl pastel-card p-8 bg-[#F8E5EF]/50 border-[#B8A4D9] space-y-5">
          <div className="flex items-center gap-3 text-[#182B55]">
            <HeartHandshake className="h-7 w-7" />
            <h2 className="text-2xl font-extrabold">Immediate Human Support Is Available</h2>
          </div>
          <p className="text-sm text-[#182B55] leading-relaxed">{safetyOverlay.supportive_message}</p>
          <div className="rounded-2xl bg-white p-4 border border-[#E7E9EF] text-xs text-[#454B59]">
            <strong>Privacy Assurance:</strong> {safetyOverlay.confidential_counselor_pathway?.note}
          </div>

          {safetyOverlay.trusted_contact && (
            <div className="rounded-2xl bg-[#E4F1E5] p-4 text-sm text-[#182B55]">
              <strong>Your Trusted Contact:</strong> {safetyOverlay.trusted_contact.name} — {safetyOverlay.trusted_contact.phone}
            </div>
          )}

          <div className="space-y-2">
            <div className="font-bold text-sm text-[#182B55]">24/7 Confidential Helplines</div>
            {safetyOverlay.crisis_support?.helplines?.map((h: any) => (
              <div key={h.name} className="rounded-2xl bg-white p-3.5 border border-[#E7E9EF] flex items-center justify-between gap-3">
                <div>
                  <div className="text-xs font-bold text-[#182B55]">{h.name}</div>
                  <div className="text-[11px] text-[#454B59]">{h.languages}</div>
                </div>
                <div className="text-xs font-extrabold text-[#182B55] flex items-center gap-1 shrink-0">
                  <PhoneCall className="h-3.5 w-3.5" /> {h.phone}
                </div>
              </div>
            ))}
          </div>

          <div className="flex flex-wrap gap-3 pt-2">
            <Link to="/booking?urgency=priority" className="btn-primary text-xs">
              <Calendar className="h-4 w-4" /> Talk Privately With a Counselor
            </Link>
            <button type="button" onClick={() => setSafetyOverlay(null)} className="btn-secondary text-xs">
              Return to Check-in
            </button>
          </div>
        </div>
      </AppShell>
    );
  }

  // Session Completion Card
  if (completionResult) {
    return (
      <AppShell title="Check-in Reflection Saved">
        <div className="mx-auto max-w-2xl space-y-6">
          <div className="pastel-card p-8 bg-[#E4F1E5]/55 space-y-4">
            <CheckCircle2 className="h-10 w-10 text-[#182B55]" />
            <h2 className="text-2xl font-extrabold text-[#182B55]">Well Done Taking Time for Yourself</h2>
            <p className="text-sm text-[#454B59] leading-relaxed">{completionResult.completion_message}</p>
            <div className="rounded-2xl bg-white p-4 border border-[#E7E9EF] text-xs text-[#454B59]">
              <strong>Non-Diagnostic Guidance ({completionResult.support_routing?.support_level}):</strong>{" "}
              {completionResult.support_routing?.summary_guidance}
            </div>
            {completionResult.xai_drivers?.length > 0 && (
              <div className="space-y-1.5">
                <div className="text-xs font-bold text-[#182B55]">Top Areas Reflected Upon:</div>
                <div className="flex flex-wrap gap-2">
                  {completionResult.xai_drivers.map((d: any) => (
                    <span key={d.feature} className="rounded-full bg-[#E8E0F5] px-3 py-1 text-xs font-semibold text-[#182B55]">
                      {d.label}
                    </span>
                  ))}
                </div>
              </div>
            )}
            <div className="flex flex-wrap gap-3 pt-2">
              <Link to="/calmi" className="btn-primary text-xs">
                <MessageCircleHeart className="h-4 w-4" /> Chat with CALMI
              </Link>
              <Link to="/resources" className="btn-secondary text-xs">
                <Sparkles className="h-4 w-4" /> Take a Break in Resource Hub
              </Link>
              {!completionResult.all_sessions_completed && (
                <button
                  type="button"
                  onClick={() => startTrack(activeTrack as any)}
                  className="btn-secondary text-xs"
                >
                  Continue Next Session Later / Now
                </button>
              )}
              <button type="button" onClick={() => setActiveTrack(null)} className="btn-secondary text-xs">
                Back to All Tracks
              </button>
            </div>
          </div>
        </div>
      </AppShell>
    );
  }

  // Custom Survey Flow (Original Google Form — 5 Questions)
  if (activeTrack === "custom_survey" && customSurvey) {
    const qs = customSurvey.questions;
    const q = qs[currentIndex];
    const total = qs.length;

    const saveCustom = async (skip = false) => {
      if (!skip && selectedValue === null) return;
      const res = await apiRequest<any>("/assessments/custom-survey/answer", {
        method: "POST",
        body: JSON.stringify({
          cycle_id: customSurvey.active_cycle_id,
          question_id: q.id,
          choice_value: skip ? null : selectedValue,
          skipped: skip,
          consent_accepted: true,
        }),
      });
      if (res.safety_triggered && res.safety_response) {
        setSafetyOverlay(res.safety_response);
        return;
      }
      if (currentIndex + 1 < total) {
        const nextIdx = currentIndex + 1;
        setCurrentIndex(nextIdx);
        const nextQ = qs[nextIdx];
        setSelectedValue(customSurvey.saved_responses[nextQ.id]?.choice_value ?? null);
      } else {
        setCompletionResult({
          all_sessions_completed: true,
          completion_message:
            "Thank you for completing the 'Let's Talk Mental Health' Original MindSpace Custom Survey. Your answers were stored separately with privacy.",
          support_routing: {
            support_level: "SUPPORTIVE_REFLECTION",
            summary_guidance: "Explore tailored breathing, study-balance tools, or talk with CALMI whenever helpful.",
          },
          xai_drivers: [],
        });
      }
    };

    return (
      <AppShell title="Let's Talk Mental Health — Custom Survey">
        <div className="mx-auto max-w-2xl space-y-5">
          <div className="rounded-2xl bg-[#FFF2CC]/70 p-3.5 text-xs text-[#182B55]">
            {customSurvey.privacy_notice}
          </div>
          {q && (
            <div className="pastel-card p-6 sm:p-8 space-y-5">
              <div className="flex items-center justify-between text-xs font-semibold text-[#454B59]">
                <span>Question {currentIndex + 1} of {total} — You're doing well. Take your time.</span>
                <span>{q.recall_period}</span>
              </div>
              <div className="w-full h-2 rounded-full bg-[#E7E9EF] overflow-hidden">
                <div className="h-full bg-[#182B55] transition-all" style={{ width: `${((currentIndex + 1) / total) * 100}%` }} />
              </div>
              <div className="rounded-2xl bg-[#E5EFFB]/60 p-4 text-xs sm:text-sm text-[#182B55] font-medium">
                {language === "hi" && q.scenario_hi ? q.scenario_hi : q.scenario_en}
              </div>
              <h2 className="text-lg sm:text-xl font-bold text-[#182B55] leading-snug">
                {language === "hi" && q.prompt_hi ? q.prompt_hi : q.prompt_en}
              </h2>
              <div className="space-y-2.5">
                {q.choices.map((c: any) => (
                  <label
                    key={c.value}
                    className={`flex items-center gap-3 rounded-2xl border p-4 cursor-pointer transition ${
                      selectedValue === c.value
                        ? "border-[#182B55] bg-[#E8E0F5]/60"
                        : "border-[#E7E9EF] hover:bg-[#FAFBFD]"
                    }`}
                  >
                    <input
                      type="radio"
                      name="custom_choice"
                      checked={selectedValue === c.value}
                      onChange={() => setSelectedValue(c.value)}
                      className="accent-[#182B55]"
                    />
                    <span className="text-sm font-medium text-[#182B55]">
                      {language === "hi" && c.label_hi ? c.label_hi : c.label}
                    </span>
                  </label>
                ))}
              </div>
              <div className="flex flex-wrap items-center justify-between gap-3 pt-2">
                <button
                  type="button"
                  disabled={currentIndex === 0}
                  onClick={() => {
                    const prevIdx = Math.max(0, currentIndex - 1);
                    setCurrentIndex(prevIdx);
                    setSelectedValue(null);
                  }}
                  className="btn-secondary text-xs py-2.5"
                >
                  <ArrowLeft className="h-4 w-4" /> Previous
                </button>
                <div className="flex gap-2">
                  <button type="button" onClick={() => saveCustom(true)} className="btn-secondary text-xs py-2.5">
                    Skip
                  </button>
                  <button type="button" disabled={selectedValue === null} onClick={() => saveCustom(false)} className="btn-primary text-xs py-2.5">
                    {currentIndex + 1 === total ? "Submit Survey" : "Save & Next"} <ArrowRight className="h-4 w-4" />
                  </button>
                </div>
              </div>
            </div>
          )}
        </div>
      </AppShell>
    );
  }

  // 3-Session PHQ-9/GAD-7-Informed Flow (One Question at a Time)
  const activeSessionNum = assessmentData?.assessment?.current_session_number || 1;
  const sessionInfo = assessmentData?.sessions?.find((s: any) => s.session_number === activeSessionNum);
  const sessionQs = assessmentData?.questions?.filter((q: any) => q.session_number === activeSessionNum) || [];
  const q = sessionQs[currentIndex];

  const handleAnswer = async (skip = false) => {
    if (!q || (!skip && selectedValue === null)) return;
    const res = await apiRequest<any>(`/assessments/${assessmentData.assessment.id}/answer`, {
      method: "POST",
      body: JSON.stringify({
        question_id: q.id,
        choice_value: skip ? null : selectedValue,
        skipped: skip,
      }),
    });
    if (res.safety_triggered && res.safety_response) {
      setSafetyOverlay(res.safety_response);
      return;
    }
    if (currentIndex + 1 < sessionQs.length) {
      const nextIdx = currentIndex + 1;
      setCurrentIndex(nextIdx);
      const nextQ = sessionQs[nextIdx];
      setSelectedValue(assessmentData.responses[nextQ.id]?.choice_value ?? null);
    } else {
      const comp = await apiRequest<any>(
        `/assessments/${assessmentData.assessment.id}/complete-session/${activeSessionNum}`,
        { method: "POST" }
      );
      setCompletionResult(comp);
    }
  };

  const pauseSession = async () => {
    if (!assessmentData) return;
    const res = await apiRequest<{ message: string }>(`/assessments/${assessmentData.assessment.id}/pause`, {
      method: "POST",
    });
    setPausedMsg(res.message);
  };

  return (
    <AppShell title="MindSpace Wellbeing Check-in — Informed by PHQ-9 & GAD-7">
      <div className="mx-auto max-w-2xl space-y-5">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div className="text-xs font-semibold text-[#454B59]">
            {sessionInfo?.session_title || `Session ${activeSessionNum}`} • Non-diagnostic reflection
          </div>
          <button type="button" onClick={pauseSession} className="btn-secondary py-1.5 px-3 text-xs">
            <PauseCircle className="h-4 w-4" /> Save & Continue Later
          </button>
        </div>

        {pausedMsg && (
          <div className="rounded-2xl bg-[#E4F1E5] p-3.5 text-xs text-[#182B55] flex justify-between items-center">
            <span>{pausedMsg}</span>
            <button type="button" onClick={() => setActiveTrack(null)} className="font-bold underline">
              Exit to Hub
            </button>
          </div>
        )}

        {loading || !q ? (
          <div className="pastel-card p-8 text-center text-sm text-[#454B59]">Preparing your reflection...</div>
        ) : (
          <div className="pastel-card p-6 sm:p-8 space-y-5">
            <div className="flex items-center justify-between text-xs font-semibold text-[#182B55]">
              <span>Question {currentIndex + 1} of {sessionQs.length} — You're doing well. Take your time.</span>
              <span className="rounded-full bg-[#E5EFFB] px-2.5 py-0.5">{q.recall_period}</span>
            </div>

            <div className="w-full h-2 rounded-full bg-[#E7E9EF] overflow-hidden">
              <div
                className="h-full bg-[#182B55] transition-all duration-300"
                style={{ width: `${((currentIndex + 1) / sessionQs.length) * 100}%` }}
              />
            </div>

            {q.is_safety_question && (
              <div className="rounded-2xl bg-[#FFF2CC]/80 p-3 text-xs text-[#182B55] flex items-center gap-2">
                <AlertTriangle className="h-4 w-4 shrink-0" />
                <span>Personal safety check-in — answered strictly privately. Immediate support is offered if needed.</span>
              </div>
            )}

            <h2 className="text-lg sm:text-xl font-bold text-[#182B55] leading-relaxed">
              {language === "hi" && q.prompt_hi ? q.prompt_hi : q.prompt_en}
            </h2>

            <div className="space-y-2.5">
              {q.choices.map((c: any) => (
                <label
                  key={c.value}
                  className={`flex items-center gap-3 rounded-2xl border p-4 cursor-pointer transition ${
                    selectedValue === c.value
                      ? "border-[#182B55] bg-[#E8E0F5]/60"
                      : "border-[#E7E9EF] hover:bg-[#FAFBFD]"
                  }`}
                >
                  <input
                    type="radio"
                    name={`q_${q.id}`}
                    checked={selectedValue === c.value}
                    onChange={() => setSelectedValue(c.value)}
                    className="accent-[#182B55]"
                  />
                  <span className="text-sm font-medium text-[#182B55]">
                    {language === "hi" && c.label_hi ? c.label_hi : c.label}
                  </span>
                </label>
              ))}
            </div>

            <div className="flex flex-wrap items-center justify-between gap-3 pt-2">
              <button
                type="button"
                disabled={currentIndex === 0}
                onClick={() => {
                  const prevIdx = Math.max(0, currentIndex - 1);
                  setCurrentIndex(prevIdx);
                  const prevQ = sessionQs[prevIdx];
                  setSelectedValue(assessmentData.responses[prevQ.id]?.choice_value ?? null);
                }}
                className="btn-secondary text-xs py-2.5"
              >
                <ArrowLeft className="h-4 w-4" /> Previous
              </button>
              <div className="flex gap-2">
                <button type="button" onClick={() => handleAnswer(true)} className="btn-secondary text-xs py-2.5">
                  Skip
                </button>
                <button
                  type="button"
                  disabled={selectedValue === null}
                  onClick={() => handleAnswer(false)}
                  className="btn-primary text-xs py-2.5"
                >
                  {currentIndex + 1 === sessionQs.length ? "Complete Session" : "Next Question"}{" "}
                  <ArrowRight className="h-4 w-4" />
                </button>
              </div>
            </div>
          </div>
        )}
      </div>
    </AppShell>
  );
}

export function AssessmentHistoryPage() {
  const [history, setHistory] = useState<any>(null);

  useEffect(() => {
    apiRequest("/assessments/history/me").then(setHistory).catch(() => {});
  }, []);

  return (
    <AppShell title="My Check-in & Survey History">
      <div className="space-y-6">
        <div className="pastel-card p-6 space-y-4">
          <div className="flex items-center justify-between">
            <div>
              <h2 className="text-lg font-bold text-[#182B55]">MindSpace Wellbeing Check-ins (PHQ/GAD-Informed & Reference)</h2>
              <p className="text-xs text-[#454B59]">Stored separately from the Original Custom Survey. Never displayed as medical diagnoses.</p>
            </div>
            <Link to="/assessments" className="btn-primary text-xs py-2">New Check-in</Link>
          </div>
          {(history?.mindspace_and_reference_assessments || []).length === 0 ? (
            <p className="text-xs text-[#454B59]">No check-in sessions recorded yet.</p>
          ) : (
            <div className="space-y-3">
              {history.mindspace_and_reference_assessments.map((a: any) => (
                <div key={a.id} className="rounded-2xl border border-[#E7E9EF] p-4 flex flex-wrap justify-between gap-3">
                  <div>
                    <div className="text-sm font-bold text-[#182B55]">
                      {a.track === "mindspace_informed" ? "MindSpace Wellbeing Check-in (3-Session)" : "Standard Reference Self-Check"}
                    </div>
                    <div className="text-xs text-[#454B59]">
                      Started: {new Date(a.started_at).toLocaleDateString()} • Status: {a.status} (Session {a.current_session_number})
                    </div>
                  </div>
                  <div className="flex items-center gap-2">
                    {a.support_level && (
                      <span className="rounded-full bg-[#E8E0F5] px-3 py-1 text-xs font-semibold text-[#182B55]">
                        Support Tier: {a.support_level}
                      </span>
                    )}
                    {a.status !== "completed" && (
                      <Link to={`/assessments?track=${a.track}`} className="btn-secondary text-xs py-1.5 px-3">Resume</Link>
                    )}
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>

        <div className="pastel-card p-6 space-y-4">
          <div className="flex items-center justify-between">
            <div>
              <h2 className="text-lg font-bold text-[#182B55]">Original Custom Survey History ("Let's Talk Mental Health")</h2>
              <p className="text-xs text-[#454B59]">Stored exclusively in its own survey table without mixing with PHQ/GAD scores.</p>
            </div>
            <Link to="/assessments?track=custom_survey" className="btn-secondary text-xs py-2">Take Custom Survey</Link>
          </div>
          {(history?.custom_survey_history || []).length === 0 ? (
            <p className="text-xs text-[#454B59]">No custom survey entries recorded yet.</p>
          ) : (
            <div className="space-y-3">
              {history.custom_survey_history.map((c: any) => (
                <div key={c.cycle_id} className="rounded-2xl border border-[#E7E9EF] p-4 flex justify-between items-center text-xs">
                  <div>
                    <div className="font-bold text-[#182B55]">{c.survey_title}</div>
                    <div className="text-[#454B59]">{c.answered_count} of 5 questions saved • Updated {new Date(c.last_updated).toLocaleDateString()}</div>
                  </div>
                  <span className="rounded-full bg-[#E4F1E5] px-3 py-1 font-semibold text-[#182B55]">Separate Record</span>
                </div>
              ))}
            </div>
          )}
        </div>
      </div>
    </AppShell>
  );
}
