import React, { useEffect, useRef, useState } from "react";
import {
  ArrowRight,
  Ban,
  BookOpen,
  CheckCircle2,
  ExternalLink,
  Film,
  Flag,
  HeartHandshake,
  Image as ImageIcon,
  MessageCircle,
  MessageSquare,
  Pause,
  PhoneCall,
  Play,
  RotateCcw,
  Send,
  ShieldCheck,
  Sparkles,
  ThumbsUp,
  Users,
  Volume2,
  VolumeX,
  Wind,
} from "lucide-react";
import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { apiRequest } from "../../api/client";
import { AppShell, PublicLayout } from "../../components/Layout";
import { useAuth } from "../../context/AuthContext";
import { useLanguage } from "../../context/LanguageContext";

type SoundPreset = "forest_rain" | "ocean_wave" | "focus_528" | "singing_bowl";

const REMEDY_OPTIONS: Array<{
  id: string;
  title: string;
  subtitle: string;
  preset: SoundPreset;
  visualBadge: string;
  bg: string;
  guidance: string;
}> = [
  {
    id: "res_box_breathing",
    title: "Ocean Waves & 4-4-4-4 Breathing",
    subtitle: "Gentle rising ocean sound synced with breathing orb",
    preset: "ocean_wave",
    visualBadge: "Sound + Breathing Visual",
    bg: "from-[#E5EFFB] to-[#E8E0F5]",
    guidance: "Follow the expanding orb: Inhale 4s, Hold 4s, Exhale 4s, Rest 4s.",
  },
  {
    id: "res_grounding_audio",
    title: "Nature Rain Sound & 432 Hz Calm",
    subtitle: "Soft forest rainfall soundscape to quiet racing thoughts",
    preset: "forest_rain",
    visualBadge: "Nature Sound Therapy",
    bg: "from-[#E4F1E5] to-[#E5EFFB]",
    guidance: "Listen softly for 1–3 minutes while relaxing your shoulders and jaw.",
  },
  {
    id: "res_pomodoro_balance",
    title: "528 Hz Calm Study Harmony",
    subtitle: "Smooth warm tone for steady reading & exam focus",
    preset: "focus_528",
    visualBadge: "Focus Audio Visual",
    bg: "from-[#FFF2CC] to-[#E8E0F5]",
    guidance: "Listen gently during a 25-minute calm reading sprint.",
  },
  {
    id: "res_desk_yoga",
    title: "Mindful Singing Bowl & Neck Release",
    subtitle: "Resonant mindfulness chime paired with seated stretch visuals",
    preset: "singing_bowl",
    visualBadge: "Visual Stretch + Chime",
    bg: "from-[#F8E5EF] to-[#E8E0F5]",
    guidance: "Roll shoulders back 5 times as the resonant bowl fades out slowly.",
  },
];

function SoundVisualRemedyStudio({
  onLogged,
}: {
  onLogged: () => void;
}) {
  const { user } = useAuth();
  const [activeRemedy, setActiveRemedy] = useState(REMEDY_OPTIONS[0]);
  const [playing, setPlaying] = useState(false);
  const [volume, setVolume] = useState(0.35);
  const [breathPhase, setBreathPhase] = useState(0);
  const [secondsLeft, setSecondsLeft] = useState(4);
  const [elapsedSec, setElapsedSec] = useState(0);

  // Reflection modal/panel after completing practice
  const [showReflect, setShowReflect] = useState(false);
  const [moodAfter, setMoodAfter] = useState("Peaceful & Light");
  const [reliefLevel, setReliefLevel] = useState("High Relief (Level 4)");
  const [calmnessPct, setCalmnessPct] = useState(82);
  const [savedBanner, setSavedBanner] = useState<string | null>(null);

  const audioCtxRef = useRef<AudioContext | null>(null);
  const gainRef = useRef<GainNode | null>(null);
  const nodesRef = useRef<Array<{ stop?: () => void; disconnect: () => void }>>([]);
  const chimeTimerRef = useRef<number | null>(null);

  const stopAudio = () => {
    if (chimeTimerRef.current) {
      window.clearInterval(chimeTimerRef.current);
      chimeTimerRef.current = null;
    }
    nodesRef.current.forEach((n) => {
      try {
        n.stop?.();
        n.disconnect();
      } catch {
        // ignore
      }
    });
    nodesRef.current = [];
    if (audioCtxRef.current) {
      audioCtxRef.current.close().catch(() => {});
      audioCtxRef.current = null;
    }
    setPlaying(false);
  };

  useEffect(() => {
    return () => stopAudio();
  }, []);

  useEffect(() => {
    if (gainRef.current) {
      gainRef.current.gain.value = volume * 0.35;
    }
  }, [volume]);

  useEffect(() => {
    if (!playing) return;
    const t = window.setInterval(() => {
      setElapsedSec((e) => e + 1);
      setSecondsLeft((prev) => {
        if (prev > 1) return prev - 1;
        setBreathPhase((p) => (p + 1) % 4);
        return 4;
      });
    }, 1000);
    return () => window.clearInterval(t);
  }, [playing]);

  const startSound = (preset: SoundPreset) => {
    stopAudio();
    const AudioCtx = window.AudioContext || (window as any).webkitAudioContext;
    if (!AudioCtx) return;
    const ctx = new AudioCtx();
    audioCtxRef.current = ctx;
    const master = ctx.createGain();
    master.gain.value = volume * 0.35;
    master.connect(ctx.destination);
    gainRef.current = master;

    const created: Array<{ stop?: () => void; disconnect: () => void }> = [];

    if (preset === "forest_rain" || preset === "ocean_wave") {
      // Synthesize soft filtered pink/brown noise soundscape
      const bufferSize = ctx.sampleRate * 3;
      const noiseBuf = ctx.createBuffer(1, bufferSize, ctx.sampleRate);
      const out = noiseBuf.getChannelData(0);
      let lastOut = 0.0;
      for (let i = 0; i < bufferSize; i++) {
        const white = Math.random() * 2 - 1;
        out[i] = (lastOut + 0.02 * white) / 1.02;
        lastOut = out[i];
        out[i] *= preset === "ocean_wave" ? 2.4 : 1.7;
      }
      const noise = ctx.createBufferSource();
      noise.buffer = noiseBuf;
      noise.loop = true;

      const filter = ctx.createBiquadFilter();
      filter.type = "lowpass";
      filter.frequency.value = preset === "ocean_wave" ? 520 : 950;

      // Gentle 432Hz warm harmonic underneath rain
      const osc = ctx.createOscillator();
      const oscGain = ctx.createGain();
      osc.type = "sine";
      osc.frequency.value = preset === "forest_rain" ? 216 : 174;
      oscGain.gain.value = 0.14;

      noise.connect(filter);
      filter.connect(master);
      osc.connect(oscGain);
      oscGain.connect(master);
      noise.start();
      osc.start();
      created.push(noise, filter, osc, oscGain);
    } else if (preset === "focus_528") {
      [264, 528, 396].forEach((freq, idx) => {
        const osc = ctx.createOscillator();
        const g = ctx.createGain();
        osc.type = "sine";
        osc.frequency.value = freq;
        g.gain.value = idx === 1 ? 0.12 : 0.08;
        osc.connect(g);
        g.connect(master);
        osc.start();
        created.push(osc, g);
      });
    } else {
      // Singing bowl chimes every 5s
      const ringBowl = () => {
        if (!audioCtxRef.current) return;
        const now = audioCtxRef.current.currentTime;
        [256, 512, 768].forEach((freq, idx) => {
          const osc = audioCtxRef.current!.createOscillator();
          const g = audioCtxRef.current!.createGain();
          osc.type = "sine";
          osc.frequency.value = freq;
          g.gain.setValueAtTime(0.001, now);
          g.gain.exponentialRampToValueAtTime(0.22 / (idx + 1), now + 0.08);
          g.gain.exponentialRampToValueAtTime(0.001, now + 4.2);
          osc.connect(g);
          g.connect(master);
          osc.start(now);
          osc.stop(now + 4.3);
        });
      };
      ringBowl();
      chimeTimerRef.current = window.setInterval(ringBowl, 4800);
    }

    nodesRef.current = created;
    setElapsedSec(0);
    setBreathPhase(0);
    setSecondsLeft(4);
    setPlaying(true);
    setShowReflect(false);
    setSavedBanner(null);
  };

  const completeAndOpenReflection = () => {
    stopAudio();
    setShowReflect(true);
  };

  const submitReflection = async (e: React.FormEvent) => {
    e.preventDefault();
    if (user) {
      await apiRequest(`/resources/${activeRemedy.id}/interact`, {
        method: "POST",
        body: JSON.stringify({
          interaction_type: "completed",
          duration_seconds: Math.max(30, elapsedSec),
          mood_feeling_after: moodAfter,
          energy_or_relief_level: reliefLevel,
          calmness_percentage: calmnessPct,
        }),
      }).catch(() => {});
      onLogged();
    }
    setShowReflect(false);
    setSavedBanner(
      `Now your mood feels nice! Calmness recorded at ${calmnessPct}% (${moodAfter} • ${reliefLevel}). Progress saved!`
    );
  };

  const phases = ["Inhale deeply", "Hold gently", "Exhale slowly", "Rest softly"];
  const orbScale = playing ? (breathPhase === 0 ? "scale-110" : breathPhase === 1 ? "scale-110" : "scale-95") : "scale-100";

  return (
    <div className="pastel-card p-6 bg-gradient-to-br from-[#FFFDF9] via-[#E5EFFB]/45 to-[#E8E0F5]/55 space-y-5">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div className="flex items-center gap-3">
          <img
            src="/assets/robots/calmi-calm.png"
            alt="CALMI Sound & Visual Remedy"
            className={`h-16 w-16 rounded-2xl object-cover border border-[#E7E9EF] bg-white shrink-0 ${playing ? "ms-robot-thinking" : "ms-robot-float"}`}
          />
          <div>
            <span className="rounded-full bg-[#E8E0F5] px-2.5 py-0.5 text-[11px] font-bold text-[#182B55]">
              Audio + Visual Remedy Studio
            </span>
            <h2 className="text-xl font-extrabold text-[#182B55] mt-1">Sound Therapy & Guided Visual Remedies</h2>
            <p className="text-xs text-[#454B59]">
              Choose a calming nature sound or tone below, follow the visual orb, then rate your calmness %!
            </p>
          </div>
        </div>
        <div className="flex items-center gap-2 text-xs text-[#182B55] bg-white px-3 py-2 rounded-2xl border border-[#E7E9EF]">
          <Volume2 className="h-4 w-4" />
          <span>Volume</span>
          <input
            type="range"
            min={0.05}
            max={1}
            step={0.05}
            value={volume}
            onChange={(e) => setVolume(Number(e.target.value))}
            className="w-20 accent-[#182B55]"
          />
        </div>
      </div>

      {/* Remedy Selection Cards */}
      <div className="grid sm:grid-cols-2 lg:grid-cols-4 gap-3">
        {REMEDY_OPTIONS.map((opt) => {
          const active = activeRemedy.id === opt.id;
          return (
            <button
              key={opt.id}
              type="button"
              onClick={() => {
                setActiveRemedy(opt);
                startSound(opt.preset);
              }}
              className={`text-left rounded-2xl p-4 border transition bg-gradient-to-br ${opt.bg} ${
                active ? "border-[#182B55] ring-2 ring-[#B8A4D9]" : "border-[#E7E9EF] hover:-translate-y-0.5"
              }`}
            >
              <span className="rounded-full bg-white/85 px-2 py-0.5 text-[10px] font-bold text-[#182B55]">
                {opt.visualBadge}
              </span>
              <div className="font-bold text-sm text-[#182B55] mt-2">{opt.title}</div>
              <div className="text-[11px] text-[#454B59] mt-1">{opt.subtitle}</div>
            </button>
          );
        })}
      </div>

      {/* Live Visual Breathing Orb & Soundwave Visualizer */}
      <div className="rounded-3xl bg-white border border-[#E7E9EF] p-6 grid md:grid-cols-12 gap-6 items-center">
        <div className="md:col-span-5 flex flex-col items-center justify-center py-2">
          <div
            className={`h-36 w-36 rounded-full bg-gradient-to-br from-[#E8E0F5] via-[#F8E5EF] to-[#E5EFFB] border-4 border-white shadow-soft flex flex-col items-center justify-center text-center transition-transform duration-1000 ${orbScale}`}
          >
            <Wind className="h-5 w-5 text-[#182B55] mb-1" />
            <div className="text-xs font-extrabold text-[#182B55] px-2">
              {playing ? phases[breathPhase] : "Tap Play"}
            </div>
            <div className="text-lg font-extrabold text-[#182B55]">
              {playing ? `${secondsLeft}s` : activeRemedy.visualBadge.split(" ")[0]}
            </div>
          </div>
          {/* Soundwave bars */}
          <div className="flex items-end gap-1.5 h-8 mt-3" aria-hidden="true">
            {[16, 28, 22, 32, 18, 26, 20, 30, 14].map((h, i) => (
              <span
                key={i}
                className={`w-1.5 rounded-full bg-[#B8A4D9] transition-all duration-300 ${
                  playing ? "animate-pulse" : "opacity-40"
                }`}
                style={{ height: playing ? `${h}px` : "8px" }}
              />
            ))}
          </div>
        </div>

        <div className="md:col-span-7 space-y-4">
          <div>
            <div className="text-xs font-bold text-[#6D569C]">ACTIVE REMEDY</div>
            <h3 className="text-xl font-extrabold text-[#182B55]">{activeRemedy.title}</h3>
            <p className="text-xs sm:text-sm text-[#454B59] mt-1">{activeRemedy.guidance}</p>
          </div>

          <div className="flex flex-wrap gap-3">
            {!playing ? (
              <button type="button" onClick={() => startSound(activeRemedy.preset)} className="btn-primary text-xs">
                <Play className="h-4 w-4" /> Play Sound & Visual
              </button>
            ) : (
              <button type="button" onClick={stopAudio} className="btn-secondary text-xs">
                <Pause className="h-4 w-4" /> Pause Sound ({elapsedSec}s)
              </button>
            )}
            <button type="button" onClick={completeAndOpenReflection} className="rounded-2xl bg-[#E4F1E5] px-4 py-2.5 text-xs font-bold text-[#182B55] hover:bg-[#cde6cf] inline-flex items-center gap-1.5">
              <CheckCircle2 className="h-4 w-4" /> Complete Hearing & Rate Mood
            </button>
          </div>

          {savedBanner && (
            <div className="rounded-2xl bg-[#E4F1E5] border border-[#9ED5A2] p-4 text-xs sm:text-sm font-semibold text-[#182B55] flex items-center gap-2">
              <Sparkles className="h-5 w-5 shrink-0" />
              <span>{savedBanner}</span>
            </div>
          )}
        </div>
      </div>

      {/* 2-Question Post-Practice Reflection + 0-100% Calmness Scroller */}
      {showReflect && (
        <form onSubmit={submitReflection} className="rounded-3xl bg-[#E8E0F5]/55 border border-[#B8A4D9] p-6 space-y-4">
          <h3 className="text-lg font-bold text-[#182B55]">Quick 2-Question Practice Reflection</h3>
          <div className="grid md:grid-cols-2 gap-4">
            <div className="space-y-2">
              <label className="block text-xs font-bold text-[#182B55]">
                1. How do you feel right now after completing this remedy?
              </label>
              <div className="flex flex-wrap gap-2">
                {["Peaceful & Light", "Calmer & Steady", "Slightly Better", "Still Tense"].map((opt) => (
                  <button
                    key={opt}
                    type="button"
                    onClick={() => setMoodAfter(opt)}
                    className={`rounded-xl px-3 py-1.5 text-xs font-semibold border ${
                      moodAfter === opt ? "bg-[#182B55] text-white border-[#182B55]" : "bg-white text-[#182B55] border-[#E7E9EF]"
                    }`}
                  >
                    {opt}
                  </button>
                ))}
              </div>
            </div>

            <div className="space-y-2">
              <label className="block text-xs font-bold text-[#182B55]">
                2. What is your relaxation / relief level?
              </label>
              <div className="flex flex-wrap gap-2">
                {["High Relief (Level 4)", "Good Relief (Level 3)", "Moderate Relief (Level 2)", "Low Relief (Level 1)"].map((opt) => (
                  <button
                    key={opt}
                    type="button"
                    onClick={() => setReliefLevel(opt)}
                    className={`rounded-xl px-3 py-1.5 text-xs font-semibold border ${
                      reliefLevel === opt ? "bg-[#182B55] text-white border-[#182B55]" : "bg-white text-[#182B55] border-[#E7E9EF]"
                    }`}
                  >
                    {opt}
                  </button>
                ))}
              </div>
            </div>
          </div>

          {/* Calmness Percentage Scroller */}
          <div className="rounded-2xl bg-white p-4 border border-[#E7E9EF] space-y-2">
            <div className="flex justify-between items-center text-xs sm:text-sm font-bold text-[#182B55]">
              <span>Rate Your Mood & Calmness Percentage Scroller</span>
              <span className="rounded-full bg-[#E4F1E5] px-3 py-0.5 text-sm font-extrabold">{calmnessPct}%</span>
            </div>
            <input
              type="range"
              min={0}
              max={100}
              value={calmnessPct}
              onChange={(e) => setCalmnessPct(Number(e.target.value))}
              className="w-full accent-[#182B55]"
            />
            <div className="flex justify-between text-[11px] text-[#454B59]">
              <span>0% Stressed</span>
              <span>50% Settling</span>
              <span>100% Very Calm & Nice</span>
            </div>
          </div>

          <button type="submit" className="btn-primary text-xs">
            Save My Mood & Mark Remedy Progress
          </button>
        </form>
      )}
    </div>
  );
}

function GuidedVideoVisualPlayer({
  resource,
  allResources,
  language,
  onSelectRelated,
  onCompleted,
}: {
  resource: any;
  allResources: any[];
  language: string;
  onSelectRelated: (r: any) => void;
  onCompleted: () => void;
}) {
  const steps: any[] = resource.visual_steps?.length
    ? resource.visual_steps
    : [
        {
          step: resource.category,
          caption: resource.summary,
          caption_hi: resource.summary_hi || resource.summary,
          duration_sec: 18,
          thumb_url: resource.image_url || "/assets/resources/resource_breathing.jpg",
        },
      ];
  const [stepIdx, setStepIdx] = useState(0);
  const [playerMode, setPlayerMode] = useState<"youtube" | "interactive">(resource.youtube_id ? "youtube" : "interactive");
  const [playing, setPlaying] = useState(true);
  const [muted, setMuted] = useState(true);
  const [voiceOn, setVoiceOn] = useState(false);
  const [progressSec, setProgressSec] = useState(0);
  const canvasRef = useRef<HTMLCanvasElement | null>(null);
  const imgRef = useRef<HTMLImageElement | null>(null);
  const audioRef = useRef<AudioContext | null>(null);

  const totalSec = steps.reduce((acc, s) => acc + (s.duration_sec || 15), 0);
  const currentStep = steps[stepIdx] || steps[0];

  useEffect(() => {
    setStepIdx(0);
    setProgressSec(0);
    setPlayerMode(resource.youtube_id ? "youtube" : "interactive");
    setPlaying(true);
  }, [resource.id, resource.youtube_id]);

  // Preload active scene image onto Image element for crisp 60fps canvas rendering
  useEffect(() => {
    const img = new window.Image();
    img.src = currentStep.thumb_url || resource.image_url || "/assets/resources/resource_breathing.jpg";
    img.onload = () => {
      imgRef.current = img;
    };
  }, [currentStep.thumb_url, resource.image_url]);

  // Ambient sound toggle
  useEffect(() => {
    if (!playing || muted) {
      if (audioRef.current) {
        audioRef.current.close().catch(() => {});
        audioRef.current = null;
      }
      return;
    }
    const Ctx = window.AudioContext || (window as any).webkitAudioContext;
    if (!Ctx) return;
    const ctx = new Ctx();
    audioRef.current = ctx;
    const gain = ctx.createGain();
    gain.gain.value = 0.04;
    gain.connect(ctx.destination);
    const osc = ctx.createOscillator();
    osc.type = "sine";
    osc.frequency.value = resource.sound_preset === "focus_528" ? 528 : resource.sound_preset === "singing_bowl" ? 256 : 216;
    osc.connect(gain);
    osc.start();
    return () => {
      try {
        osc.stop();
        ctx.close();
      } catch {
        // ignore
      }
      audioRef.current = null;
    };
  }, [playing, muted, resource.sound_preset]);

  // Optional spoken narration when step transitions
  useEffect(() => {
    if (!playing || !voiceOn || !("speechSynthesis" in window)) return;
    try {
      window.speechSynthesis.cancel();
      const text = language === "hi" ? currentStep.caption_hi || currentStep.caption : currentStep.caption;
      const utt = new SpeechSynthesisUtterance(text);
      utt.lang = language === "hi" ? "hi-IN" : "en-IN";
      utt.rate = 0.92;
      window.speechSynthesis.speak(utt);
    } catch {
      // ignore speech synthesis restrictions
    }
    return () => {
      try {
        window.speechSynthesis?.cancel();
      } catch {
        // ignore
      }
    };
  }, [stepIdx, playing, voiceOn, language, currentStep.caption, currentStep.caption_hi]);

  // Video timer advancing scenes smoothly
  useEffect(() => {
    if (!playing) return;
    const id = window.setInterval(() => {
      setProgressSec((prev) => {
        const next = prev + 1;
        if (next >= totalSec) {
          onCompleted();
          return 0;
        }
        let accum = 0;
        for (let i = 0; i < steps.length; i++) {
          accum += steps[i].duration_sec || 15;
          if (next < accum) {
            setStepIdx(i);
            break;
          }
        }
        return next;
      });
    }, 1000);
    return () => window.clearInterval(id);
  }, [playing, totalSec, steps.length]);

  // 60fps Animated Canvas Video Renderer (artwork motion + breathing/calm wave rings + subtitles)
  useEffect(() => {
    let raf = 0;
    const start = performance.now();
    const render = (now: number) => {
      const cvs = canvasRef.current;
      if (cvs) {
        const ctx = cvs.getContext("2d");
        if (ctx) {
          const w = cvs.width;
          const h = cvs.height;
          const t = playing ? (now - start) / 1000 : 0;
          ctx.clearRect(0, 0, w, h);

          // Soft pastel background gradient
          const grad = ctx.createLinearGradient(0, 0, w, h);
          grad.addColorStop(0, "#E5EFFB");
          grad.addColorStop(0.5, "#E8E0F5");
          grad.addColorStop(1, "#E4F1E5");
          ctx.fillStyle = grad;
          ctx.fillRect(0, 0, w, h);

          // Draw editorial illustration with gentle smooth Ken Burns zoom/pan
          if (imgRef.current) {
            const zoom = 1.04 + Math.sin(t * 0.45) * 0.035;
            const dw = w * zoom;
            const dh = h * zoom;
            const dx = (w - dw) / 2 + Math.cos(t * 0.35) * 8;
            const dy = (h - dh) / 2 + Math.sin(t * 0.25) * 6;
            ctx.save();
            ctx.globalAlpha = 0.9;
            ctx.drawImage(imgRef.current, dx, dy, dw, dh);
            ctx.restore();
          }

          // Luminous soothing breathing / ripple halo in bottom-right / center
          const pulse = 44 + Math.sin(t * 1.4) * 14;
          ctx.save();
          ctx.strokeStyle = "rgba(255, 255, 255, 0.78)";
          ctx.lineWidth = 4;
          ctx.beginPath();
          ctx.arc(w / 2, h * 0.46, pulse + 16, 0, Math.PI * 2);
          ctx.stroke();

          ctx.fillStyle = "rgba(24, 43, 85, 0.28)";
          ctx.beginPath();
          ctx.arc(w / 2, h * 0.46, pulse, 0, Math.PI * 2);
          ctx.fill();
          ctx.restore();

          // Dark translucent caption bar at bottom
          ctx.fillStyle = "rgba(24, 43, 85, 0.76)";
          ctx.fillRect(0, h - 68, w, 68);
          ctx.fillStyle = "#FFF2CC";
          ctx.font = "bold 13px sans-serif";
          ctx.fillText(`${currentStep.step.toUpperCase()}  •  ${resource.category}`, 18, h - 42);
          ctx.fillStyle = "#FFFFFF";
          ctx.font = "600 15px sans-serif";
          const cap = language === "hi" ? currentStep.caption_hi || currentStep.caption : currentStep.caption;
          ctx.fillText(cap.slice(0, 72), 18, h - 18);
        }
      }
      raf = requestAnimationFrame(render);
    };
    raf = requestAnimationFrame(render);
    return () => cancelAnimationFrame(raf);
  }, [playing, currentStep, language, resource.category]);

  const relatedResources = (resource.related_ids || [])
    .map((rid: string) => allResources.find((item) => item.id === rid))
    .filter(Boolean);

  return (
    <div id="visual-video-theater" className="pastel-card p-6 bg-white border-2 border-[#B8A4D9] space-y-5">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <span className="rounded-full bg-[#E8E0F5] px-2.5 py-0.5 text-[11px] font-bold text-[#182B55]">
            Interactive Video &amp; Visual Theater • {resource.category}
          </span>
          <h3 className="text-xl font-extrabold text-[#182B55] mt-1">
            {language === "hi" && resource.title_hi ? resource.title_hi : resource.title}
          </h3>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          {resource.youtube_id && (
            <div className="inline-flex rounded-xl border border-[#E7E9EF] bg-[#FAFBFD] p-0.5 text-xs">
              <button
                type="button"
                onClick={() => setPlayerMode("youtube")}
                className={`rounded-lg px-3 py-1.5 font-bold transition ${
                  playerMode === "youtube" ? "bg-[#182B55] text-white" : "text-[#454B59]"
                }`}
              >
                YouTube Demo Video
              </button>
              <button
                type="button"
                onClick={() => setPlayerMode("interactive")}
                className={`rounded-lg px-3 py-1.5 font-bold transition ${
                  playerMode === "interactive" ? "bg-[#182B55] text-white" : "text-[#454B59]"
                }`}
              >
                Interactive Canvas &amp; Audio
              </button>
            </div>
          )}
          {resource.youtube_url && (
            <a
              href={resource.youtube_url}
              target="_blank"
              rel="noreferrer"
              className="btn-secondary py-2 px-3 text-xs inline-flex items-center gap-1"
            >
              <ExternalLink className="h-3.5 w-3.5" /> Open on YouTube
            </a>
          )}
          {playerMode === "interactive" && (
            <>
              <button type="button" onClick={() => setPlaying(!playing)} className="btn-primary py-2 px-3.5 text-xs">
                {playing ? <Pause className="h-3.5 w-3.5" /> : <Play className="h-3.5 w-3.5" />}
                {playing ? "Pause Visual" : "Play Visual"}
              </button>
              <button
                type="button"
                onClick={() => {
                  setStepIdx(0);
                  setProgressSec(0);
                  setPlaying(true);
                }}
                className="btn-secondary py-2 px-3 text-xs"
              >
                <RotateCcw className="h-3.5 w-3.5" /> Restart
              </button>
              <button
                type="button"
                onClick={() => setMuted(!muted)}
                className={`rounded-xl px-3 py-2 text-xs font-bold border inline-flex items-center gap-1 ${
                  !muted ? "bg-[#E4F1E5] border-[#5E8C61] text-[#166534]" : "bg-[#FAFBFD] border-[#E7E9EF] text-[#454B59]"
                }`}
              >
                {muted ? <VolumeX className="h-3.5 w-3.5" /> : <Volume2 className="h-3.5 w-3.5" />}
                {muted ? "Sound Off" : "Ambient On"}
              </button>
              <button
                type="button"
                onClick={() => setVoiceOn(!voiceOn)}
                className={`rounded-xl px-3 py-2 text-xs font-bold border ${
                  voiceOn ? "bg-[#E5EFFB] border-[#182B55] text-[#182B55]" : "bg-[#FAFBFD] border-[#E7E9EF] text-[#454B59]"
                }`}
              >
                {voiceOn ? "Voice Narration: ON" : "Voice Guide: OFF"}
              </button>
            </>
          )}
        </div>
      </div>

      <div className="grid lg:grid-cols-12 gap-5 items-start">
        <div className="lg:col-span-7 space-y-3">
          {playerMode === "youtube" && resource.youtube_id ? (
            <div className="space-y-2">
              <div className="rounded-3xl overflow-hidden border border-[#E7E9EF] shadow-soft bg-[#182B55] aspect-video">
                <iframe
                  src={`https://www.youtube-nocookie.com/embed/${resource.youtube_id}?rel=0`}
                  title={resource.youtube_title || resource.title}
                  allow="accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture; web-share"
                  allowFullScreen
                  className="w-full h-full border-0"
                />
              </div>
              {resource.youtube_title && (
                <div className="text-xs font-semibold text-[#454B59] flex items-center justify-between gap-2">
                  <span>Demonstrating Video: {resource.youtube_title}</span>
                  <span className="text-[11px] text-[#6D569C]">Follow the numbered visual step pictures below</span>
                </div>
              )}
            </div>
          ) : (
            <>
              <div className="rounded-3xl overflow-hidden border border-[#E7E9EF] shadow-soft bg-[#E5EFFB]">
                <canvas ref={canvasRef} width={720} height={405} className="w-full h-auto block aspect-video" />
              </div>
              <div className="flex items-center gap-3 text-xs">
                <span className="font-mono font-bold text-[#182B55]">
                  {Math.floor(progressSec / 60)}:{String(progressSec % 60).padStart(2, "0")}
                </span>
                <input
                  type="range"
                  min={0}
                  max={totalSec}
                  value={progressSec}
                  onChange={(e) => setProgressSec(Number(e.target.value))}
                  className="flex-1 accent-[#182B55]"
                />
                <span className="font-mono text-[#454B59]">
                  {Math.floor(totalSec / 60)}:{String(totalSec % 60).padStart(2, "0")}
                </span>
              </div>
            </>
          )}
        </div>

        <div className="lg:col-span-5 space-y-3">
          <div className="text-xs font-bold text-[#182B55]">Active Visual Step Details ({steps.length} Steps)</div>
          <div className="rounded-2xl overflow-hidden border border-[#B8A4D9] bg-[#FAFBFD]">
            <img
              src={currentStep.thumb_url || resource.image_url || "/assets/resources/resource_breathing.jpg"}
              alt={currentStep.step}
              className="w-full h-44 object-contain bg-white p-2"
            />
            <div className="p-3 bg-[#E8E0F5]/45 space-y-1">
              <div className="font-bold text-xs text-[#182B55]">{currentStep.step}</div>
              <div className="text-xs text-[#454B59]">
                {language === "hi" ? currentStep.caption_hi || currentStep.caption : currentStep.caption}
              </div>
            </div>
          </div>
          <div className="rounded-2xl bg-[#FFFDF9] border border-[#E7E9EF] p-3 text-xs text-[#454B59] leading-relaxed">
            {resource.content_body}
          </div>
        </div>
      </div>

      {/* Full Step-by-Step Posture & Exercise Picture Cards */}
      <div className="space-y-2.5 pt-2 border-t border-[#E7E9EF]">
        <div className="text-xs font-bold text-[#182B55]">
          Step-by-Step Visual Pictures ({steps.length} Illustrated Steps — Click Any Step to Focus)
        </div>
        <div className="grid sm:grid-cols-2 lg:grid-cols-4 gap-3">
          {steps.map((st: any, idx: number) => (
            <button
              key={idx}
              type="button"
              onClick={() => setStepIdx(idx)}
              className={`rounded-2xl overflow-hidden border text-left transition flex flex-col ${
                idx === stepIdx
                  ? "border-[#182B55] ring-2 ring-[#B8A4D9] bg-[#E8E0F5]/35"
                  : "border-[#E7E9EF] bg-[#FAFBFD] hover:bg-white"
              }`}
            >
              <div className="bg-white p-2 border-b border-[#E7E9EF]">
                <img
                  src={st.thumb_url || resource.image_url || "/assets/resources/resource_breathing.jpg"}
                  alt={st.step}
                  className="w-full h-32 object-contain"
                />
              </div>
              <div className="p-3 space-y-1 flex-1">
                <div className="text-xs font-extrabold text-[#182B55]">{st.step}</div>
                <div className="text-[11px] text-[#454B59] leading-snug">
                  {language === "hi" ? st.caption_hi || st.caption : st.caption}
                </div>
              </div>
            </button>
          ))}
        </div>
      </div>

      {relatedResources.length > 0 && (
        <div className="pt-3 border-t border-[#E7E9EF] space-y-2">
          <div className="text-xs font-bold text-[#182B55]">Related Videos, Soundscapes &amp; Visual Remedies</div>
          <div className="grid sm:grid-cols-3 gap-3">
            {relatedResources.map((rel: any) => (
              <button
                key={rel.id}
                type="button"
                onClick={() => onSelectRelated(rel)}
                className="rounded-2xl bg-[#FAFBFD] hover:bg-[#E5EFFB]/50 border border-[#E7E9EF] p-2.5 flex items-center gap-3 text-left transition"
              >
                <img
                  src={rel.image_url || "/assets/resources/resource_breathing.jpg"}
                  alt={rel.title}
                  className="h-12 w-14 rounded-xl object-cover shrink-0 border border-[#E7E9EF]"
                />
                <div className="min-w-0 flex-1">
                  <div className="text-[10px] font-bold text-[#6D569C] uppercase">{rel.format_type} • {rel.category}</div>
                  <div className="text-xs font-bold text-[#182B55] truncate">{rel.title}</div>
                </div>
                <ArrowRight className="h-3.5 w-3.5 text-[#182B55] shrink-0" />
              </button>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}

export function ResourceHubPage() {
  const { user } = useAuth();
  const { language } = useLanguage();
  const [resources, setResources] = useState<any[]>([]);
  const [supportTeam, setSupportTeam] = useState<any[]>([]);
  const [progress, setProgress] = useState<any>(null);
  const [category, setCategory] = useState("All");
  const [formatFilter, setFormatFilter] = useState("All");
  const [activeVisualResource, setActiveVisualResource] = useState<any>(null);
  const [expandedId, setExpandedId] = useState<string | null>(null);
  const [crisis, setCrisis] = useState<any>(null);

  const loadProgress = () => {
    if (user) {
      apiRequest("/resources/progress/me").then(setProgress).catch(() => {});
    }
  };

  useEffect(() => {
    apiRequest<any[]>("/resources")
      .then((rows) => {
        setResources(rows || []);
        if (rows?.length) {
          const preferred = rows.find((r) => r.format_type === "video") || rows[0];
          setActiveVisualResource((prev: any) => prev || preferred);
        }
      })
      .catch(() => {});
    apiRequest<any[]>("/resources/support-directory").then(setSupportTeam).catch(() => {});
    apiRequest("/crisis-support").then(setCrisis).catch(() => {});
    loadProgress();
  }, [user]);

  const categories = ["All", "Breathing Exercises", "Yoga", "Mindfulness", "Sleep Hygiene", "Study-Life Balance", "Stress Management"];
  const formats = [
    { id: "All", label: "All Media" },
    { id: "video", label: "Videos" },
    { id: "audio", label: "Audio & Sound" },
    { id: "yoga", label: "Yoga Visuals" },
    { id: "breathing", label: "Breathing Visuals" },
    { id: "article", label: "Illustrated Guides" },
  ];
  const filtered = resources.filter((r) => {
    const catOk = category === "All" || r.category === category;
    const fmtOk = formatFilter === "All" || r.format_type === formatFilter;
    return catOk && fmtOk;
  });

  const openGuide = async (r: any) => {
    setExpandedId(r.id);
    setActiveVisualResource(r);
    if (user) {
      await apiRequest(`/resources/${r.id}/interact`, {
        method: "POST",
        body: JSON.stringify({ interaction_type: "viewed", duration_seconds: 120 }),
      }).catch(() => {});
    }
    const el = document.getElementById("visual-video-theater");
    el?.scrollIntoView({ behavior: "smooth", block: "start" });
  };

  const handleVideoCompleted = async () => {
    if (user && activeVisualResource) {
      await apiRequest(`/resources/${activeVisualResource.id}/interact`, {
        method: "POST",
        body: JSON.stringify({
          interaction_type: "completed",
          duration_seconds: 60,
          mood_feeling_after: "Refreshed & Steady",
          energy_or_relief_level: "Good Relief (Level 3)",
          calmness_percentage: 84,
        }),
      }).catch(() => {});
      loadProgress();
    }
  };

  const body = (
    <div className="space-y-8">
      <SoundVisualRemedyStudio onLogged={loadProgress} />

      {/* Per-Remedy Logged Progress Chart */}
      {user && progress?.by_remedy?.length > 0 && (
        <div className="pastel-card p-6 space-y-4">
          <div className="flex flex-wrap justify-between items-center gap-2">
            <div>
              <h3 className="font-bold text-lg text-[#182B55]">Your Marked Remedy Progress</h3>
              <p className="text-xs text-[#454B59]">Tracks sessions completed and latest calmness % for each remedy</p>
            </div>
          </div>
          <div className="grid lg:grid-cols-12 gap-6 items-center">
            <div className="lg:col-span-6 h-56">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={progress.by_remedy}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#E7E9EF" />
                  <XAxis dataKey="category" tick={{ fontSize: 10 }} />
                  <YAxis domain={[0, 100]} tick={{ fontSize: 11 }} />
                  <Tooltip />
                  <Bar dataKey="latest_calmness_pct" name="Calmness %" fill="#182B55" radius={[6, 6, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
            <div className="lg:col-span-6 space-y-2">
              {progress.by_remedy.map((item: any) => (
                <div key={item.resource_id} className="rounded-2xl bg-[#E4F1E5]/50 px-4 py-2.5 flex justify-between items-center text-xs">
                  <div>
                    <div className="font-bold text-[#182B55]">{item.title}</div>
                    <div className="text-[#454B59]">
                      Completed {item.sessions_completed}x • Mood: {item.latest_mood || "Refreshed"}
                    </div>
                  </div>
                  <span className="rounded-full bg-white px-3 py-1 font-extrabold text-[#182B55]">
                    {item.latest_calmness_pct ?? 80}% Calm
                  </span>
                </div>
              ))}
            </div>
          </div>
        </div>
      )}

      {/* Direct Call Directory for Counselors, Doctors & Desk Mentors */}
      <div id="support-directory" className="pastel-card p-6 space-y-4 bg-[#E5EFFB]/35">
        <div>
          <h2 className="text-xl font-bold text-[#182B55]">Call a Counselor, Doctor, or Campus Desk Mentor Directly</h2>
          <p className="text-xs text-[#454B59]">
            Tap <strong>Call Now</strong> to open your device's dial pad directly with our care specialists.
          </p>
        </div>
        <div className="grid sm:grid-cols-2 lg:grid-cols-4 gap-4">
          {supportTeam.map((s) => (
            <div key={s.id} className="rounded-2xl bg-white border border-[#E7E9EF] p-4 flex flex-col justify-between space-y-3">
              <div className="space-y-2">
                <div className="flex items-center gap-3">
                  <img src={s.photo_url} alt={s.full_name} className="h-12 w-12 rounded-2xl object-cover border border-[#E7E9EF] shrink-0" />
                  <div>
                    <span className="rounded-full bg-[#E8E0F5] px-2 py-0.5 text-[10px] font-bold uppercase text-[#182B55]">
                      {s.role_category.replace("_", " ")}
                    </span>
                    <div className="font-bold text-xs sm:text-sm text-[#182B55] mt-0.5 leading-tight">{s.full_name}</div>
                  </div>
                </div>
                <div className="text-[11px] text-[#454B59]">
                  <strong>{s.experience_years} yrs exp</strong> • {s.qualifications}
                </div>
                <div className="flex items-center justify-between text-[11px]">
                  <span
                    className={`rounded-full px-2 py-0.5 font-semibold ${
                      s.availability_status === "available" ? "bg-[#E4F1E5] text-[#166534]" : "bg-[#FFF2CC] text-[#92400E]"
                    }`}
                  >
                    {s.availability_status.replace("_", " ")}
                  </span>
                  <span className="font-mono font-bold text-[#182B55]">{s.phone_number}</span>
                </div>
              </div>
              <a
                href={`tel:${s.phone_number.replace(/\s+/g, "")}`}
                className="w-full btn-primary py-2 text-xs text-center"
              >
                <PhoneCall className="h-3.5 w-3.5" /> Call Now (Dial Pad)
              </a>
            </div>
          ))}
        </div>
      </div>

      {/* Active Visual & Video Player Theater + Illustrated Step Cards */}
      {activeVisualResource && (
        <GuidedVideoVisualPlayer
          resource={activeVisualResource}
          allResources={resources}
          language={language}
          onSelectRelated={(rel) => openGuide(rel)}
          onCompleted={handleVideoCompleted}
        />
      )}

      {/* Curated Visuals, Videos & Illustrated Guides */}
      <div className="space-y-4">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div className="flex flex-wrap gap-2">
            {categories.map((c) => (
              <button
                key={c}
                type="button"
                onClick={() => setCategory(c)}
                className={`px-3.5 py-2 rounded-2xl text-xs font-semibold transition ${
                  category === c ? "bg-[#182B55] text-white" : "bg-white border border-[#E7E9EF] text-[#182B55] hover:bg-[#E8E0F5]/50"
                }`}
              >
                {c}
              </button>
            ))}
          </div>
          <div className="flex flex-wrap gap-1.5">
            {formats.map((f) => (
              <button
                key={f.id}
                type="button"
                onClick={() => setFormatFilter(f.id)}
                className={`px-3 py-1.5 rounded-xl text-[11px] font-bold border transition ${
                  formatFilter === f.id ? "bg-[#E8E0F5] border-[#182B55] text-[#182B55]" : "bg-white border-[#E7E9EF] text-[#454B59]"
                }`}
              >
                {f.label}
              </button>
            ))}
          </div>
        </div>

        <div className="grid md:grid-cols-2 lg:grid-cols-3 gap-6">
          {filtered.map((r) => (
            <div key={r.id} className="pastel-card overflow-hidden flex flex-col justify-between bg-white">
              <div>
                <div className="relative h-44 w-full overflow-hidden bg-[#E5EFFB]">
                  <img
                    src={r.image_url || "/assets/resources/resource_breathing.jpg"}
                    alt={r.title}
                    className="h-full w-full object-cover transition-transform duration-500 hover:scale-105"
                  />
                  <div className="absolute top-3 left-3 flex items-center gap-1.5">
                    <span className="rounded-full bg-white/90 px-2.5 py-0.5 text-[10px] font-bold text-[#182B55]">
                      {r.category}
                    </span>
                    <span className="rounded-full bg-[#182B55]/85 px-2.5 py-0.5 text-[10px] font-bold text-white capitalize inline-flex items-center gap-1">
                      {r.format_type === "video" ? <Film className="h-3 w-3" /> : <ImageIcon className="h-3 w-3" />}
                      {r.format_type} • {r.duration_minutes}m
                    </span>
                  </div>
                </div>
                <div className="p-5 space-y-2">
                  <h2 className="font-bold text-base text-[#182B55]">
                    {language === "hi" && r.title_hi ? r.title_hi : r.title}
                  </h2>
                  <p className="text-xs text-[#454B59] leading-relaxed">
                    {language === "hi" && r.summary_hi ? r.summary_hi : r.summary}
                  </p>
                  {expandedId === r.id && (
                    <div className="rounded-2xl bg-[#FAFBFD] border border-[#E7E9EF] p-3 text-xs text-[#182B55] leading-relaxed">
                      {r.content_body}
                    </div>
                  )}
                </div>
              </div>
              <div className="px-5 pb-5">
                <button type="button" onClick={() => openGuide(r)} className="w-full btn-secondary py-2 text-xs justify-center">
                  {r.format_type === "video" ? <Play className="h-3.5 w-3.5" /> : <BookOpen className="h-3.5 w-3.5" />}
                  {activeVisualResource?.id === r.id ? "Playing in Theater Above" : "Open Video & Visual Guide"}
                </button>
              </div>
            </div>
          ))}
        </div>
      </div>

      {/* Crisis Support Section */}
      <div id="crisis-support" className="pastel-card p-6 bg-[#F8E5EF]/50 space-y-3">
        <div className="flex items-center gap-2 text-[#182B55]">
          <HeartHandshake className="h-5 w-5" />
          <h3 className="font-bold text-lg">24/7 Crisis & Immediate Human Support</h3>
        </div>
        <p className="text-xs text-[#454B59]">{crisis?.disclaimer}</p>
        <div className="grid sm:grid-cols-2 gap-3">
          {(crisis?.helplines || []).map((h: any) => (
            <a
              key={h.name}
              href={`tel:${h.phone.split(" ")[0]}`}
              className="rounded-2xl bg-white p-3.5 border border-[#E7E9EF] flex justify-between items-center gap-2 hover:bg-[#E5EFFB]/40"
            >
              <div className="text-xs">
                <div className="font-bold text-[#182B55]">{h.name}</div>
                <div className="text-[#454B59]">{h.languages}</div>
              </div>
              <div className="text-xs font-extrabold text-[#182B55] flex items-center gap-1 shrink-0">
                <PhoneCall className="h-3.5 w-3.5" /> {h.phone}
              </div>
            </a>
          ))}
        </div>
      </div>
    </div>
  );

  return user ? (
    <AppShell title="Visual Remedies, Sound Therapy & Care Directory">{body}</AppShell>
  ) : (
    <PublicLayout>
      <div className="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8 py-10">{body}</div>
    </PublicLayout>
  );
}

export function MindmatesCommunityPage() {
  const { user } = useAuth();
  const [activeTab, setActiveTab] = useState<"feed" | "group" | "direct">("feed");
  const [posts, setPosts] = useState<any[]>([]);
  const [reports, setReports] = useState<any[]>([]);
  const [category, setCategory] = useState("All");
  const [newPost, setNewPost] = useState({ category: "Exam & Study Balance", title: "", content: "" });
  const [commentInputs, setCommentInputs] = useState<Record<string, string>>({});
  const [notice, setNotice] = useState<string | null>(null);

  // Common Group Chat & 1-on-1 Direct Chat states
  const [groupMsgs, setGroupMsgs] = useState<any[]>([]);
  const [groupText, setGroupText] = useState("");
  const [contacts, setContacts] = useState<any[]>([]);
  const [activePeer, setActivePeer] = useState<any>(null);
  const [directMsgs, setDirectMsgs] = useState<any[]>([]);
  const [directText, setDirectText] = useState("");

  const isModerator = user?.role === "org_admin" || user?.role === "counselor" || user?.role === "hod";

  const loadPosts = () => {
    const q = category !== "All" ? `?category=${encodeURIComponent(category)}` : "";
    apiRequest<any[]>(`/community/posts${q}`).then(setPosts).catch(() => {});
    if (isModerator) {
      apiRequest<any[]>("/community/moderation/reports").then(setReports).catch(() => {});
    }
  };

  const loadChat = () => {
    apiRequest<any[]>("/institutional/chat/group").then(setGroupMsgs).catch(() => {});
    apiRequest<any[]>("/institutional/chat/contacts").then(setContacts).catch(() => {});
  };

  useEffect(() => {
    loadPosts();
    loadChat();
  }, [category]);

  useEffect(() => {
    if (!activePeer) return;
    apiRequest<any[]>(`/institutional/chat/direct/${activePeer.user_id}`).then(setDirectMsgs).catch(() => {});
  }, [activePeer]);

  const createPost = async (e: React.FormEvent) => {
    e.preventDefault();
    setNotice(null);
    try {
      await apiRequest("/community/posts", { method: "POST", body: JSON.stringify(newPost) });
      setNewPost({ category: "Exam & Study Balance", title: "", content: "" });
      setNotice(`Shared anonymously as ${user?.pseudonymous_handle}.`);
      loadPosts();
    } catch (err: any) {
      setNotice(err.message || "Could not post.");
    }
  };

  const sendGroup = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!groupText.trim()) return;
    await apiRequest("/institutional/chat/group", {
      method: "POST",
      body: JSON.stringify({ message: groupText.trim() }),
    });
    setGroupText("");
    loadChat();
  };

  const sendDirect = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!directText.trim() || !activePeer) return;
    await apiRequest(`/institutional/chat/direct/${activePeer.user_id}`, {
      method: "POST",
      body: JSON.stringify({ message: directText.trim() }),
    });
    setDirectText("");
    const msgs = await apiRequest<any[]>(`/institutional/chat/direct/${activePeer.user_id}`);
    setDirectMsgs(msgs);
  };

  return (
    <AppShell title="MINDMATES, Campus Group & 1-on-1 Care Chat">
      <div className="space-y-6">
        <div className="flex flex-wrap gap-2">
          <button
            type="button"
            onClick={() => setActiveTab("feed")}
            className={`px-4 py-2 rounded-2xl text-xs font-bold inline-flex items-center gap-1.5 ${
              activeTab === "feed" ? "bg-[#182B55] text-white" : "bg-white border border-[#E7E9EF] text-[#182B55]"
            }`}
          >
            <Sparkles className="h-3.5 w-3.5" /> MINDMATES Peer Feed
          </button>
          <button
            type="button"
            onClick={() => setActiveTab("group")}
            className={`px-4 py-2 rounded-2xl text-xs font-bold inline-flex items-center gap-1.5 ${
              activeTab === "group" ? "bg-[#182B55] text-white" : "bg-white border border-[#E7E9EF] text-[#182B55]"
            }`}
          >
            <Users className="h-3.5 w-3.5" /> Common Campus / Community Group Chat
          </button>
          <button
            type="button"
            onClick={() => setActiveTab("direct")}
            className={`px-4 py-2 rounded-2xl text-xs font-bold inline-flex items-center gap-1.5 ${
              activeTab === "direct" ? "bg-[#182B55] text-white" : "bg-white border border-[#E7E9EF] text-[#182B55]"
            }`}
          >
            <MessageCircle className="h-3.5 w-3.5" /> 1-on-1 Chat (Professors, Mentors, Counselors & Doctors)
          </button>
        </div>

        {activeTab === "feed" && (
          <div className="space-y-6">
            <div className="pastel-card p-5 bg-[#E8E0F5]/55 flex items-center gap-2.5 text-xs sm:text-sm text-[#182B55]">
              <ShieldCheck className="h-5 w-5 shrink-0" />
              <span>
                You post pseudonymously as <strong>{user?.pseudonymous_handle}</strong>. Be supportive, avoid personal identifiers, and report anything unsafe.
              </span>
            </div>

            {notice && <div className="rounded-2xl bg-[#E4F1E5] p-3.5 text-xs text-[#182B55]">{notice}</div>}

            <div className="grid lg:grid-cols-12 gap-6">
              <form onSubmit={createPost} className="lg:col-span-5 pastel-card p-6 space-y-3 h-fit">
                <h2 className="font-bold text-lg text-[#182B55]">Share a Supportive Thought</h2>
                <select value={newPost.category} onChange={(e) => setNewPost({ ...newPost, category: e.target.value })} className="w-full rounded-2xl border border-[#E7E9EF] bg-white px-3.5 py-2.5 text-sm">
                  <option>Exam & Study Balance</option>
                  <option>Sleep & Routine</option>
                  <option>Campus Life</option>
                  <option>Motivation & Wins</option>
                </select>
                <input required minLength={4} placeholder="Short headline..." value={newPost.title} onChange={(e) => setNewPost({ ...newPost, title: e.target.value })} className="w-full rounded-2xl border border-[#E7E9EF] px-3.5 py-2.5 text-sm" />
                <textarea required minLength={10} rows={4} placeholder="What helped you today?" value={newPost.content} onChange={(e) => setNewPost({ ...newPost, content: e.target.value })} className="w-full rounded-2xl border border-[#E7E9EF] px-3.5 py-2.5 text-sm" />
                <button type="submit" className="w-full btn-primary text-xs">Post as {user?.pseudonymous_handle}</button>

                {isModerator && reports.length > 0 && (
                  <div className="pt-4 border-t border-[#E7E9EF] space-y-2">
                    <h3 className="font-bold text-sm text-[#182B55]">Moderation Reports ({reports.length})</h3>
                    {reports.map((r) => (
                      <div key={r.id} className="rounded-xl bg-[#FFF2CC]/60 p-2.5 text-xs space-y-1">
                        <div className="font-bold">{r.post_title || "Reported item"} ({r.status})</div>
                        <div className="text-[#454B59]">{r.reason}</div>
                        {r.post_id && (
                          <div className="flex gap-2">
                            <button type="button" onClick={async () => { await apiRequest(`/community/moderation/posts/${r.post_id}`, { method: "PATCH", body: JSON.stringify({ action: "hide" }) }); loadPosts(); }} className="underline font-semibold">Hide</button>
                            <button type="button" onClick={async () => { await apiRequest(`/community/moderation/posts/${r.post_id}`, { method: "PATCH", body: JSON.stringify({ action: "restore" }) }); loadPosts(); }} className="underline">Restore</button>
                          </div>
                        )}
                      </div>
                    ))}
                  </div>
                )}
              </form>

              <div className="lg:col-span-7 space-y-4">
                <div className="flex flex-wrap gap-2">
                  {["All", "Exam & Study Balance", "Sleep & Routine", "Campus Life", "Motivation & Wins"].map((c) => (
                    <button
                      key={c}
                      type="button"
                      onClick={() => setCategory(c)}
                      className={`px-3 py-1.5 rounded-2xl text-xs font-semibold ${
                        category === c ? "bg-[#182B55] text-white" : "bg-white border border-[#E7E9EF] text-[#182B55]"
                      }`}
                    >
                      {c}
                    </button>
                  ))}
                </div>

                {posts.map((p) => (
                  <div key={p.id} className="pastel-card p-6 space-y-3">
                    <div className="flex justify-between items-center text-xs">
                      <span className="font-bold text-[#182B55]">{p.pseudonym}</span>
                      <span className="rounded-full bg-[#E5EFFB] px-2.5 py-0.5 font-semibold text-[#182B55]">{p.category}</span>
                    </div>
                    <h3 className="font-bold text-base text-[#182B55]">{p.title}</h3>
                    <p className="text-sm text-[#454B59] leading-relaxed">{p.content}</p>
                    <div className="flex flex-wrap items-center gap-3 pt-1 text-xs">
                      <button type="button" onClick={async () => { await apiRequest(`/community/posts/${p.id}/upvote`, { method: "POST" }); loadPosts(); }} className="inline-flex items-center gap-1 rounded-xl bg-[#E4F1E5]/70 px-3 py-1 font-semibold text-[#182B55]">
                        <ThumbsUp className="h-3.5 w-3.5" /> Helpful ({p.upvotes})
                      </button>
                      {!p.is_own_post && (
                        <>
                          <button type="button" onClick={async () => { await apiRequest("/community/reports", { method: "POST", body: JSON.stringify({ post_id: p.id, reason: "Peer flag" }) }); setNotice("Reported."); loadPosts(); }} className="inline-flex items-center gap-1 text-[#454B59]">
                            <Flag className="h-3.5 w-3.5" /> Report
                          </button>
                          <button type="button" onClick={async () => { await apiRequest("/community/block", { method: "POST", body: JSON.stringify({ post_id: p.id }) }); loadPosts(); }} className="inline-flex items-center gap-1 text-[#454B59]">
                            <Ban className="h-3.5 w-3.5" /> Block
                          </button>
                        </>
                      )}
                    </div>
                    <div className="pt-3 border-t border-[#E7E9EF] space-y-2">
                      {(p.comments || []).map((c: any) => (
                        <div key={c.id} className="rounded-2xl bg-[#FAFBFD] p-3 text-xs">
                          <span className="font-bold text-[#182B55] mr-1.5">{c.pseudonym}:</span>
                          <span className="text-[#454B59]">{c.content}</span>
                        </div>
                      ))}
                      <div className="flex gap-2">
                        <input
                          value={commentInputs[p.id] || ""}
                          onChange={(e) => setCommentInputs((prev) => ({ ...prev, [p.id]: e.target.value }))}
                          placeholder="Write a warm, supportive comment..."
                          className="flex-1 rounded-2xl border border-[#E7E9EF] px-3 py-1.5 text-xs"
                        />
                        <button
                          type="button"
                          onClick={async () => {
                            const txt = commentInputs[p.id]?.trim();
                            if (!txt) return;
                            await apiRequest(`/community/posts/${p.id}/comments`, { method: "POST", body: JSON.stringify({ content: txt }) });
                            setCommentInputs((prev) => ({ ...prev, [p.id]: "" }));
                            loadPosts();
                          }}
                          className="btn-secondary py-1.5 px-3 text-xs"
                        >
                          <MessageSquare className="h-3.5 w-3.5" /> Reply
                        </button>
                      </div>
                    </div>
                  </div>
                ))}
              </div>
            </div>
          </div>
        )}

        {activeTab === "group" && (
          <div className="pastel-card p-6 flex flex-col h-[32rem]">
            <div className="pb-3 border-b border-[#E7E9EF]">
              <h2 className="font-bold text-lg text-[#182B55]">Common Organization / Community Group Chat</h2>
              <p className="text-xs text-[#454B59]">Open space connecting students, professors, mentors, counselors, and doctors.</p>
            </div>
            <div className="flex-1 overflow-y-auto py-4 space-y-2.5">
              {groupMsgs.map((m) => (
                <div key={m.id} className={`rounded-2xl p-3 max-w-[80%] text-xs ${m.sender_user_id === user?.id ? "ml-auto bg-[#182B55] text-white" : "bg-[#E5EFFB]/70 text-[#182B55]"}`}>
                  <div className="font-bold mb-0.5">{m.sender_name} ({m.sender_role})</div>
                  <div>{m.content}</div>
                </div>
              ))}
            </div>
            <form onSubmit={sendGroup} className="pt-3 border-t border-[#E7E9EF] flex gap-2">
              <input value={groupText} onChange={(e) => setGroupText(e.target.value)} placeholder="Message the common group..." className="flex-1 rounded-2xl border border-[#E7E9EF] px-4 py-2 text-sm" />
              <button type="submit" className="btn-primary px-5"><Send className="h-4 w-4" /></button>
            </form>
          </div>
        )}

        {activeTab === "direct" && (
          <div className="grid lg:grid-cols-12 gap-6">
            <div className="lg:col-span-4 pastel-card p-5 space-y-2.5">
              <h3 className="font-bold text-base text-[#182B55]">Select Professor, Mentor, Counselor, or Doctor</h3>
              {contacts.map((c) => (
                <button
                  key={c.user_id}
                  type="button"
                  onClick={() => setActivePeer(c)}
                  className={`w-full text-left rounded-2xl p-3 border flex items-center gap-3 transition ${
                    activePeer?.user_id === c.user_id ? "bg-[#E8E0F5] border-[#182B55]" : "bg-white border-[#E7E9EF] hover:bg-[#FAFBFD]"
                  }`}
                >
                  <img src={c.photo_url || "/assets/team/mentor_desk.png"} alt={c.full_name} className="h-10 w-10 rounded-xl object-cover border border-[#E7E9EF]" />
                  <div className="text-xs">
                    <div className="font-bold text-[#182B55]">{c.full_name}</div>
                    <div className="text-[#454B59] capitalize">{c.org_subrole || c.role} • {c.availability_status.replace("_", " ")}</div>
                  </div>
                </button>
              ))}
            </div>
            <div className="lg:col-span-8 pastel-card p-6 flex flex-col h-[32rem]">
              {!activePeer ? (
                <div className="m-auto text-sm text-[#454B59]">Select any mentor, professor, counselor, or doctor to start a private 1-on-1 chat.</div>
              ) : (
                <>
                  <div className="pb-3 border-b border-[#E7E9EF] flex items-center gap-3">
                    <img src={activePeer.photo_url || "/assets/team/mentor_desk.png"} alt={activePeer.full_name} className="h-10 w-10 rounded-xl object-cover border border-[#E7E9EF]" />
                    <div>
                      <div className="font-bold text-[#182B55]">{activePeer.full_name}</div>
                      <div className="text-xs text-[#454B59] capitalize">{activePeer.org_subrole || activePeer.role} • Encrypted 1-on-1</div>
                    </div>
                  </div>
                  <div className="flex-1 overflow-y-auto py-4 space-y-2.5">
                    {directMsgs.map((m) => (
                      <div key={m.id} className={`rounded-2xl px-3.5 py-2.5 max-w-[80%] text-xs ${m.sender_user_id === user?.id ? "ml-auto bg-[#182B55] text-white" : "bg-[#E8E0F5] text-[#182B55]"}`}>
                        {m.content}
                      </div>
                    ))}
                  </div>
                  <form onSubmit={sendDirect} className="pt-3 border-t border-[#E7E9EF] flex gap-2">
                    <input value={directText} onChange={(e) => setDirectText(e.target.value)} placeholder={`Message ${activePeer.full_name}...`} className="flex-1 rounded-2xl border border-[#E7E9EF] px-4 py-2 text-sm" />
                    <button type="submit" className="btn-primary px-5"><Send className="h-4 w-4" /></button>
                  </form>
                </>
              )}
            </div>
          </div>
        )}
      </div>
    </AppShell>
  );
}
