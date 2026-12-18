import React, { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { CheckCircle2, Mail, PhoneCall, ShieldCheck, Sparkles } from "lucide-react";
import { apiRequest } from "../../api/client";
import { PublicLayout } from "../../components/Layout";

export function AboutPage() {
  const [cfg, setCfg] = useState<any>({});
  useEffect(() => {
    apiRequest<any>("/site/public")
      .then((res) => res?.config && setCfg(res.config))
      .catch(() => {});
  }, []);

  return (
    <PublicLayout>
      <div className="mx-auto max-w-4xl px-4 py-12 space-y-8">
        <div className="pastel-card p-8 bg-[#E8E0F5]/40 space-y-4">
          <h1 className="text-3xl font-extrabold text-[#182B55]">{cfg.about_title || "About MINDSPACE"}</h1>
          <p className="text-[#454B59] leading-relaxed">
            {cfg.about_description ||
              'MINDSPACE — "Where Technology Meets Emotional Support" — is an AI-driven digital wellbeing and psychological support ecosystem created specifically for college and university students.'}
          </p>
          <p className="text-[#454B59] leading-relaxed">
            Inspired by student-centered research across 26 mental wellbeing studies and campus semester trends, MindSpace replaces cold clinical interfaces with warm, stigma-free check-ins, bilingual Hindi–English support, peer community encouragement, and timely access to human counselors.
          </p>
          <div className="pt-2 flex flex-wrap gap-4 text-xs font-semibold text-[#182B55]">
            <a href={`mailto:${cfg.about_email || "work64994@gmail.com"}`} className="inline-flex items-center gap-1.5 hover:underline">
              <Mail className="h-4 w-4 text-[#6D569C]" /> About Team Email: {cfg.about_email || "work64994@gmail.com"}
            </a>
            <a href={`tel:${(cfg.contact_phone || "+91 7262039577").replace(/\s+/g, "")}`} className="inline-flex items-center gap-1.5 hover:underline">
              <PhoneCall className="h-4 w-4 text-[#5E8C61]" /> {cfg.contact_phone || "+91 7262039577"}
            </a>
          </div>
        </div>
        <div className="grid sm:grid-cols-2 gap-6">
          <div className="pastel-card p-6 space-y-2">
            <h2 className="font-bold text-[#182B55]">What MindSpace Is</h2>
            <p className="text-sm text-[#454B59]">A supportive daily reflection space, self-help hub, peer community, and counselor bridge that helps students notice stress early.</p>
          </div>
          <div className="pastel-card p-6 space-y-2 bg-[#FFF2CC]/50">
            <h2 className="font-bold text-[#182B55]">What MindSpace Is Not</h2>
            <p className="text-sm text-[#454B59]">MindSpace is not a hospital system, diagnostic engine, or replacement for licensed human therapists. Automated insights never serve as medical diagnoses.</p>
          </div>
        </div>
      </div>
    </PublicLayout>
  );
}

export function FeaturesPage() {
  const items = [
    ["CALMI Bilingual Chatbot", "English & Hindi supportive dialogue with sentiment signals, study tips, breathing guidance, and human referral links."],
    ["3-Session Gentle Check-ins", "PHQ-9 & GAD-7-informed scenario questions split into 6, 6, and 4 items with pause/resume and immediate safety support."],
    ["Separate Custom Wellbeing Survey", "Dedicated 5-question 'Let's Talk Mental Health' check-in stored separately without mixing scores."],
    ["Explainable ML Support Routing", "11 Scikit-learn/XGBoost classifiers & 3 regression pipelines benchmarked transparently with clear domain driver explanations."],
    ["MINDMATES Community", "Pseudonymous peer encouragement with content moderation, reporting, and one-click user blocking."],
    ["Counselor Matching & Online Room", "Filter counselors by language and specialty, confirm or reschedule slots, and meet in private encrypted chat/video rooms."],
  ];
  return (
    <PublicLayout>
      <div className="mx-auto max-w-6xl px-4 py-12 space-y-8">
        <div className="text-center max-w-2xl mx-auto space-y-2">
          <h1 className="text-3xl font-extrabold text-[#182B55]">Platform Features</h1>
          <p className="text-[#454B59]">Every layer built for clarity, privacy, and compassionate student support.</p>
        </div>
        <div className="grid md:grid-cols-3 gap-6">
          {items.map(([title, desc], i) => (
            <div key={title} className={`pastel-card p-6 ${i % 2 === 0 ? "bg-[#E5EFFB]/50" : "bg-[#F8E5EF]/50"}`}>
              <Sparkles className="h-5 w-5 text-[#182B55] mb-3" />
              <h2 className="font-bold text-lg text-[#182B55]">{title}</h2>
              <p className="text-sm text-[#454B59] mt-2 leading-relaxed">{desc}</p>
            </div>
          ))}
        </div>
      </div>
    </PublicLayout>
  );
}

export function HowItWorksPage() {
  const layers = [
    ["1. Access Layer", "Responsive React web interface, CALMI companion, and role-separated dashboards for Individuals, Students, Professors, Org Admins, and Counselors."],
    ["2. Data Sources & 3. Pipeline", "Separate ingestion channels flow through validation, PII cleaning, normalization, tokenization, TF-IDF/features, and k-anonymity filtering."],
    ["4. AI/ML & 5. Decision Engine", "Calibrated ML benchmarks + NLP sentiment feed explainable recommendations and deterministic human-safety routing."],
    ["6. Support & 7. Secure Storage", "Counselor scheduling, MINDMATES, Resource Hub, and segregated PostgreSQL/encrypted storage with RBAC and audit logs."],
  ];
  return (
    <PublicLayout>
      <div className="mx-auto max-w-5xl px-4 py-12 space-y-8">
        <h1 className="text-3xl font-extrabold text-[#182B55]">How MindSpace Works</h1>
        <div className="space-y-4">
          {layers.map(([title, desc]) => (
            <div key={title} className="pastel-card p-6 flex gap-4 items-start">
              <CheckCircle2 className="h-6 w-6 text-[#182B55] shrink-0 mt-0.5" />
              <div>
                <h2 className="font-bold text-[#182B55]">{title}</h2>
                <p className="text-sm text-[#454B59] mt-1">{desc}</p>
              </div>
            </div>
          ))}
        </div>
        <Link to="/register" className="btn-primary">Create Your Free Space</Link>
      </div>
    </PublicLayout>
  );
}

export function ContactPage() {
  const [name, setName] = useState("");
  const [email, setEmail] = useState("");
  const [topic, setTopic] = useState("General Question");
  const [message, setMessage] = useState("");
  const [statusMsg, setStatusMsg] = useState<string | null>(null);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);
  const [cfg, setCfg] = useState<any>({});

  useEffect(() => {
    apiRequest<any>("/site/public")
      .then((res) => res?.config && setCfg(res.config))
      .catch(() => {});
  }, []);

  const onSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setSubmitting(true);
    setErrorMsg(null);
    setStatusMsg(null);
    try {
      const res = await apiRequest<{ message: string }>("/contact", {
        method: "POST",
        body: JSON.stringify({ name, email, topic, message }),
      });
      setStatusMsg(res.message);
      setName("");
      setEmail("");
      setMessage("");
    } catch (err: any) {
      setErrorMsg(err.message || "Unable to send inquiry.");
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <PublicLayout>
      <div className="mx-auto max-w-3xl px-4 py-12 space-y-6">
        <div className="pastel-card p-8 space-y-6">
          <div className="flex items-center gap-3">
            <div className="h-10 w-10 rounded-2xl bg-[#E5EFFB] flex items-center justify-center text-[#182B55]">
              <Mail className="h-5 w-5" />
            </div>
            <div>
              <h1 className="text-2xl font-bold text-[#182B55]">{cfg.contact_title || "Contact MindSpace Support"}</h1>
              <p className="text-xs text-[#454B59]">
                {cfg.contact_description || "Campus onboarding, accessibility questions, or technical help"}
              </p>
            </div>
          </div>
          <div className="rounded-2xl bg-[#E5EFFB]/45 p-4 flex flex-wrap gap-4 text-xs font-semibold text-[#182B55]">
            <a href={`mailto:${cfg.contact_email || "work64994@gmail.com"}`} className="inline-flex items-center gap-1.5 hover:underline">
              <Mail className="h-4 w-4 text-[#6D569C]" /> {cfg.contact_email || "work64994@gmail.com"}
            </a>
            <a href={`tel:${(cfg.contact_phone || "+91 7262039577").replace(/\s+/g, "")}`} className="inline-flex items-center gap-1.5 hover:underline">
              <PhoneCall className="h-4 w-4 text-[#5E8C61]" /> {cfg.contact_phone || "+91 7262039577"}
            </a>
          </div>
          {statusMsg && <div className="rounded-2xl bg-[#E4F1E5] p-4 text-sm text-[#182B55]">{statusMsg}</div>}
          {errorMsg && <div className="rounded-2xl bg-[#F8E5EF] p-4 text-sm text-[#182B55]">{errorMsg}</div>}
          <form onSubmit={onSubmit} className="space-y-4">
            <div className="grid sm:grid-cols-2 gap-4">
              <div>
                <label className="block text-xs font-semibold mb-1">Full Name</label>
                <input required value={name} onChange={(e) => setName(e.target.value)} className="w-full rounded-2xl border border-[#E7E9EF] px-4 py-2.5 text-sm" />
              </div>
              <div>
                <label className="block text-xs font-semibold mb-1">Email Address</label>
                <input required type="email" value={email} onChange={(e) => setEmail(e.target.value)} className="w-full rounded-2xl border border-[#E7E9EF] px-4 py-2.5 text-sm" />
              </div>
            </div>
            <div>
              <label className="block text-xs font-semibold mb-1">Topic</label>
              <select value={topic} onChange={(e) => setTopic(e.target.value)} className="w-full rounded-2xl border border-[#E7E9EF] px-4 py-2.5 text-sm bg-white">
                <option>General Question</option>
                <option>Campus / Organization Onboarding</option>
                <option>Privacy & Data Rights</option>
                <option>Technical Support</option>
              </select>
            </div>
            <div>
              <label className="block text-xs font-semibold mb-1">Message</label>
              <textarea required rows={4} minLength={10} value={message} onChange={(e) => setMessage(e.target.value)} className="w-full rounded-2xl border border-[#E7E9EF] px-4 py-2.5 text-sm" />
            </div>
            <button type="submit" disabled={submitting} className="btn-primary">
              {submitting ? "Sending..." : "Send Message"}
            </button>
          </form>
        </div>
      </div>
    </PublicLayout>
  );
}

export function PrivacyPolicyPage() {
  return (
    <PublicLayout>
      <div className="mx-auto max-w-4xl px-4 py-12">
        <div className="pastel-card p-8 space-y-5">
          <div className="flex items-center gap-2 text-[#182B55]">
            <ShieldCheck className="h-6 w-6" />
            <h1 className="text-3xl font-extrabold">Privacy Policy</h1>
          </div>
          <p className="text-sm text-[#454B59] leading-relaxed">
            MindSpace treats emotional check-ins, daily reflections, and CALMI dialogues as private by default. Sensitive text notes and chat content are encrypted at rest and segregated from institutional identity directories.
          </p>
          <ul className="list-disc pl-5 text-sm text-[#454B59] space-y-2">
            <li>Organization Administrators and Professors cannot view individual student check-in answers, safety selections, or chatbot transcripts.</li>
            <li>Institutional dashboards enforce minimum cohort aggregation thresholds (k &ge; 5) so small groups are suppressed rather than risking re-identification.</li>
            <li>Wellbeing information is never used for academic grading, attendance penalties, disciplinary decisions, or employment screening.</li>
            <li>You may export your personal JSON record or permanently delete/anonymize your account anytime from Profile Settings.</li>
          </ul>
        </div>
      </div>
    </PublicLayout>
  );
}

export function TermsPage() {
  return (
    <PublicLayout>
      <div className="mx-auto max-w-4xl px-4 py-12">
        <div className="pastel-card p-8 space-y-5">
          <h1 className="text-3xl font-extrabold text-[#182B55]">Terms & Conditions</h1>
          <p className="text-sm text-[#454B59] leading-relaxed">
            MINDSPACE is a student mental wellbeing support, educational resource, peer connection, and counseling scheduling platform. It does not provide medical diagnoses, prescriptions, or emergency dispatch.
          </p>
          <ul className="list-disc pl-5 text-sm text-[#454B59] space-y-2">
            <li>PHQ-9-informed and GAD-7-informed scenario check-ins are supportive reflections, not clinical diagnostic tests.</li>
            <li>If you are experiencing an urgent safety concern, please contact campus counseling, Tele-MANAS (14416), KIRAN (1800-599-0019), or local emergency services (112 / 988) immediately.</li>
            <li>MINDMATES community members agree to uphold empathetic, respectful dialogue and refrain from sharing harmful instructions or personally identifying information.</li>
          </ul>
        </div>
      </div>
    </PublicLayout>
  );
}
