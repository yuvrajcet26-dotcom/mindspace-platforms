import React, { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { CheckCircle2, Mic, MicOff, Plus, Send, ShieldAlert } from "lucide-react";
import { apiRequest } from "../../api/client";
import { AppShell } from "../../components/Layout";
import { useLanguage } from "../../context/LanguageContext";

const INITIAL_PROMPTS_EN = [
  "I have upcoming exams and need a calm plan",
  "I'm struggling to sleep on time",
  "I feel overwhelmed with assignments",
  "Connect me with a counselor or doctor",
];

const INITIAL_PROMPTS_HI = [
  "मेरी परीक्षा आने वाली है और मुझे तनाव हो रहा है",
  "मुझे समय पर नींद आने में कठिनाई हो रही है",
  "पढ़ाई और असाइनमेंट का बहुत दबाव लग रहा है",
  "मुझे काउंसलर या डॉक्टर से बात करनी है",
];

export function CalmiPage() {
  const { language, setLanguage } = useLanguage();
  const [conversations, setConversations] = useState<any[]>([]);
  const [activeConvoId, setActiveConvoId] = useState<string | null>(null);
  const [messages, setMessages] = useState<any[]>([]);
  const [input, setInput] = useState("");
  const [sending, setSending] = useState(false);
  const [listening, setListening] = useState(false);
  const [statusInfo, setStatusInfo] = useState<any>(null);

  const loadConversations = () => {
    apiRequest<any[]>("/calmi/conversations").then(setConversations).catch(() => {});
  };

  useEffect(() => {
    loadConversations();
    apiRequest("/calmi/status").then(setStatusInfo).catch(() => {});
  }, []);

  const openConversation = async (id: string) => {
    setActiveConvoId(id);
    const msgs = await apiRequest<any[]>(`/calmi/conversations/${id}/messages`);
    setMessages(msgs);
  };

  const startNew = () => {
    setActiveConvoId(null);
    setMessages([]);
  };

  const startVoice = () => {
    const SpeechRec = (window as any).SpeechRecognition || (window as any).webkitSpeechRecognition;
    if (!SpeechRec) return;
    const rec = new SpeechRec();
    rec.lang = language === "hi" ? "hi-IN" : "en-US";
    rec.onstart = () => setListening(true);
    rec.onend = () => setListening(false);
    rec.onresult = (event: any) => {
      const transcript = event.results[0][0].transcript;
      setInput((prev) => `${prev} ${transcript}`.trim());
    };
    rec.start();
  };

  const sendText = async (text: string) => {
    if (!text.trim() || sending) return;
    setMessages((prev) => [...prev, { id: `tmp-${Date.now()}`, sender: "user", content: text }]);
    setSending(true);
    try {
      const res = await apiRequest<any>("/calmi/message", {
        method: "POST",
        body: JSON.stringify({
          conversation_id: activeConvoId,
          message: text,
          language,
          context_source: "calmi_page",
        }),
      });
      if (!activeConvoId) setActiveConvoId(res.conversation_id);
      setMessages((prev) => [
        ...prev,
        {
          id: res.calmi_message_id,
          sender: "calmi",
          content: res.reply,
          step_by_step_plan: res.step_by_step_plan,
          emotion_label: res.emotion_label,
          suggested_actions: res.suggested_actions,
          quick_replies: res.quick_replies,
          safety_alert: res.safety_alert,
        },
      ]);
      loadConversations();
    } finally {
      setSending(false);
    }
  };

  const send = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!input.trim()) return;
    const t = input.trim();
    setInput("");
    await sendText(t);
  };

  const starterChips = language === "hi" ? INITIAL_PROMPTS_HI : INITIAL_PROMPTS_EN;

  return (
    <AppShell title="CALMI — Guided AI Wellbeing Companion">
      <div className="grid lg:grid-cols-12 gap-6">
        <div className="lg:col-span-4 pastel-card p-5 space-y-4">
          <div className="flex items-center justify-between">
            <h2 className="font-bold text-base text-[#182B55]">Conversations</h2>
            <button type="button" onClick={startNew} className="btn-primary py-1.5 px-3 text-xs">
              <Plus className="h-3.5 w-3.5" /> New Chat
            </button>
          </div>
          <div className="rounded-2xl bg-[#E8E0F5]/50 p-3 text-[11px] text-[#182B55] space-y-1">
            <div className="font-bold">AI Support Transparency</div>
            <div>CALMI is an AI wellbeing guide (backend: {statusInfo?.provider || "rule_based_nlp"}), never a human doctor or clinical diagnosis.</div>
          </div>
          <div className="space-y-2 max-h-96 overflow-y-auto">
            {conversations.map((c) => (
              <button
                key={c.id}
                type="button"
                onClick={() => openConversation(c.id)}
                className={`w-full text-left rounded-2xl p-3 border text-xs transition ${
                  activeConvoId === c.id ? "bg-[#E5EFFB] border-[#182B55]" : "bg-white border-[#E7E9EF] hover:bg-[#FAFBFD]"
                }`}
              >
                <div className="font-bold text-[#182B55] truncate">{c.title}</div>
                <div className="text-[#454B59] mt-0.5 capitalize">Emotion: {c.latest_emotion} • {c.language.toUpperCase()}</div>
              </button>
            ))}
          </div>
        </div>

        <div className="lg:col-span-8 pastel-card p-5 sm:p-6 flex flex-col h-[38rem]">
          <div className="flex flex-wrap items-center justify-between gap-3 pb-4 border-b border-[#E7E9EF]">
            <div className="flex items-center gap-3">
              <div className="h-11 w-11 rounded-2xl overflow-hidden border border-[#E7E9EF] bg-[#E8E0F5]/60 ms-robot-float shrink-0">
                <img src="/assets/robots/calmi-landing.png" alt="CALMI Robot" className="h-full w-full object-cover" />
              </div>
              <div>
                <div className="font-bold text-[#182B55]">CALMI Guided Support</div>
                <div className="text-xs text-[#454B59]">Multiple actionable options for remedies, check-ins, peers & counselors</div>
              </div>
            </div>
            <div className="flex items-center gap-2">
              <button type="button" onClick={() => setLanguage(language === "en" ? "hi" : "en")} className="btn-secondary py-1.5 px-3 text-xs">
                {language === "en" ? "Switch to हिन्दी" : "Switch to English"}
              </button>
              <Link to="/booking" className="btn-secondary py-1.5 px-3 text-xs">Talk to Human Counselor</Link>
            </div>
          </div>

          <div className="flex-1 overflow-y-auto py-4 space-y-3">
            {messages.length === 0 && (
              <div className="rounded-3xl bg-[#E5EFFB]/60 p-5 text-sm text-[#182B55] space-y-4">
                <div>
                  <div className="font-bold text-base">
                    {language === "hi" ? "नमस्ते! मैं CALMI हूँ — आज मैं आपकी कैसे मदद करूँ?" : "Hi! I'm CALMI — choose what you need help with today:"}
                  </div>
                  <p className="text-xs text-[#454B59] mt-1">
                    Pick a prompt below or jump directly to one of our guided pathways:
                  </p>
                </div>
                <div className="flex flex-wrap gap-2">
                  {starterChips.map((chip) => (
                    <button
                      key={chip}
                      type="button"
                      onClick={() => sendText(chip)}
                      className="rounded-2xl bg-white border border-[#E7E9EF] px-3 py-2 text-xs font-semibold text-[#182B55] hover:bg-[#E8E0F5]"
                    >
                      {chip}
                    </button>
                  ))}
                </div>
                <div className="flex flex-wrap gap-2 pt-2 border-t border-[#E7E9EF]">
                  <Link to="/resources" className="btn-primary py-2 px-3.5 text-xs">Visual & Sound Remedies</Link>
                  <Link to="/assessments" className="btn-secondary py-2 px-3.5 text-xs">3-Session Check-in</Link>
                  <Link to="/dashboard" className="btn-secondary py-2 px-3.5 text-xs">My 100% Wellbeing</Link>
                  <Link to="/booking" className="btn-secondary py-2 px-3.5 text-xs">Book Counselor / Doctor</Link>
                  <Link to="/community" className="btn-secondary py-2 px-3.5 text-xs">MINDMATES & Chat</Link>
                </div>
              </div>
            )}

            {messages.map((m) => (
              <div key={m.id} className={`space-y-1.5 ${m.sender === "user" ? "text-right" : "text-left"}`}>
                <div
                  className={`inline-block rounded-2xl px-4 py-3 text-sm max-w-[88%] text-left leading-relaxed space-y-2.5 ${
                    m.sender === "user"
                      ? "bg-[#182B55] text-white"
                      : m.safety_alert
                      ? "bg-[#F8E5EF] border border-[#B8A4D9] text-[#182B55]"
                      : "bg-[#E5EFFB]/70 text-[#182B55]"
                  }`}
                >
                  {m.safety_alert && (
                    <div className="flex items-center gap-1.5 font-bold text-xs">
                      <ShieldAlert className="h-4 w-4" /> Immediate Human Support Recommended
                    </div>
                  )}
                  <div>{m.content}</div>

                  {m.step_by_step_plan?.length > 0 && (
                    <div className="rounded-2xl bg-white/90 p-3 text-xs space-y-1 border border-[#E7E9EF]">
                      <div className="font-bold text-[#182B55] flex items-center gap-1.5">
                        <CheckCircle2 className="h-4 w-4 text-[#166534]" /> Recommended Step-by-Step Plan:
                      </div>
                      {m.step_by_step_plan.map((step: string) => (
                        <div key={step} className="text-[#454B59]">{step}</div>
                      ))}
                    </div>
                  )}

                  {m.sender === "calmi" && (
                    <div className="flex flex-wrap gap-1.5 pt-1">
                      {(m.suggested_actions || []).map((a: any) => (
                        <Link
                          key={a.label}
                          to={a.url}
                          className="rounded-xl bg-white border border-[#E7E9EF] px-3 py-1 text-[11px] font-bold text-[#182B55] hover:bg-[#E8E0F5]"
                        >
                          {a.label} →
                        </Link>
                      ))}
                    </div>
                  )}

                  {m.quick_replies?.length > 0 && (
                    <div className="flex flex-wrap gap-1.5 pt-1 border-t border-[#E7E9EF]">
                      {m.quick_replies.map((qr: string) => (
                        <button
                          key={qr}
                          type="button"
                          onClick={() => sendText(qr)}
                          className="rounded-full bg-[#E8E0F5] px-2.5 py-0.5 text-[11px] font-semibold text-[#182B55] hover:bg-[#B8A4D9]/50"
                        >
                          {qr}
                        </button>
                      ))}
                    </div>
                  )}
                </div>
              </div>
            ))}
          </div>

          <form onSubmit={send} className="pt-3 border-t border-[#E7E9EF] flex gap-2">
            <button
              type="button"
              onClick={startVoice}
              title="Voice Input (Browser Speech API)"
              className={`btn-secondary px-3 py-2.5 ${listening ? "bg-[#F8E5EF]" : ""}`}
            >
              {listening ? <MicOff className="h-4 w-4" /> : <Mic className="h-4 w-4" />}
            </button>
            <input
              value={input}
              onChange={(e) => setInput(e.target.value)}
              placeholder={language === "hi" ? "यहाँ लिखें..." : "Share what's on your mind..."}
              className="flex-1 rounded-2xl border border-[#E7E9EF] px-4 py-2.5 text-sm"
            />
            <button type="submit" disabled={sending} className="btn-primary px-5">
              <Send className="h-4 w-4" />
            </button>
          </form>
        </div>
      </div>
    </AppShell>
  );
}
