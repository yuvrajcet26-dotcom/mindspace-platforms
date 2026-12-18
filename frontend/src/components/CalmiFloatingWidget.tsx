import React, { useState } from "react";
import { Link } from "react-router-dom";
import { CheckCircle2, MessageCircle, Send, ShieldAlert, X } from "lucide-react";
import { apiRequest } from "../api/client";
import { useAuth } from "../context/AuthContext";
import { useLanguage } from "../context/LanguageContext";

interface BotMsg {
  sender: "user" | "calmi";
  text: string;
  steps?: string[];
  actions?: Array<{ label: string; url: string }>;
  quickReplies?: string[];
  safety?: boolean;
}

export function CalmiFloatingWidget() {
  const { user } = useAuth();
  const { language, setLanguage } = useLanguage();
  const [open, setOpen] = useState(false);
  const [input, setInput] = useState("");
  const [loading, setLoading] = useState(false);
  const [convoId, setConvoId] = useState<string | null>(null);
  const [messages, setMessages] = useState<BotMsg[]>([
    {
      sender: "calmi",
      text:
        language === "hi"
          ? "नमस्ते! मैं CALMI हूँ, आपका MindSpace वेलबीइंग साथी। नीचे दिए विकल्प चुनें या अपनी बात लिखें:"
          : "Hi! I am CALMI, your MindSpace guide. Tell me how you feel or choose one of these helpful paths:",
      steps: [
        "1. Try a Visual & Nature Sound Remedy to reset your mood & log calmness %.",
        "2. Check your 100% Wellbeing Score or complete a 3-Session Check-in.",
        "3. Book a Google Meet or urgent 5-minute consultation with a Counselor or Doctor.",
      ],
      actions: [
        { label: "Visual & Sound Remedies", url: "/resources" },
        { label: "My Wellbeing Score", url: "/dashboard" },
        { label: "Start 3-Session Check-in", url: "/assessments" },
        { label: "Talk to Counselor / Doctor", url: "/booking" },
        { label: "MINDMATES Group Chat", url: "/community" },
      ],
      quickReplies: [
        "Guide me step-by-step for exam stress",
        "Open nature sound remedy for sleep",
        "I want to talk to a counselor",
      ],
    },
  ]);

  const submitText = async (text: string) => {
    if (!text.trim() || loading) return;
    setMessages((prev) => [...prev, { sender: "user", text }]);
    setLoading(true);
    try {
      const res = user
        ? await apiRequest<any>("/calmi/message", {
            method: "POST",
            body: JSON.stringify({
              conversation_id: convoId,
              message: text,
              language,
              context_source: "floating_widget",
            }),
          })
        : await apiRequest<any>("/calmi/preview", {
            method: "POST",
            body: JSON.stringify({ message: text, language }),
          });
      if (res.conversation_id) setConvoId(res.conversation_id);
      setMessages((prev) => [
        ...prev,
        {
          sender: "calmi",
          text: res.reply,
          steps: res.step_by_step_plan,
          actions: res.suggested_actions,
          quickReplies: res.quick_replies,
          safety: res.safety_alert,
        },
      ]);
    } catch {
      setMessages((prev) => [
        ...prev,
        {
          sender: "calmi",
          text: "I'm here with you. Choose one of the options below to continue at your pace:",
          actions: [
            { label: "Visual & Sound Remedies", url: "/resources" },
            { label: "Start Check-in", url: "/assessments" },
            { label: "Talk to Counselor", url: "/booking" },
          ],
        },
      ]);
    } finally {
      setLoading(false);
    }
  };

  const handleForm = async (e: React.FormEvent) => {
    e.preventDefault();
    const t = input.trim();
    if (!t) return;
    setInput("");
    await submitText(t);
  };

  return (
    <div className="fixed bottom-5 right-5 z-50">
      {!open ? (
        <button
          type="button"
          onClick={() => setOpen(true)}
          className="group flex items-center gap-2.5 rounded-full bg-white border border-[#E7E9EF] pl-1.5 pr-4 py-1.5 shadow-lg hover:shadow-xl hover:border-[#B8A4D9] transition-all"
        >
          <div className="h-10 w-10 rounded-full overflow-hidden border border-[#E8E0F5] bg-[#E8E0F5]/60 ms-robot-float">
            <img src="/assets/robots/calmi-landing.png" alt="CALMI Robot" className="h-full w-full object-cover" />
          </div>
          <MessageCircle className="h-4 w-4 text-[#182B55]" />
          <span className="text-sm font-bold text-[#182B55]">Ask CALMI</span>
        </button>
      ) : (
        <div className="w-[350px] sm:w-[400px] rounded-3xl border border-[#E7E9EF] bg-white shadow-2xl overflow-hidden flex flex-col">
          <div className="bg-gradient-to-r from-[#E8E0F5] via-[#F8E5EF] to-[#E5EFFB] border-b border-[#E7E9EF] px-4 py-3 flex items-center justify-between gap-2">
            <div className="flex items-center gap-2.5">
              <div className="h-9 w-9 rounded-full overflow-hidden border-2 border-white bg-white shadow-sm shrink-0">
                <img src="/assets/robots/calmi-calm.png" alt="CALMI Assistant" className="h-full w-full object-cover" />
              </div>
              <div>
                <div className="text-sm font-bold text-[#182B55] leading-tight">CALMI Guided Companion</div>
                <div className="text-[11px] text-[#454B59]">Step-by-step wellbeing guide • Non-diagnostic</div>
              </div>
            </div>
            <div className="flex items-center gap-1.5">
              <button
                type="button"
                onClick={() => setLanguage(language === "en" ? "hi" : "en")}
                className="rounded-xl bg-white/80 px-2 py-1 text-[10px] font-bold text-[#182B55] hover:bg-white"
              >
                {language === "en" ? "हिं" : "EN"}
              </button>
              <button
                type="button"
                onClick={() => setOpen(false)}
                className="p-1.5 rounded-xl hover:bg-white/70 text-[#182B55]"
                aria-label="Close CALMI"
              >
                <X className="h-4 w-4" />
              </button>
            </div>
          </div>

          <div className="p-3.5 space-y-3 h-80 overflow-y-auto bg-[#FFFDF9] text-sm">
            {messages.map((m, idx) => (
              <div
                key={idx}
                className={`p-3 rounded-2xl max-w-[92%] text-xs leading-relaxed space-y-2 ${
                  m.sender === "user"
                    ? "ml-auto bg-[#182B55] text-white"
                    : m.safety
                    ? "bg-[#F8E5EF] border border-[#B8A4D9] text-[#182B55]"
                    : "bg-[#E8E0F5]/65 border border-[#E7E9EF] text-[#182B55]"
                }`}
              >
                {m.safety && (
                  <div className="flex items-center gap-1 font-bold text-[11px]">
                    <ShieldAlert className="h-3.5 w-3.5" /> Immediate Human Support
                  </div>
                )}
                <div>{m.text}</div>

                {m.steps && m.steps.length > 0 && (
                  <div className="rounded-xl bg-white/85 p-2.5 space-y-1 text-[11px] text-[#182B55]">
                    <div className="font-bold flex items-center gap-1">
                      <CheckCircle2 className="h-3.5 w-3.5 text-[#166534]" /> Guided Steps For You:
                    </div>
                    {m.steps.map((s) => (
                      <div key={s}>{s}</div>
                    ))}
                  </div>
                )}

                {m.actions && m.actions.length > 0 && (
                  <div className="flex flex-wrap gap-1.5 pt-0.5">
                    {m.actions.map((a) => (
                      <Link
                        key={a.label}
                        to={a.url}
                        onClick={() => setOpen(false)}
                        className="rounded-xl bg-white px-2.5 py-1 text-[10px] font-bold text-[#182B55] border border-[#E7E9EF] hover:bg-[#E5EFFB] shadow-2xs"
                      >
                        {a.label} →
                      </Link>
                    ))}
                  </div>
                )}

                {m.quickReplies && m.quickReplies.length > 0 && (
                  <div className="flex flex-wrap gap-1 pt-1 border-t border-[#E7E9EF]/60">
                    {m.quickReplies.map((qr) => (
                      <button
                        key={qr}
                        type="button"
                        onClick={() => submitText(qr)}
                        className="rounded-full bg-[#E5EFFB] px-2.5 py-0.5 text-[10px] font-semibold text-[#182B55] hover:bg-[#B8A4D9]/40 text-left"
                      >
                        {qr}
                      </button>
                    ))}
                  </div>
                )}
              </div>
            ))}
            {loading && (
              <div className="flex items-center gap-2 p-2.5 rounded-2xl bg-[#E8E0F5]/50 text-xs text-[#454B59] w-fit">
                <img src="/assets/robots/calmi-thinking.png" alt="Thinking" className="h-5 w-5 rounded-full ms-robot-thinking" />
                <span>CALMI is preparing your guide...</span>
              </div>
            )}
          </div>

          <form onSubmit={handleForm} className="p-2.5 border-t border-[#E7E9EF] bg-white flex gap-2">
            <input
              value={input}
              onChange={(e) => setInput(e.target.value)}
              placeholder={language === "hi" ? "CALMI से मार्गदर्शन मांगें..." : "Ask CALMI what to do next..."}
              className="flex-1 rounded-xl border border-[#E7E9EF] px-3 py-2 text-xs sm:text-sm focus:border-[#B8A4D9] focus:outline-none"
            />
            <button
              type="submit"
              disabled={loading}
              className="px-3 py-2 rounded-xl bg-[#182B55] text-white hover:bg-[#233D78] disabled:opacity-50"
              aria-label="Send message"
            >
              <Send className="h-4 w-4" />
            </button>
          </form>
        </div>
      )}
    </div>
  );
}
