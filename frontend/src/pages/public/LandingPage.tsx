import React, { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import {
  Activity,
  ArrowRight,
  BookOpen,
  Building2,
  Calendar,
  CheckCircle2,
  ClipboardCheck,
  HeartHandshake,
  Lock,
  Mail,
  Megaphone,
  MessageCircleHeart,
  PhoneCall,
  Pin,
  ShieldCheck,
  Sparkles,
  Users,
} from "lucide-react";
import { apiRequest } from "../../api/client";
import { AccountAccessModal, AuthTab } from "../../components/AccountAccessModal";
import { PublicLayout } from "../../components/Layout";
import { useAuth } from "../../context/AuthContext";
import { useLanguage } from "../../context/LanguageContext";

const KEY_FEATURES = [
  {
    title: "CALMI AI Chatbot",
    desc: "Friendly English & Hindi wellbeing companion offering study stress tips, breathing pauses, and safe human counselor referrals—never diagnosing.",
    bg: "bg-[#E4F1E5]/55",
    icon: MessageCircleHeart,
    to: "/calmi",
  },
  {
    title: "Wellbeing Check-ins",
    desc: "Three gentle short sessions (6, 6, and 4 items) informed by PHQ-9 and GAD-7, plus the separate 5-question Original Custom Survey.",
    bg: "bg-[#E8E0F5]/65",
    icon: ClipboardCheck,
    to: "/assessments",
  },
  {
    title: "Personalized Insights",
    desc: "Track weekly mood, energy, sleep, and study balance alongside transparent ML explainability drivers and tailored recommendations.",
    bg: "bg-[#E5EFFB]/65",
    icon: Activity,
    to: "/insights",
  },
  {
    title: "MINDMATES Community",
    desc: "Pseudonymous, moderated peer support where students share encouragement safely with built-in reporting and user blocking.",
    bg: "bg-[#FFF2CC]/65",
    icon: Users,
    to: "/community",
  },
  {
    title: "Counselor Booking",
    desc: "Match with campus or remote counselors by language and specialty, confirm slots, reschedule easily, and meet in encrypted rooms.",
    bg: "bg-[#F8E5EF]/60",
    icon: Calendar,
    to: "/booking",
  },
  {
    title: "Resource Hub",
    desc: "Bilingual self-help guides, desk yoga, interactive 4-4-4-4 guided breathing timer, sensory grounding audio, and 24/7 crisis contacts.",
    bg: "bg-[#E7E9EF]/65",
    icon: BookOpen,
    to: "/resources",
  },
];

const HOW_STEPS = [
  { step: "1. Check-in", desc: "Share a quick daily mood pulse or answer one calm question at a time at your own pace." },
  { step: "2. Understand", desc: "Notice everyday patterns across sleep, study workload, energy, and campus deadlines." },
  { step: "3. Get Insights", desc: "Receive transparent, non-diagnostic domain drivers and practical coping recommendations." },
  { step: "4. Find Support", desc: "Chat with CALMI, connect anonymously on MINDMATES, or book a confidential counselor." },
  { step: "5. Track Progress", desc: "Build resilient habits across Start, Mid, and End of semester—privately and safely." },
];

const TRUST_CARDS = [
  {
    title: "Private Student Reflections",
    badge: "Zero PII Leak",
    desc: "Individual check-ins and CALMI chats are encrypted at rest and never exposed to professors or organization admins.",
  },
  {
    title: "K-Anonymity Campus Trends",
    badge: "k ≥ 5 Suppressed",
    desc: "Institutional cohorts smaller than 5 participants are automatically suppressed so nobody can be re-identified.",
  },
  {
    title: "Deterministic Safety Workflow",
    badge: "Human First",
    desc: "Personal safety indicators bypass ML queues and immediately offer crisis helplines, trusted contacts, and priority counseling.",
  },
  {
    title: "Non-Diagnostic Commitment",
    badge: "Supportive Only",
    desc: "MindSpace never outputs clinical diagnoses or uses wellbeing reflections for grading, attendance, or discipline.",
  },
  {
    title: "11-Model Stratified ML Engine",
    badge: "Calibrated AI",
    desc: "Compares 11 classifiers, 3 regression baselines, and NLP sentiment via cross-validation—never fabricating accuracy.",
  },
  {
    title: "Real OAuth 2.0 & RBAC",
    badge: "Role Separated",
    desc: "Google, Microsoft, and GitHub OAuth plus email/password with bcrypt, audit logs, export, and instant deletion.",
  },
];

export function LandingPage() {
  const { t } = useLanguage();
  const { user } = useAuth();
  const [authModalOpen, setAuthModalOpen] = useState(false);
  const [authTab, setAuthTab] = useState<AuthTab>("signin");

  const [contact, setContact] = useState({ name: "", email: "", topic: "General Question", message: "" });
  const [contactStatus, setContactStatus] = useState<string | null>(null);
  const [contactSending, setContactSending] = useState(false);
  const [liveTeam, setLiveTeam] = useState<
    Array<{
      user_id: string;
      full_name: string;
      designation: string;
      role: string;
      profile_photo_url?: string | null;
      is_primary_owner?: boolean;
      availability_status?: string;
    }>
  >([]);

  const [siteCfg, setSiteCfg] = useState<{
    hero_badge?: string;
    hero_title?: string;
    hero_tagline?: string;
    hero_subtitle?: string;
    about_title?: string;
    about_description?: string;
    about_email?: string;
    about_highlights?: string[];
    contact_title?: string;
    contact_description?: string;
    contact_email?: string;
    contact_phone?: string;
    helpline_text?: string;
  }>({});
  const [notices, setNotices] = useState<any[]>([]);

  useEffect(() => {
    apiRequest<any[]>("/organizations/public/team")
      .then((rows) => {
        if (Array.isArray(rows)) setLiveTeam(rows);
      })
      .catch(() => {});
    apiRequest<any>("/site/public")
      .then((res) => {
        if (res?.config) setSiteCfg(res.config);
        if (Array.isArray(res?.notices)) setNotices(res.notices);
      })
      .catch(() => {});
  }, []);

  const openAuth = (tab: AuthTab) => {
    setAuthTab(tab);
    setAuthModalOpen(true);
  };

  const sendContact = async (e: React.FormEvent) => {
    e.preventDefault();
    setContactSending(true);
    setContactStatus(null);
    try {
      const res = await apiRequest<{ message: string }>("/contact", {
        method: "POST",
        body: JSON.stringify(contact),
      });
      setContactStatus(res.message);
      setContact({ name: "", email: "", topic: "General Question", message: "" });
    } catch (err: any) {
      setContactStatus(err.message || "Could not send message.");
    } finally {
      setContactSending(false);
    }
  };

  return (
    <PublicLayout onOpenAuth={openAuth}>
      {/* 1. HERO WITH PASTEL MESH GRADIENT & WAVING CALMI ROBOT SPOTLIGHT */}
      <section id="home" className="ms-pastel-hero border-b border-[#E7E9EF] py-14 sm:py-20">
        <div className="mx-auto max-w-7xl px-4 sm:px-6 grid lg:grid-cols-12 gap-10 items-center">
          <div className="lg:col-span-7 space-y-5">
            <div className="inline-flex items-center gap-2 rounded-full bg-[#E8E0F5] px-3.5 py-1.5 text-xs font-semibold text-[#182B55]">
              <Sparkles className="h-3.5 w-3.5" />
              {siteCfg.hero_badge || `MINDSPACE • ${t("brandTagline")}`}
            </div>

            <h1 className="text-4xl sm:text-5xl lg:text-6xl font-extrabold tracking-tight text-[#182B55] leading-[1.1]">
              {siteCfg.hero_title || t("heroTitle")} <span aria-hidden="true">✨</span>
            </h1>

            <p className="text-lg sm:text-xl font-semibold text-[#6D569C]">
              {siteCfg.hero_tagline || "Proactive, Stigma-Free Student Mental Wellbeing Ecosystem."}
            </p>

            <p className="text-base sm:text-lg text-[#454B59] max-w-2xl leading-relaxed">
              {siteCfg.hero_subtitle || t("heroSubtitle")}
            </p>

            <div className="flex flex-wrap items-center gap-3.5 pt-2">
              {user ? (
                <Link to="/dashboard" className="rounded-2xl px-6 py-3.5 bg-[#182B55] text-white text-sm font-bold shadow-soft hover:bg-[#233D78] inline-flex items-center gap-2 transition">
                  Open My Wellbeing Space <ArrowRight className="h-4 w-4" />
                </Link>
              ) : (
                <button
                  type="button"
                  onClick={() => openAuth("register")}
                  className="rounded-2xl px-6 py-3.5 bg-[#182B55] text-white text-sm font-bold shadow-soft hover:bg-[#233D78] inline-flex items-center gap-2 transition"
                >
                  {t("getStarted")} <ArrowRight className="h-4 w-4" />
                </button>
              )}
              <a
                href="#how-it-works"
                className="rounded-2xl px-6 py-3.5 border border-[#B8A4D9]/70 bg-white/90 text-sm font-bold text-[#182B55] hover:bg-[#F8E5EF]/50 transition"
              >
                {t("exploreMindspace")}
              </a>
            </div>
          </div>

          {/* Right Robot Mascot Spotlight Card */}
          <div className="lg:col-span-5">
            <div className="ms-card p-6 sm:p-8 bg-gradient-to-b from-white to-[#F7F3FC] flex flex-col items-center text-center space-y-4">
              <div className="w-44 h-44 sm:w-56 sm:h-56 rounded-3xl p-1.5 border border-[#E7E9EF] shadow-sm bg-gradient-to-br from-[#E8E0F5] via-[#F8E5EF] to-[#E5EFFB] ms-robot-float">
                <img
                  src="/assets/robots/calmi-landing.png"
                  alt="CALMI MindSpace Wellbeing Robot"
                  className="w-full h-full object-cover rounded-2xl bg-white"
                />
              </div>
              <span className="bg-white/90 px-3 py-1 rounded-full border border-[#E7E9EF] text-xs font-semibold text-[#454B59]">
                CALMI • Your Wellbeing Companion
              </span>
              <p className="max-w-xs text-sm text-[#454B59] leading-relaxed">
                “Gentle daily check-ins, bilingual EN/हिन्दी reflections, and trusted human counselors—always at your pace.”
              </p>
            </div>
          </div>
        </div>
      </section>

      {/* OFFICIAL ADMIN NOTICE BOARD */}
      {notices.length > 0 && (
        <section id="notices" className="bg-[#FFF2CC]/35 border-b border-[#E7E9EF] py-10">
          <div className="mx-auto max-w-7xl px-4 sm:px-6 space-y-4">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <div className="flex items-center gap-2">
                <Megaphone className="h-5 w-5 text-[#92400E]" />
                <h2 className="text-xl sm:text-2xl font-bold text-[#182B55]">MindSpace Official Notice Board</h2>
              </div>
              <span className="rounded-full bg-white border border-[#E7E9EF] px-3 py-1 text-xs font-bold text-[#182B55]">
                Published by Application Admin ({notices.length})
              </span>
            </div>
            <div className="grid md:grid-cols-2 lg:grid-cols-3 gap-4">
              {notices.map((n) => (
                <div key={n.id} className="ms-card p-5 bg-white space-y-2">
                  <div className="flex items-center justify-between gap-2">
                    <span className="inline-flex items-center gap-1 rounded-full bg-[#E8E0F5] px-2.5 py-0.5 text-[10px] font-bold text-[#182B55]">
                      {n.is_pinned && <Pin className="h-3 w-3 text-[#9D174D]" />}
                      {n.category}
                    </span>
                    <span className="text-[10px] text-[#454B59]">
                      {n.created_at ? new Date(n.created_at).toLocaleDateString() : ""}
                    </span>
                  </div>
                  <h3 className="font-bold text-sm text-[#182B55]">{n.title}</h3>
                  <p className="text-xs text-[#454B59] leading-relaxed">{n.message}</p>
                  <div className="text-[10px] font-semibold text-[#5E8C61]">Notice by {n.author_name}</div>
                </div>
              ))}
            </div>
          </div>
        </section>
      )}

      {/* 2. ABOUT MINDSPACE (ClariScope 12-Col Split + 2x2 Pastel Mini-Cards) */}
      <section id="about" className="mx-auto max-w-7xl px-4 sm:px-6 py-16">
        <div className="grid md:grid-cols-12 gap-8 items-center">
          <div className="md:col-span-7 ms-card p-7 sm:p-8 bg-[#FFFDF9] space-y-5">
            <h2 className="text-2xl sm:text-3xl font-bold text-[#182B55]">
              {siteCfg.about_title || "What is MINDSPACE?"}
            </h2>
            <p className="text-sm sm:text-base text-[#454B59] leading-relaxed">
              {siteCfg.about_description ||
                "College students often navigate exam pressure, sleep disruption, and isolation silently due to stigma or limited counseling availability. MINDSPACE bridges early self-reflection, AI emotional first aid, peer solidarity, and campus counseling in one supportive space."}
            </p>
            <div>
              <h3 className="font-bold text-sm text-[#182B55] mb-3">What MindSpace gives you:</h3>
              <div className="grid sm:grid-cols-2 gap-2.5 text-xs sm:text-sm text-[#454B59]">
                {(siteCfg.about_highlights?.length
                  ? siteCfg.about_highlights
                  : [
                      "One-question-at-a-time gentle check-ins",
                      "Bilingual English & हिन्दी CALMI guidance",
                      "Separate Original Custom Survey tracking",
                      "MINDMATES pseudonymous peer support",
                      "Private counselor video & chat booking",
                      "Strict non-diagnostic, privacy-first design",
                    ]
                ).map((pt) => (
                  <div key={pt} className="flex items-start gap-2">
                    <CheckCircle2 className="h-4 w-4 text-[#166534] shrink-0 mt-0.5" />
                    <span>{pt}</span>
                  </div>
                ))}
              </div>
            </div>
            <div className="pt-2 border-t border-[#E7E9EF] text-xs text-[#454B59] flex flex-wrap items-center gap-4">
              <a
                href={`mailto:${siteCfg.about_email || "work64994@gmail.com"}`}
                className="inline-flex items-center gap-1.5 font-semibold text-[#182B55] hover:underline"
              >
                <Mail className="h-3.5 w-3.5 text-[#6D569C]" /> About &amp; Team Desk: {siteCfg.about_email || "work64994@gmail.com"}
              </a>
            </div>
          </div>

          <div className="md:col-span-5 grid grid-cols-2 gap-4">
            <div className="rounded-2xl p-5 border border-[#F8E5EF] bg-[#F8E5EF]/60 space-y-2">
              <HeartHandshake className="h-5 w-5 text-[#9D174D]" />
              <div className="font-bold text-sm text-[#182B55]">Student First</div>
              <p className="text-xs text-[#454B59]">Never a hospital portal or patient label—always supportive wellness.</p>
            </div>
            <div className="rounded-2xl p-5 border border-[#FFF2CC] bg-[#FFF2CC]/75 space-y-2">
              <MessageCircleHeart className="h-5 w-5 text-[#92400E]" />
              <div className="font-bold text-sm text-[#182B55]">CALMI AI Guide</div>
              <p className="text-xs text-[#454B59]">Reflect in English or Hindi with breathing & study pacing tips.</p>
            </div>
            <div className="rounded-2xl p-5 border border-[#E5EFFB] bg-[#E5EFFB]/75 space-y-2">
              <ClipboardCheck className="h-5 w-5 text-[#182B55]" />
              <div className="font-bold text-sm text-[#182B55]">3 Short Sessions</div>
              <p className="text-xs text-[#454B59]">Pause & resume check-ins with instant human safety pathways.</p>
            </div>
            <div className="rounded-2xl p-5 border border-[#E4F1E5] bg-[#E4F1E5]/75 space-y-2">
              <Lock className="h-5 w-5 text-[#166534]" />
              <div className="font-bold text-sm text-[#182B55]">Zero PII Exposure</div>
              <p className="text-xs text-[#454B59]">Admins only view anonymized, k-anonymity aggregated trends.</p>
            </div>
          </div>
        </div>
      </section>

      {/* 3. HOW MINDSPACE WORKS (Tinted Lavender Band + Mini Robot) */}
      <section id="how-it-works" className="bg-[#E8E0F5]/30 border-y border-[#E7E9EF] py-14">
        <div className="mx-auto max-w-7xl px-4 sm:px-6 space-y-8">
          <div className="flex flex-wrap items-center justify-between gap-4">
            <div>
              <h2 className="text-2xl sm:text-3xl font-bold text-[#182B55]">How MINDSPACE Works</h2>
              <p className="text-sm text-[#454B59] mt-1">
                Check-in → Understand → Get Insights → Find Support → Track Progress
              </p>
            </div>
            <div className="flex items-center gap-3">
              <div className="w-14 h-14 rounded-2xl p-1 border border-[#E7E9EF] bg-gradient-to-br from-[#E8E0F5] via-[#F8E5EF] to-[#E5EFFB] shadow-sm ms-robot-float">
                <img
                  src="/assets/robots/calmi-thinking.png"
                  alt="CALMI Thinking Robot"
                  className="w-full h-full object-cover rounded-xl bg-white"
                />
              </div>
              <span className="rounded-full bg-white border border-[#E7E9EF] px-3 py-1 text-xs font-semibold text-[#182B55]">
                CALMI guides every step
              </span>
            </div>
          </div>

          <div className="grid sm:grid-cols-2 lg:grid-cols-5 gap-4">
            {HOW_STEPS.map((s) => (
              <div key={s.step} className="ms-card p-5 bg-white space-y-2">
                <div className="text-sm font-bold text-[#6D569C]">{s.step}</div>
                <p className="text-xs sm:text-sm text-[#454B59] leading-relaxed">{s.desc}</p>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* 4. KEY FEATURES (6 Pastel Cards) */}
      <section id="features" className="mx-auto max-w-7xl px-4 sm:px-6 py-16 space-y-8">
        <div className="text-center max-w-2xl mx-auto space-y-2">
          <h2 className="text-2xl sm:text-3xl font-bold text-[#182B55]">Built for Real Campus Wellbeing</h2>
          <p className="text-sm sm:text-base text-[#454B59]">
            Six connected pillars bridging everyday check-ins, AI companionship, peers, and counselors.
          </p>
        </div>
        <div className="grid sm:grid-cols-2 lg:grid-cols-3 gap-5">
          {KEY_FEATURES.map((f) => {
            const Icon = f.icon;
            return (
              <Link key={f.title} to={f.to} className={`rounded-2xl p-6 border border-[#E7E9EF] hover:-translate-y-1 transition ${f.bg}`}>
                <Icon className="h-5 w-5 text-[#182B55] mb-3" />
                <h3 className="font-bold text-base text-[#182B55]">{f.title}</h3>
                <p className="text-xs sm:text-sm text-[#454B59] mt-2 leading-relaxed">{f.desc}</p>
              </Link>
            );
          })}
        </div>
      </section>

      {/* 5. PRIVACY, SAFETY & RELIABILITY (Tinted Baby Blue Band) */}
      <section id="reliability" className="bg-[#E5EFFB]/45 border-y border-[#E7E9EF] py-14">
        <div className="mx-auto max-w-7xl px-4 sm:px-6 space-y-8">
          <div className="max-w-2xl space-y-1">
            <h2 className="text-2xl sm:text-3xl font-bold text-[#182B55]">Privacy, Safety & Reliability</h2>
            <p className="text-sm text-[#454B59]">
              Engineered with strict data separation, calibrated validation, and human-in-the-loop safety.
            </p>
          </div>
          <div className="grid sm:grid-cols-2 lg:grid-cols-3 gap-4">
            {TRUST_CARDS.map((card) => (
              <div key={card.title} className="ms-card p-5 bg-white space-y-2">
                <div className="flex items-center justify-between gap-2">
                  <h3 className="font-bold text-sm text-[#182B55]">{card.title}</h3>
                  <span className="rounded-full bg-[#E8E0F5] px-2.5 py-0.5 text-[11px] font-bold text-[#182B55] shrink-0">
                    {card.badge}
                  </span>
                </div>
                <p className="text-xs text-[#454B59] leading-relaxed">{card.desc}</p>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* 6. ORGANIZATION SUPPORT & SEMESTER INSIGHTS (Soft Yellow Band) */}
      <section className="bg-[#FFF2CC]/35 border-b border-[#E7E9EF] py-14">
        <div className="mx-auto max-w-7xl px-4 sm:px-6 grid lg:grid-cols-12 gap-8 items-center">
          <div className="lg:col-span-7 space-y-3">
            <span className="inline-block rounded-full bg-white border border-[#E7E9EF] px-3 py-1 text-[11px] font-bold text-[#182B55]">
              CAMPUS ECOSYSTEM • START / MID / END SEMESTER
            </span>
            <h2 className="text-2xl sm:text-3xl font-bold text-[#182B55]">
              Empowering Colleges & Universities Without Exposing Private Data
            </h2>
            <p className="text-sm text-[#454B59] leading-relaxed">
              Onboard students and professors via secure institution codes or invitations, monitor anonymized Start, Mid, and End-of-semester engagement trends, and coordinate proactive awareness workshops ahead of exam weeks.
            </p>
            <div className="flex flex-wrap gap-3 pt-2">
              <button type="button" onClick={() => openAuth("organization")} className="btn-primary text-xs py-2.5">
                <Building2 className="h-4 w-4" /> Register Organization
              </button>
              <Link to="/register?mode=member" className="btn-secondary text-xs py-2.5">
                Join Campus via Code
              </Link>
            </div>
          </div>
          <div className="lg:col-span-5 ms-card p-6 bg-white space-y-3">
            <div className="flex items-center gap-3">
              <img
                src="/assets/robots/calmi-calm.png"
                alt="CALMI Mindfulness Robot"
                className="h-14 w-14 rounded-2xl object-cover border border-[#E7E9EF]"
              />
              <div>
                <div className="font-bold text-sm text-[#182B55]">Four Role-Separated Dashboards</div>
                <div className="text-xs text-[#454B59]">Individual • Student • Professor • Org Admin</div>
              </div>
            </div>
            <div className="grid grid-cols-3 gap-2 text-center text-xs pt-1">
              <div className="rounded-xl bg-[#E4F1E5]/70 p-2.5">
                <div className="font-bold text-[#182B55]">Start</div>
                <div className="text-[#454B59]">Baseline</div>
              </div>
              <div className="rounded-xl bg-[#FFF2CC]/80 p-2.5">
                <div className="font-bold text-[#182B55]">Mid</div>
                <div className="text-[#454B59]">Workload</div>
              </div>
              <div className="rounded-xl bg-[#F8E5EF]/80 p-2.5">
                <div className="font-bold text-[#182B55]">End</div>
                <div className="text-[#454B59]">Pre-Exam</div>
              </div>
            </div>
          </div>
        </div>
      </section>

      {/* 7. OUR APPLICATION TEAM & CARE SPECIALISTS (Live from Database / App Admin Portal) */}
      <section id="team" className="mx-auto max-w-7xl px-4 sm:px-6 py-14 space-y-6">
        <div className="flex flex-wrap items-end justify-between gap-4">
          <div className="max-w-2xl space-y-1">
            <h2 className="text-2xl sm:text-3xl font-bold text-[#182B55]">Our Application &amp; Support Team</h2>
            <p className="text-sm text-[#454B59]">
              Live platform leadership, faculty supervision, doctors, and dedicated support specialists managed in the Administration Owner Portal.
            </p>
          </div>
          <span className="rounded-full bg-[#E8E0F5] px-3.5 py-1.5 text-xs font-bold text-[#182B55]">
            {liveTeam.length} Active Team Member{liveTeam.length === 1 ? "" : "s"}
          </span>
        </div>
        <div className="grid sm:grid-cols-2 lg:grid-cols-3 gap-5">
          {liveTeam.map((member) => {
            const roleDescMap: Record<string, string> = {
              app_admin: "Leads MindSpace platform governance, organizational support oversight, and operational excellence.",
              doctor: "Provides preventive wellbeing medical guidance and urgent 5-minute student wellness triage.",
              counselor: "Guides students with compassionate counseling, stress management, and Google Meet sessions.",
              professor: "Supervises academic wellbeing cohorts and connects classes smoothly to timely support.",
              mentor: "Offers student-friendly mentorship, study-life pacing, and trusted peer navigation.",
            };
            const isAvail = (member.availability_status || "available") === "available";
            return (
              <div key={member.user_id} className="ms-card p-5 bg-white space-y-3">
                <div className="flex items-center gap-3">
                  <img
                    src={member.profile_photo_url || "/assets/team/counselor_meera.png"}
                    alt={member.full_name}
                    className="h-14 w-14 rounded-2xl object-cover border border-[#E7E9EF] shrink-0"
                  />
                  <div className="min-w-0">
                    <div className="flex flex-wrap items-center gap-1.5">
                      <span className="inline-block rounded-full bg-[#E8E0F5] px-2.5 py-0.5 text-[10px] font-bold text-[#182B55]">
                        {member.designation}
                      </span>
                      <span
                        className={`inline-block rounded-full px-2 py-0.5 text-[10px] font-bold ${
                          isAvail ? "bg-[#E4F1E5] text-[#166534]" : "bg-[#FFF2CC] text-[#92400E]"
                        }`}
                      >
                        {isAvail ? "Active" : (member.availability_status || "away").replace(/_/g, " ")}
                      </span>
                    </div>
                    <div className="font-bold text-sm text-[#182B55] mt-1 truncate">{member.full_name}</div>
                  </div>
                </div>
                <p className="text-xs text-[#454B59] leading-relaxed">
                  {roleDescMap[member.role] || "Supports student wellbeing and proactive emotional care across MindSpace."}
                </p>
              </div>
            );
          })}
        </div>
      </section>

      {/* 8. CONTACT US */}
      <section id="contact" className="mx-auto max-w-7xl px-4 sm:px-6 py-16 grid lg:grid-cols-12 gap-8 items-start">
        <div className="lg:col-span-5 space-y-4">
          <h2 className="text-2xl sm:text-3xl font-bold text-[#182B55]">
            {siteCfg.contact_title || "Contact MindSpace"}
          </h2>
          <p className="text-sm text-[#454B59]">
            {siteCfg.contact_description || "Questions about campus onboarding, counselor integration, or accessibility? Send us a note."}
          </p>
          <div className="ms-card p-5 bg-white space-y-2.5 text-xs sm:text-sm">
            <a
              href={`mailto:${siteCfg.contact_email || "work64994@gmail.com"}`}
              className="flex items-center gap-2 font-semibold text-[#182B55] hover:underline"
            >
              <Mail className="h-4 w-4 text-[#6D569C]" /> {siteCfg.contact_email || "work64994@gmail.com"}
            </a>
            <a
              href={`tel:${(siteCfg.contact_phone || "+91 7262039577").replace(/\s+/g, "")}`}
              className="flex items-center gap-2 font-semibold text-[#182B55] hover:underline"
            >
              <PhoneCall className="h-4 w-4 text-[#5E8C61]" /> {siteCfg.contact_phone || "+91 7262039577"}
            </a>
          </div>
        </div>

        <form onSubmit={sendContact} className="lg:col-span-7 ms-card p-6 sm:p-8 bg-white space-y-4">
          {contactStatus && <div className="rounded-2xl bg-[#E4F1E5] p-3 text-xs text-[#182B55]">{contactStatus}</div>}
          <div className="grid sm:grid-cols-2 gap-3">
            <input required placeholder="Your Name" value={contact.name} onChange={(e) => setContact({ ...contact, name: e.target.value })} className="rounded-xl border border-[#E7E9EF] px-4 py-2.5 text-sm" />
            <input required type="email" placeholder="Email Address" value={contact.email} onChange={(e) => setContact({ ...contact, email: e.target.value })} className="rounded-xl border border-[#E7E9EF] px-4 py-2.5 text-sm" />
          </div>
          <select value={contact.topic} onChange={(e) => setContact({ ...contact, topic: e.target.value })} className="w-full rounded-xl border border-[#E7E9EF] bg-white px-4 py-2.5 text-sm">
            <option>General Question</option>
            <option>Campus / Organization Onboarding</option>
            <option>Counselor Partnership</option>
            <option>Privacy & Data Rights</option>
          </select>
          <textarea required minLength={10} rows={3} placeholder="How can we help?" value={contact.message} onChange={(e) => setContact({ ...contact, message: e.target.value })} className="w-full rounded-xl border border-[#E7E9EF] px-4 py-2.5 text-sm" />
          <button type="submit" disabled={contactSending} className="btn-primary text-xs">
            {contactSending ? "Sending..." : "Send Query"}
          </button>
        </form>
      </section>

      <AccountAccessModal open={authModalOpen} initialTab={authTab} onClose={() => setAuthModalOpen(false)} />
    </PublicLayout>
  );
}
