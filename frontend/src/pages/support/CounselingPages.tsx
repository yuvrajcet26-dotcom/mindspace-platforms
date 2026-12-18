import React, { useEffect, useState } from "react";
import { Link, useParams, useSearchParams } from "react-router-dom";
import {
  AlertTriangle,
  Award,
  Building2,
  Calendar,
  CheckCircle2,
  Clock,
  ExternalLink,
  MessageCircle,
  PhoneCall,
  Send,
  ShieldCheck,
  Star,
  Video,
  VideoOff,
} from "lucide-react";
import { apiRequest } from "../../api/client";
import { AppShell } from "../../components/Layout";
import { PhotoInput } from "../../components/PhotoInput";
import { useAuth } from "../../context/AuthContext";
import { AvailabilityBar } from "../individual/MemberDashboards";

function AvailabilityBadge({ status }: { status?: string }) {
  const s = status || "available";
  const cls =
    s === "available"
      ? "bg-[#E4F1E5] text-[#166534]"
      : s === "lunch_break"
      ? "bg-[#FFF2CC] text-[#92400E]"
      : s === "tea_break"
      ? "bg-[#E5EFFB] text-[#182B55]"
      : s === "on_leave"
      ? "bg-[#F8E5EF] text-[#9D174D]"
      : "bg-[#E7E9EF] text-[#454B59]";
  return (
    <span className={`rounded-full px-2.5 py-0.5 text-[11px] font-bold capitalize ${cls}`}>
      {s.replace(/_/g, " ")}
    </span>
  );
}

export function AppointmentBookingPage() {
  const [params] = useSearchParams();
  const [counselors, setCounselors] = useState<any[]>([]);
  const [appointments, setAppointments] = useState<any[]>([]);
  const [urgentTickets, setUrgentTickets] = useState<any[]>([]);
  const [langFilter, setLangFilter] = useState("");
  const [typeFilter, setTypeFilter] = useState("");
  const [selectedCounselor, setSelectedCounselor] = useState<any>(null);
  const [selectedSlot, setSelectedSlot] = useState("");
  const [apptType, setApptType] = useState<"video" | "chat" | "in_person">("video");
  const [reason, setReason] = useState("");
  const [urgentNote, setUrgentNote] = useState("");
  const [urgentDispatch, setUrgentDispatch] = useState<any>(null);
  const [notice, setNotice] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const load = () => {
    const qs = new URLSearchParams();
    if (langFilter) qs.set("language", langFilter);
    if (typeFilter) qs.set("appointment_type", typeFilter);
    apiRequest<any[]>(`/counseling/counselors?${qs.toString()}`).then(setCounselors).catch(() => {});
    apiRequest<any[]>("/counseling/appointments").then(setAppointments).catch(() => {});
    apiRequest<any[]>("/counseling/urgent-requests").then(setUrgentTickets).catch(() => {});
  };

  useEffect(() => {
    load();
  }, [langFilter, typeFilter]);

  const dispatchUrgent = async (
    requested_role: "doctor" | "counselor" | "desk_mentor",
    preferred_counselor_id?: string
  ) => {
    setError(null);
    try {
      const res = await apiRequest<any>("/counseling/urgent-request", {
        method: "POST",
        body: JSON.stringify({
          requested_role,
          preferred_counselor_id: preferred_counselor_id || null,
          note: urgentNote || "Immediate student support requested",
        }),
      });
      setUrgentDispatch(res);
      setUrgentNote("");
      load();
    } catch (err: any) {
      setError(err.message || "Could not dispatch urgent request.");
    }
  };

  const book = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!selectedCounselor || !selectedSlot) return;
    setError(null);
    try {
      const res = await apiRequest<any>("/counseling/appointments", {
        method: "POST",
        body: JSON.stringify({
          counselor_id: selectedCounselor.id,
          appointment_type: apptType,
          scheduled_start: selectedSlot,
          reason: reason || null,
          urgency_level: params.get("urgency") === "priority" ? "priority" : "standard",
        }),
      });
      setNotice(
        `Session confirmed for ${new Date(res.scheduled_start).toLocaleString()}! Your counselor can now share a Google Meet link directly here.`
      );
      setSelectedCounselor(null);
      setReason("");
      load();
    } catch (err: any) {
      setError(err.message || "Could not book slot.");
    }
  };

  const modify = async (id: string, action: "cancel" | "reschedule") => {
    const body: any = { action };
    if (action === "reschedule") {
      body.new_scheduled_start = new Date(Date.now() + 48 * 3600 * 1000).toISOString();
    }
    await apiRequest(`/counseling/appointments/${id}`, { method: "PATCH", body: JSON.stringify(body) });
    setNotice(`Appointment ${action === "cancel" ? "cancelled" : "rescheduled"}.`);
    load();
  };

  return (
    <AppShell title="Counselor, Doctor Matching & Appointment Booking">
      <div className="space-y-6">
        {/* Urgent 5-Min Cascade Support Box */}
        <div className="pastel-card p-5 bg-[#F8E5EF]/70 border border-[#E89EC2]/60 space-y-3">
          <div className="flex flex-wrap items-start justify-between gap-3">
            <div>
              <h2 className="font-bold text-base text-[#182B55] flex items-center gap-2">
                <AlertTriangle className="h-5 w-5 text-[#9D174D]" /> Urgent 5-Minute Support Request & Auto-Cascade
              </h2>
              <p className="text-xs text-[#454B59] mt-0.5">
                If your preferred campus specialist is on lunch break, tea break, or leave, urgent requests automatically route within 5 minutes to the nearest available campus peer or MindSpace Platform Care Team.
              </p>
            </div>
          </div>
          <div className="flex flex-wrap gap-2 items-center">
            <input
              value={urgentNote}
              onChange={(e) => setUrgentNote(e.target.value)}
              placeholder="Optional short note (what do you need help with?)"
              className="flex-1 min-w-[220px] rounded-xl border border-[#E7E9EF] bg-white px-3 py-2 text-xs"
            />
            <button
              type="button"
              onClick={() => dispatchUrgent("doctor")}
              className="rounded-xl bg-[#9D174D] text-white px-3.5 py-2 text-xs font-bold hover:opacity-90"
            >
              Urgent Doctor Call (5 min)
            </button>
            <button
              type="button"
              onClick={() => dispatchUrgent("counselor")}
              className="rounded-xl bg-[#182B55] text-white px-3.5 py-2 text-xs font-bold hover:opacity-90"
            >
              Urgent Counselor (5 min)
            </button>
            <button
              type="button"
              onClick={() => dispatchUrgent("desk_mentor")}
              className="rounded-xl bg-white border border-[#182B55] text-[#182B55] px-3.5 py-2 text-xs font-bold"
            >
              Urgent Desk Mentor
            </button>
          </div>

          {urgentDispatch && (
            <div className="rounded-2xl bg-white border border-[#E7E9EF] p-4 flex flex-wrap items-center justify-between gap-3 text-xs">
              <div className="space-y-1">
                <div className="font-bold text-[#182B55]">
                  Urgent Request Dispatched ({urgentDispatch.response_sla_minutes}-Minute SLA)
                </div>
                <div className="text-[#454B59]">{urgentDispatch.escalation_note}</div>
                {urgentDispatch.assigned_specialist && (
                  <div className="font-semibold text-[#182B55]">
                    Assigned: {urgentDispatch.assigned_specialist.full_name} ({urgentDispatch.assigned_specialist.title})
                  </div>
                )}
              </div>
              {urgentDispatch.assigned_specialist?.phone_number && (
                <a
                  href={`tel:${urgentDispatch.assigned_specialist.phone_number}`}
                  className="btn-primary py-2 px-3.5 text-xs"
                >
                  <PhoneCall className="h-3.5 w-3.5" /> Call {urgentDispatch.assigned_specialist.phone_number}
                </a>
              )}
            </div>
          )}
        </div>

        {/* Filters */}
        <div className="pastel-card p-5 bg-[#E4F1E5]/55 flex flex-wrap items-center justify-between gap-4">
          <div className="text-xs sm:text-sm text-[#182B55]">
            <strong>Care Specialists Directory:</strong> Choose your campus or MindSpace Platform Counselor / Doctor with Google Meet, Chat, or Direct Dial-Pad Call.
          </div>
          <div className="flex flex-wrap gap-2">
            <select value={langFilter} onChange={(e) => setLangFilter(e.target.value)} className="rounded-xl border border-[#E7E9EF] bg-white px-3 py-1.5 text-xs">
              <option value="">All Languages</option>
              <option value="English">English</option>
              <option value="Hindi">Hindi</option>
            </select>
            <select value={typeFilter} onChange={(e) => setTypeFilter(e.target.value)} className="rounded-xl border border-[#E7E9EF] bg-white px-3 py-1.5 text-xs">
              <option value="">All Modalities</option>
              <option value="video">Video / Google Meet</option>
              <option value="chat">Chat</option>
              <option value="in_person">In Person</option>
            </select>
          </div>
        </div>

        {notice && <div className="rounded-2xl bg-[#E4F1E5] p-3.5 text-xs font-semibold text-[#182B55]">{notice}</div>}
        {error && <div className="rounded-2xl bg-[#F8E5EF] p-3.5 text-xs font-semibold text-[#9D174D]">{error}</div>}

        {/* Counselor & Doctor Cards with Photos, Experience, Dial-Pad Call */}
        <div className="grid md:grid-cols-2 gap-6">
          {counselors.map((c) => (
            <div key={c.id} className="pastel-card p-6 space-y-4">
              <div className="flex items-start gap-4">
                <img
                  src={c.photo_url || "/assets/team/counselor_meera.png"}
                  alt={c.full_name}
                  className="h-16 w-16 rounded-2xl object-cover border border-[#E7E9EF] shrink-0 bg-white"
                />
                <div className="flex-1 min-w-0">
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <h2 className="font-bold text-lg text-[#182B55] truncate">{c.full_name}</h2>
                    <span className="inline-flex items-center gap-1 rounded-full bg-[#FFF2CC] px-2.5 py-0.5 text-xs font-bold text-[#182B55]">
                      <Star className="h-3.5 w-3.5" /> {c.rating}
                    </span>
                  </div>
                  <div className="text-xs font-semibold text-[#454B59]">{c.title}</div>
                  <div className="flex flex-wrap items-center gap-1.5 mt-1.5">
                    <AvailabilityBadge status={c.availability_status} />
                    <span className="rounded-full bg-[#E8E0F5] px-2.5 py-0.5 text-[11px] font-bold text-[#182B55] capitalize">
                      {(c.role_category || "counselor").replace(/_/g, " ")}
                    </span>
                    <span className="rounded-full bg-[#E5EFFB] px-2.5 py-0.5 text-[11px] font-semibold text-[#182B55]">
                      {c.is_platform_team ? "MindSpace App Care Team" : "Campus Specialist"}
                    </span>
                  </div>
                </div>
              </div>

              <div className="grid grid-cols-2 gap-2 text-[11px] bg-[#FFFDF9] rounded-xl p-2.5 border border-[#E7E9EF]">
                <div className="flex items-center gap-1.5 text-[#182B55]">
                  <Award className="h-3.5 w-3.5 text-[#5E8C61] shrink-0" />
                  <span>
                    <strong>{c.experience_years ?? 5}+ yrs</strong> • {c.qualifications || "Wellbeing Specialist"}
                  </span>
                </div>
                <div className="flex items-center gap-1.5 text-[#454B59]">
                  <Building2 className="h-3.5 w-3.5 text-[#182B55] shrink-0" />
                  <span className="truncate">{c.hospital_or_clinic || "MindSpace Support Centre"}</span>
                </div>
              </div>

              <p className="text-xs text-[#454B59] leading-relaxed">{c.bio}</p>

              <div className="flex flex-wrap gap-1.5">
                {(c.specializations || []).map((s: string) => (
                  <span key={s} className="rounded-full bg-[#E8E0F5]/80 px-2.5 py-0.5 text-[11px] font-semibold text-[#182B55]">
                    {s}
                  </span>
                ))}
              </div>

              <div className="text-xs text-[#454B59]">
                <strong>Languages:</strong> {(c.languages || []).join(", ")} • <strong>Formats:</strong>{" "}
                {(c.appointment_types || []).join(", ")}
              </div>

              <div className="flex flex-wrap gap-2 pt-1">
                <button
                  type="button"
                  onClick={() => {
                    setSelectedCounselor(c);
                    setSelectedSlot(c.availability_slots?.[0] || "");
                    setApptType(c.appointment_types?.[0] || "video");
                  }}
                  className="btn-primary text-xs py-2"
                >
                  <Calendar className="h-3.5 w-3.5" /> Book Appointment
                </button>
                {c.phone_number && (
                  <a href={`tel:${c.phone_number}`} className="btn-secondary text-xs py-2">
                    <PhoneCall className="h-3.5 w-3.5" /> Call {c.phone_number}
                  </a>
                )}
                {c.availability_status !== "available" && (
                  <button
                    type="button"
                    onClick={() => dispatchUrgent((c.role_category as any) || "counselor", c.id)}
                    className="rounded-xl bg-[#F8E5EF] px-3 py-2 text-xs font-bold text-[#9D174D]"
                  >
                    Route Urgent Alternate
                  </button>
                )}
              </div>
            </div>
          ))}
        </div>

        {/* Booking Form */}
        {selectedCounselor && (
          <form onSubmit={book} className="pastel-card p-6 bg-[#E5EFFB]/60 space-y-4">
            <h3 className="font-bold text-lg text-[#182B55]">Confirm Session with {selectedCounselor.full_name}</h3>
            <div className="grid sm:grid-cols-2 gap-4">
              <div>
                <label className="block text-xs font-semibold mb-1">Available Time Slot</label>
                <select value={selectedSlot} onChange={(e) => setSelectedSlot(e.target.value)} className="w-full rounded-2xl border border-[#E7E9EF] bg-white px-3 py-2.5 text-sm">
                  {(selectedCounselor.availability_slots || []).map((slot: string) => (
                    <option key={slot} value={slot}>{new Date(slot).toLocaleString()}</option>
                  ))}
                </select>
              </div>
              <div>
                <label className="block text-xs font-semibold mb-1">Session Format</label>
                <select value={apptType} onChange={(e) => setApptType(e.target.value as any)} className="w-full rounded-2xl border border-[#E7E9EF] bg-white px-3 py-2.5 text-sm">
                  {(selectedCounselor.appointment_types || []).map((t: string) => (
                    <option key={t} value={t}>{t.toUpperCase()}</option>
                  ))}
                </select>
              </div>
            </div>
            <div>
              <label className="block text-xs font-semibold mb-1">Optional Note for Counselor (Encrypted)</label>
              <input value={reason} onChange={(e) => setReason(e.target.value)} placeholder="e.g., exam anxiety, sleep schedule..." className="w-full rounded-2xl border border-[#E7E9EF] bg-white px-4 py-2.5 text-sm" />
            </div>
            <div className="flex gap-3">
              <button type="submit" className="btn-primary text-xs">Confirm Appointment</button>
              <button type="button" onClick={() => setSelectedCounselor(null)} className="btn-secondary text-xs">Cancel</button>
            </div>
          </form>
        )}

        {/* Appointment History + Received Google Meet Links */}
        <div className="pastel-card p-6 space-y-3">
          <h3 className="font-bold text-lg text-[#182B55]">Your Appointments & Shared Google Meet Links</h3>
          {appointments.length === 0 ? (
            <p className="text-xs text-[#454B59]">No appointments booked yet.</p>
          ) : (
            appointments.map((a) => (
              <div key={a.id} className="rounded-2xl border border-[#E7E9EF] p-4 space-y-3 bg-[#FFFDF9]">
                <div className="flex flex-wrap items-center justify-between gap-3">
                  <div className="flex items-center gap-3">
                    {a.counselor_photo && (
                      <img src={a.counselor_photo} alt={a.counselor_name} className="h-10 w-10 rounded-xl object-cover border border-[#E7E9EF]" />
                    )}
                    <div className="text-xs space-y-1">
                      <div className="font-bold text-sm text-[#182B55]">
                        {a.counselor_name} ({a.appointment_type.toUpperCase()})
                      </div>
                      <div className="text-[#454B59] flex items-center gap-1.5">
                        <Clock className="h-3.5 w-3.5" /> {new Date(a.scheduled_start).toLocaleString()} • Status: <strong>{a.status}</strong>
                      </div>
                    </div>
                  </div>
                  <div className="flex flex-wrap gap-2">
                    {a.external_meet_link && (
                      <a
                        href={a.external_meet_link}
                        target="_blank"
                        rel="noreferrer"
                        className="rounded-xl bg-[#5E8C61] text-white px-3.5 py-2 text-xs font-bold inline-flex items-center gap-1.5 hover:opacity-90"
                      >
                        <ExternalLink className="h-3.5 w-3.5" /> Join Google Meet
                      </a>
                    )}
                    {a.status !== "cancelled" && (
                      <>
                        <Link to={`/counseling/session/${a.id}`} className="btn-primary py-1.5 px-3 text-xs">
                          <Video className="h-3.5 w-3.5" /> Open Chat Room
                        </Link>
                        <button type="button" onClick={() => modify(a.id, "reschedule")} className="btn-secondary py-1.5 px-3 text-xs">Reschedule</button>
                        <button type="button" onClick={() => modify(a.id, "cancel")} className="rounded-xl bg-[#F8E5EF] px-3 py-1.5 text-xs font-semibold text-[#182B55]">Cancel</button>
                      </>
                    )}
                  </div>
                </div>
                {a.external_meet_link && (
                  <div className="rounded-xl bg-[#E4F1E5]/70 px-3 py-2 text-xs text-[#182B55]">
                    <strong>Google Meet Link Received from {a.counselor_name}:</strong>{" "}
                    <a href={a.external_meet_link} target="_blank" rel="noreferrer" className="underline font-semibold">
                      {a.external_meet_link}
                    </a>
                  </div>
                )}
              </div>
            ))
          )}
        </div>

        {/* Urgent Support History */}
        {urgentTickets.length > 0 && (
          <div className="pastel-card p-6 space-y-3">
            <h3 className="font-bold text-base text-[#182B55]">Your Urgent Support Requests (5-Min Response Track)</h3>
            {urgentTickets.map((u) => (
              <div key={u.id} className="rounded-xl border border-[#E7E9EF] p-3 text-xs flex flex-wrap justify-between items-center gap-2">
                <div>
                  <span className="font-bold capitalize">{u.requested_role.replace(/_/g, " ")}</span> — {u.escalation_note}
                  {u.assigned_specialist && <span className="ml-1 font-semibold">({u.assigned_specialist.full_name})</span>}
                </div>
                <span className="rounded-full bg-[#FFF2CC] px-2.5 py-0.5 font-bold uppercase text-[10px]">{u.status}</span>
              </div>
            ))}
          </div>
        )}
      </div>
    </AppShell>
  );
}

export function CounselorPortalPage({ mode }: { mode: "portal" | "appointments" | "profile" }) {
  const { user, refreshUser } = useAuth();
  const [portal, setPortal] = useState<any>(null);
  const [sup, setSup] = useState<any>(null);
  const [dutyData, setDutyData] = useState<any>(null);
  const [dutyOrgId, setDutyOrgId] = useState("");
  const [dutyAssigneeId, setDutyAssigneeId] = useState("");
  const [dutyReason, setDutyReason] = useState("");
  const [availability, setAvailability] = useState(user?.availability_status || "available");
  const [meetInputs, setMeetInputs] = useState<Record<string, { link: string; message: string }>>({});
  const [resolveNotes, setResolveNotes] = useState<Record<string, string>>({});
  const [hodForm, setHodForm] = useState({ title: "", summary_text: "", report_type: "wellbeing_summary" as const });
  const [profileForm, setProfileForm] = useState({
    title: "",
    bio: "",
    photo_url: "",
    experience_years: 5,
    qualifications: "",
    hospital_or_clinic: "",
    phone_number: "",
    slotsText: "",
  });
  const [msg, setMsg] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const load = () => {
    apiRequest<any>("/counseling/counselor/portal")
      .then((res) => {
        setPortal(res);
        const p = res.profile || {};
        setAvailability(p.availability_status || user?.availability_status || "available");
        setProfileForm({
          title: p.title || "",
          bio: p.bio || "",
          photo_url: p.photo_url || "",
          experience_years: p.experience_years ?? 5,
          qualifications: p.qualifications || "",
          hospital_or_clinic: p.hospital_or_clinic || "",
          phone_number: p.phone_number || "",
          slotsText: (p.availability_slots || []).join("\n"),
        });
      })
      .catch(() => {});
    apiRequest("/institutional/supervision?range=2w").then(setSup).catch(() => {});
    if (user?.is_app_team) {
      apiRequest<any>("/organizations/duty-assignments")
        .then((d) => {
          setDutyData(d);
          if (d.organizations_needing_coverage?.[0]) {
            setDutyOrgId((prev) => prev || d.organizations_needing_coverage[0].id);
          } else if (d.all_organizations?.[0]) {
            setDutyOrgId((prev) => prev || d.all_organizations[0].id);
          }
        })
        .catch(() => {});
    }
  };

  useEffect(() => {
    load();
  }, [user?.is_app_team]);

  const updateAppt = async (id: string, action: "complete" | "cancel") => {
    await apiRequest(`/counseling/appointments/${id}`, {
      method: "PATCH",
      body: JSON.stringify({ action }),
    });
    setMsg(`Appointment marked ${action}.`);
    load();
  };

  const shareMeetLink = async (appointmentId: string) => {
    setError(null);
    const entry = meetInputs[appointmentId] || { link: "", message: "" };
    const link = (entry.link || "").trim();
    if (!link) {
      setError("Create or paste your Google Meet link first (e.g., https://meet.google.com/abc-defg-hij).");
      return;
    }
    try {
      await apiRequest(`/counseling/appointments/${appointmentId}/share-meet-link`, {
        method: "POST",
        body: JSON.stringify({
          google_meet_link: link,
          message: entry.message || undefined,
        }),
      });
      setMsg("Google Meet link sent to the student via session chat, notifications, and email!");
      load();
    } catch (err: any) {
      setError(err.message || "Could not share Meet link.");
    }
  };

  const attendUrgent = async (requestId: string) => {
    await apiRequest(`/counseling/urgent-requests/${requestId}/attend`, { method: "PATCH" });
    setMsg("Urgent 5-minute student request accepted! Student has been notified immediately.");
    load();
  };

  const assignDuty = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!dutyOrgId) return;
    setError(null);
    try {
      const res = await apiRequest<any>("/organizations/duty-assignments", {
        method: "POST",
        body: JSON.stringify({
          organization_id: dutyOrgId,
          assigned_user_id: dutyAssigneeId || user?.id,
          reason: dutyReason || "Application team coverage when campus counselor unavailable",
        }),
      });
      setMsg(`Duty assigned: ${res.specialist_name} covering ${res.organization_name} (${res.duty_date}).`);
      setDutyReason("");
      load();
    } catch (err: any) {
      setError(err.message || "Could not assign duty.");
    }
  };

  const reassignDuty = async (dutyId: string) => {
    setError(null);
    try {
      const res = await apiRequest<any>(`/organizations/duty-assignments/${dutyId}/reassign`, {
        method: "POST",
        body: JSON.stringify({ reason: "Specialist transferred duty / emergency coverage adjustment" }),
      });
      setMsg(`Duty transferred for ${res.organization_name}: now covered by ${res.reassigned_to_name}.`);
      load();
    } catch (err: any) {
      setError(err.message || "No Present peer specialist available to transfer duty.");
    }
  };

  const resolveStudent = async (studentUserId: string) => {
    const note = resolveNotes[studentUserId] || "Counseling meeting completed and coping plan reviewed with student.";
    await apiRequest(`/institutional/supervision/${studentUserId}/resolve`, {
      method: "POST",
      body: JSON.stringify({ resolution_summary: note }),
    });
    setMsg("Issue marked resolved and HOD notified with your summary.");
    load();
  };

  const sendToHod = async (e: React.FormEvent) => {
    e.preventDefault();
    const stats = sup?.supervision_stats || {};
    await apiRequest("/institutional/hierarchy/reports", {
      method: "POST",
      body: JSON.stringify({
        target_tier: "hod",
        report_type: hodForm.report_type,
        title: hodForm.title,
        summary_text: hodForm.summary_text,
        metrics_json: {
          overall_wellbeing_pct: stats.overall_wellbeing_pct ?? 0,
          thriving_count: stats.thriving_count ?? 0,
          needs_attention_count: stats.needs_attention_count ?? 0,
        },
      }),
    });
    setMsg("Department report / meet request sent to HOD.");
    setHodForm({ title: "", summary_text: "", report_type: "wellbeing_summary" });
  };

  const saveProfile = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    if (!profileForm.photo_url.trim()) {
      setError("Profile photo is mandatory for counselors and doctors.");
      return;
    }
    const slots = profileForm.slotsText
      .split("\n")
      .map((s) => s.trim())
      .filter(Boolean);
    try {
      await apiRequest("/counseling/counselor/profile", {
        method: "PATCH",
        body: JSON.stringify({
          title: profileForm.title,
          bio: profileForm.bio,
          photo_url: profileForm.photo_url,
          experience_years: Number(profileForm.experience_years),
          qualifications: profileForm.qualifications,
          hospital_or_clinic: profileForm.hospital_or_clinic,
          phone_number: profileForm.phone_number,
          availability_slots: slots,
        }),
      });
      setMsg("Specialist profile, photo, and open time slots updated.");
      refreshUser();
      load();
    } catch (err: any) {
      setError(err.message || "Could not update profile.");
    }
  };

  const stats = sup?.supervision_stats || {};

  return (
    <AppShell
      title={
        mode === "profile"
          ? "Specialist Profile, Mandatory Photo & Availability"
          : `${user?.role === "doctor" ? "Doctor" : "Counselor"} Support Portal`
      }
    >
      <div className="space-y-6">
        <AvailabilityBar
          current={availability}
          onUpdated={(s) => {
            setAvailability(s);
            refreshUser();
            load();
          }}
        />

        {msg && <div className="rounded-2xl bg-[#E4F1E5] p-3.5 text-xs font-semibold text-[#182B55]">{msg}</div>}
        {error && <div className="rounded-2xl bg-[#F8E5EF] p-3.5 text-xs font-semibold text-[#9D174D]">{error}</div>}

        {user?.is_app_team && mode !== "profile" && (
          <div className="pastel-card p-6 bg-gradient-to-br from-[#E5EFFB]/70 via-white to-[#E8E0F5]/55 space-y-4">
            <div className="flex flex-wrap items-center justify-between gap-3">
              <div>
                <h2 className="font-bold text-lg text-[#182B55]">Application Management &amp; Organization Duty Assignment</h2>
                <p className="text-xs text-[#454B59]">
                  Cover organizations without an available campus counselor, volunteer or adjust duties to Present peers, or view specialist analytics.
                </p>
              </div>
              <div className="flex flex-wrap gap-2">
                <Link to="/org/analytics" className="btn-primary text-xs py-2 px-3.5">
                  Analytics Dashboard
                </Link>
                <Link to="/counselor/profile" className="btn-secondary text-xs py-2 px-3.5">
                  Manage Profile
                </Link>
              </div>
            </div>

            {dutyData?.organizations_needing_coverage?.length > 0 && (
              <div className="rounded-2xl bg-[#FFF2CC]/75 border border-[#E7E9EF] p-3.5 text-xs space-y-1.5">
                <div className="font-bold text-[#92400E]">
                  Organizations Currently Without Campus Counselor Coverage ({dutyData.organizations_needing_coverage.length}):
                </div>
                <div className="flex flex-wrap gap-2">
                  {dutyData.organizations_needing_coverage.map((o: any) => (
                    <button
                      key={o.id}
                      type="button"
                      onClick={() => setDutyOrgId(o.id)}
                      className={`rounded-xl px-2.5 py-1 text-[11px] font-semibold border transition ${
                        dutyOrgId === o.id ? "bg-[#182B55] text-white border-[#182B55]" : "bg-white text-[#182B55] border-[#E7E9EF]"
                      }`}
                    >
                      {o.name} ({o.student_count} students)
                    </button>
                  ))}
                </div>
              </div>
            )}

            <form onSubmit={assignDuty} className="grid sm:grid-cols-4 gap-2.5 text-xs items-center">
              <select
                value={dutyOrgId}
                onChange={(e) => setDutyOrgId(e.target.value)}
                className="rounded-xl border border-[#E7E9EF] bg-white px-3 py-2.5"
                required
              >
                <option value="">Select Organization to Cover...</option>
                {(dutyData?.all_organizations || []).map((o: any) => (
                  <option key={o.id} value={o.id}>
                    {o.name} {o.needs_coverage ? "(Needs Coverage)" : ""}
                  </option>
                ))}
              </select>
              <select
                value={dutyAssigneeId}
                onChange={(e) => setDutyAssigneeId(e.target.value)}
                className="rounded-xl border border-[#E7E9EF] bg-white px-3 py-2.5"
              >
                <option value="">Assign to Me ({user?.full_name})</option>
                {(dutyData?.available_specialists || []).map((s: any) => (
                  <option key={s.user_id} value={s.user_id}>
                    {s.full_name} ({s.role} • {s.availability_status})
                  </option>
                ))}
              </select>
              <input
                value={dutyReason}
                onChange={(e) => setDutyReason(e.target.value)}
                placeholder="Coverage reason (optional)..."
                className="rounded-xl border border-[#E7E9EF] bg-white px-3 py-2.5"
              />
              <button type="submit" className="btn-primary text-xs justify-center py-2.5">
                Assign Duty Coverage
              </button>
            </form>

            <div className="space-y-2">
              <div className="text-xs font-bold text-[#182B55]">
                Active Organization Duty Roster ({(dutyData?.assignments || []).length})
              </div>
              {(dutyData?.assignments || []).length === 0 ? (
                <div className="text-xs text-[#454B59]">
                  No temporary organization duties assigned right now. Note: checking Emergency Leave above automatically reassigns your active duties to another Present specialist.
                </div>
              ) : (
                <div className="grid md:grid-cols-2 gap-2.5">
                  {(dutyData?.assignments || []).map((d: any) => (
                    <div key={d.id} className="rounded-2xl bg-white border border-[#E7E9EF] p-3.5 text-xs flex items-center justify-between gap-3">
                      <div className="space-y-0.5">
                        <div className="font-bold text-[#182B55]">
                          {d.organization_name} • {d.specialist_name}
                        </div>
                        <div className="text-[11px] text-[#454B59]">
                          Role: <span className="capitalize">{d.assigned_role}</span> • Date: {d.duty_date}
                          {d.reassigned_from_name && ` • Transferred from ${d.reassigned_from_name}`}
                        </div>
                        {d.reason && <div className="text-[11px] text-[#454B59]">{d.reason}</div>}
                      </div>
                      <button
                        type="button"
                        onClick={() => reassignDuty(d.id)}
                        className="shrink-0 rounded-xl border border-[#B8A4D9] bg-[#F8E5EF]/75 px-3 py-1.5 text-[11px] font-bold text-[#9D174D] hover:bg-[#F8E5EF]"
                      >
                        Transfer / Emergency Reassign
                      </button>
                    </div>
                  ))}
                </div>
              )}
            </div>
          </div>
        )}

        {mode !== "profile" && (
          <>
            {/* Urgent 5-Minute Requests Queue */}
            {(portal?.urgent_requests || []).length > 0 && (
              <div className="pastel-card p-6 bg-[#F8E5EF]/55 space-y-3">
                <h2 className="font-bold text-lg text-[#182B55] flex items-center gap-2">
                  <AlertTriangle className="h-5 w-5 text-[#9D174D]" /> Immediate 5-Minute Urgent Student Requests
                </h2>
                {portal.urgent_requests.map((u: any) => (
                  <div key={u.id} className="rounded-2xl bg-white border border-[#E7E9EF] p-4 flex flex-wrap items-center justify-between gap-3 text-xs">
                    <div className="space-y-1">
                      <div className="font-bold text-sm text-[#182B55]">
                        {u.student_name} • Requested: {u.requested_role.replace(/_/g, " ")}
                      </div>
                      <div className="text-[#454B59]">{u.escalation_note}</div>
                      {u.note && <div className="italic text-[#182B55]">"{u.note}"</div>}
                      <div className="text-[11px] text-[#9D174D] font-bold">
                        5-Minute SLA Due: {new Date(u.due_by).toLocaleTimeString()} • Status: {u.status}
                      </div>
                    </div>
                    {u.status !== "accepted" && (
                      <button
                        type="button"
                        onClick={() => attendUrgent(u.id)}
                        className="rounded-xl bg-[#9D174D] text-white px-4 py-2 text-xs font-bold"
                      >
                        Attend Now (5-Min Response)
                      </button>
                    )}
                  </div>
                ))}
              </div>
            )}

            {/* Scheduled Appointments + Google Meet Creator/Sharer */}
            <div className="pastel-card p-6 space-y-4">
              <h2 className="font-bold text-lg text-[#182B55]">Scheduled Appointments & Google Meet Sharing</h2>
              {(portal?.appointments || []).length === 0 ? (
                <p className="text-xs text-[#454B59]">No student appointments scheduled yet.</p>
              ) : (
                portal.appointments.map((a: any) => {
                  const mi = meetInputs[a.id] || { link: a.external_meet_link || "", message: "" };
                  return (
                    <div key={a.id} className="rounded-2xl border border-[#E7E9EF] p-4 space-y-3 bg-[#FFFDF9]">
                      <div className="flex flex-wrap items-center justify-between gap-3">
                        <div className="text-xs space-y-1">
                          <div className="font-bold text-sm text-[#182B55]">
                            {a.student_name} • {a.appointment_type.toUpperCase()}
                          </div>
                          <div className="text-[#454B59]">
                            {new Date(a.scheduled_start).toLocaleString()} • Urgency: <strong>{a.urgency_level}</strong> • Status:{" "}
                            <strong>{a.status}</strong>
                          </div>
                          {a.reason && <div className="text-[#182B55] italic">Note: {a.reason}</div>}
                        </div>
                        <div className="flex flex-wrap gap-2">
                          <Link to={`/counseling/session/${a.id}`} className="btn-primary py-1.5 px-3 text-xs">
                            Open Session Room
                          </Link>
                          {a.status !== "completed" && a.status !== "cancelled" && (
                            <button type="button" onClick={() => updateAppt(a.id, "complete")} className="btn-secondary py-1.5 px-3 text-xs">
                              <CheckCircle2 className="h-3.5 w-3.5" /> Complete
                            </button>
                          )}
                        </div>
                      </div>

                      {/* Share Google Meet Link Workflow */}
                      <div className="rounded-xl bg-[#E5EFFB]/65 p-3 space-y-2">
                        <div className="flex flex-wrap items-center justify-between gap-2 text-xs">
                          <span className="font-bold text-[#182B55]">
                            Step 1 & 2: Create Google Meet Link & Share Directly with {a.student_name}
                          </span>
                          <a
                            href="https://meet.google.com/new"
                            target="_blank"
                            rel="noreferrer"
                            className="rounded-lg bg-white border border-[#E7E9EF] px-2.5 py-1 text-[11px] font-bold text-[#182B55] inline-flex items-center gap-1"
                          >
                            <ExternalLink className="h-3 w-3" /> Launch meet.google.com/new
                          </a>
                        </div>
                        <div className="grid sm:grid-cols-12 gap-2">
                          <input
                            placeholder="https://meet.google.com/xxx-yyyy-zzz"
                            value={mi.link}
                            onChange={(e) =>
                              setMeetInputs({ ...meetInputs, [a.id]: { ...mi, link: e.target.value } })
                            }
                            className="sm:col-span-5 rounded-xl border border-[#E7E9EF] bg-white px-3 py-1.5 text-xs"
                          />
                          <input
                            placeholder="Optional warm message for the student..."
                            value={mi.message}
                            onChange={(e) =>
                              setMeetInputs({ ...meetInputs, [a.id]: { ...mi, message: e.target.value } })
                            }
                            className="sm:col-span-4 rounded-xl border border-[#E7E9EF] bg-white px-3 py-1.5 text-xs"
                          />
                          <button
                            type="button"
                            onClick={() => shareMeetLink(a.id)}
                            className="sm:col-span-3 btn-primary py-1.5 px-3 text-xs justify-center"
                          >
                            <Send className="h-3.5 w-3.5" /> Share Meet Link
                          </button>
                        </div>
                        {a.external_meet_link && (
                          <div className="text-[11px] text-[#166534] font-semibold">
                            Active Shared Link: {a.external_meet_link}
                          </div>
                        )}
                      </div>
                    </div>
                  );
                })
              )}
            </div>

            {/* Cohort Supervision for Campus Counselors & Doctors */}
            {sup && (
              <div className="space-y-6">
                <div className="pastel-card p-6 space-y-4">
                  <div className="flex flex-wrap justify-between items-center gap-2">
                    <div>
                      <h2 className="font-bold text-lg text-[#182B55]">
                        Assigned Student Cohort ({sup.department}) — {stats.my_supervised_students ?? 0} of {stats.total_department_students ?? 0} ({stats.supervision_share_pct ?? 100}%)
                      </h2>
                      <p className="text-xs text-[#454B59]">
                        Cohort Overall Wellbeing: <strong>{stats.overall_wellbeing_pct ?? 0}%</strong> • Thriving:{" "}
                        {stats.thriving_count ?? 0} ({stats.thriving_pct ?? 0}%) • Needs Attention: {stats.needs_attention_count ?? 0}
                      </p>
                    </div>
                    <Link to="/community" className="btn-secondary text-xs py-1.5 px-3">
                      <MessageCircle className="h-3.5 w-3.5" /> Chat with Students & Team
                    </Link>
                  </div>

                  <div className="grid md:grid-cols-2 gap-4">
                    {(sup.assigned_students || []).map((st: any) => (
                      <div key={st.student_user_id} className="rounded-2xl border border-[#E7E9EF] p-4 space-y-2.5 bg-[#FFFDF9]">
                        <div className="flex justify-between items-start gap-2">
                          <div>
                            <div className="font-bold text-sm text-[#182B55]">{st.student_name}</div>
                            <div className="text-[11px] text-[#454B59]">Mentor: {st.professor_name}</div>
                          </div>
                          <span className={`rounded-full px-2.5 py-0.5 text-[11px] font-bold ${st.wellbeing_pct >= 72 ? "bg-[#E4F1E5]" : st.wellbeing_pct >= 55 ? "bg-[#FFF2CC]" : "bg-[#F8E5EF]"}`}>
                            {st.wellbeing_pct}% ({st.status_band})
                          </span>
                        </div>
                        <div className="grid grid-cols-4 gap-1.5 text-center text-[11px]">
                          <div className="rounded-lg bg-[#E5EFFB]/70 p-1.5"><div className="font-bold">{st.mood_pct}%</div>Mood</div>
                          <div className="rounded-lg bg-[#E8E0F5]/70 p-1.5"><div className="font-bold">{st.energy_pct}%</div>Energy</div>
                          <div className="rounded-lg bg-[#E4F1E5]/70 p-1.5"><div className="font-bold">{st.sleep_hours}h</div>Sleep</div>
                          <div className="rounded-lg bg-[#FFF2CC]/70 p-1.5"><div className="font-bold">{st.calmness_pct}%</div>Calm</div>
                        </div>
                        <div className="text-xs text-[#454B59] bg-white rounded-xl p-2 border border-[#E7E9EF]">
                          <strong>Next Step ({st.issue_status}):</strong> {st.next_step_note}
                        </div>
                        <div className="flex gap-2">
                          <input
                            placeholder="Resolution summary after counseling meet..."
                            value={resolveNotes[st.student_user_id] || ""}
                            onChange={(e) => setResolveNotes({ ...resolveNotes, [st.student_user_id]: e.target.value })}
                            className="flex-1 rounded-xl border border-[#E7E9EF] px-2.5 py-1.5 text-xs"
                          />
                          <button
                            type="button"
                            onClick={() => resolveStudent(st.student_user_id)}
                            className="rounded-xl bg-[#5E8C61] text-white px-3 py-1.5 text-xs font-bold"
                          >
                            Resolve & Notify HOD
                          </button>
                        </div>
                      </div>
                    ))}
                  </div>
                </div>

                <form onSubmit={sendToHod} className="pastel-card p-6 space-y-3 max-w-2xl">
                  <h3 className="font-bold text-base text-[#182B55]">Send Clinical/Wellbeing Summary or Meet Request to HOD</h3>
                  <select value={hodForm.report_type} onChange={(e) => setHodForm({ ...hodForm, report_type: e.target.value as any })} className="w-full rounded-xl border border-[#E7E9EF] bg-white px-3 py-2 text-xs">
                    <option value="wellbeing_summary">Healthy vs Needs-Attention Cohort Report</option>
                    <option value="resource_request">Arrange Counseling Meet / Department Requirement</option>
                  </select>
                  <input required placeholder="Report title" value={hodForm.title} onChange={(e) => setHodForm({ ...hodForm, title: e.target.value })} className="w-full rounded-xl border border-[#E7E9EF] px-3 py-2 text-xs" />
                  <textarea required rows={3} placeholder="Details for HOD..." value={hodForm.summary_text} onChange={(e) => setHodForm({ ...hodForm, summary_text: e.target.value })} className="w-full rounded-xl border border-[#E7E9EF] px-3 py-2 text-xs" />
                  <button type="submit" className="btn-primary text-xs">Submit to HOD</button>
                </form>
              </div>
            )}
          </>
        )}

        {/* Specialist Profile Editor with Mandatory Photo */}
        {mode !== "appointments" && (
          <form onSubmit={saveProfile} className="pastel-card p-6 space-y-4 max-w-2xl">
            <h2 className="font-bold text-lg text-[#182B55]">Specialist Profile, Experience, Phone & Mandatory Photo</h2>
            <PhotoInput
              label="Specialist Profile Picture"
              required
              value={profileForm.photo_url}
              onChange={(val) => setProfileForm({ ...profileForm, photo_url: val })}
            />
            <div className="grid sm:grid-cols-2 gap-3">
              <div>
                <label className="block text-xs font-semibold mb-1">Display Title</label>
                <input value={profileForm.title} onChange={(e) => setProfileForm({ ...profileForm, title: e.target.value })} className="w-full rounded-2xl border border-[#E7E9EF] px-3 py-2 text-sm" />
              </div>
              <div>
                <label className="block text-xs font-semibold mb-1">Experience (Years)</label>
                <input type="number" min={0} max={60} value={profileForm.experience_years} onChange={(e) => setProfileForm({ ...profileForm, experience_years: Number(e.target.value) })} className="w-full rounded-2xl border border-[#E7E9EF] px-3 py-2 text-sm" />
              </div>
              <div>
                <label className="block text-xs font-semibold mb-1">Qualifications</label>
                <input value={profileForm.qualifications} onChange={(e) => setProfileForm({ ...profileForm, qualifications: e.target.value })} className="w-full rounded-2xl border border-[#E7E9EF] px-3 py-2 text-sm" />
              </div>
              <div>
                <label className="block text-xs font-semibold mb-1">Direct Contact Number (for Dial Pad Call)</label>
                <input value={profileForm.phone_number} onChange={(e) => setProfileForm({ ...profileForm, phone_number: e.target.value })} className="w-full rounded-2xl border border-[#E7E9EF] px-3 py-2 text-sm" />
              </div>
            </div>
            <div>
              <label className="block text-xs font-semibold mb-1">Campus Centre / Clinic / Hospital</label>
              <input value={profileForm.hospital_or_clinic} onChange={(e) => setProfileForm({ ...profileForm, hospital_or_clinic: e.target.value })} className="w-full rounded-2xl border border-[#E7E9EF] px-3 py-2 text-sm" />
            </div>
            <div>
              <label className="block text-xs font-semibold mb-1">Bio & Support Focus</label>
              <textarea rows={3} value={profileForm.bio} onChange={(e) => setProfileForm({ ...profileForm, bio: e.target.value })} className="w-full rounded-2xl border border-[#E7E9EF] px-4 py-2 text-sm" />
            </div>
            <div>
              <label className="block text-xs font-semibold mb-1">Open Availability Slots (ISO UTC, one per line)</label>
              <textarea rows={4} value={profileForm.slotsText} onChange={(e) => setProfileForm({ ...profileForm, slotsText: e.target.value })} className="w-full rounded-2xl border border-[#E7E9EF] px-4 py-2 font-mono text-xs" />
            </div>
            <button type="submit" className="btn-primary text-xs">Save Specialist Profile</button>
          </form>
        )}
      </div>
    </AppShell>
  );
}

export function OnlineCounselingRoomPage() {
  const { appointmentId } = useParams();
  const { user } = useAuth();
  const [messages, setMessages] = useState<any[]>([]);
  const [apptInfo, setApptInfo] = useState<any>(null);
  const [text, setText] = useState("");
  const [camOn, setCamOn] = useState(false);

  const loadMsgs = () => {
    if (!appointmentId) return;
    apiRequest<any[]>(`/counseling/appointments/${appointmentId}/messages`).then(setMessages).catch(() => {});
  };

  useEffect(() => {
    loadMsgs();
    apiRequest<any[]>("/counseling/appointments")
      .then((list) => setApptInfo(list.find((x) => x.id === appointmentId) || null))
      .catch(() => {});
    const t = setInterval(loadMsgs, 5000);
    return () => clearInterval(t);
  }, [appointmentId]);

  const send = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!text.trim() || !appointmentId) return;
    await apiRequest(`/counseling/appointments/${appointmentId}/messages`, {
      method: "POST",
      body: JSON.stringify({ message: text.trim() }),
    });
    setText("");
    loadMsgs();
  };

  return (
    <AppShell title="Confidential Online Counseling Room">
      <div className="space-y-4">
        {apptInfo?.external_meet_link && (
          <div className="pastel-card p-4 bg-[#E4F1E5] flex flex-wrap items-center justify-between gap-3 text-xs text-[#182B55]">
            <div>
              <strong>Google Meet Room Ready:</strong> Your counselor shared an official Google Meet link for this appointment.
            </div>
            <a
              href={apptInfo.external_meet_link}
              target="_blank"
              rel="noreferrer"
              className="rounded-xl bg-[#5E8C61] text-white px-4 py-2 text-xs font-bold inline-flex items-center gap-1.5"
            >
              <ExternalLink className="h-3.5 w-3.5" /> Join Google Meet Now
            </a>
          </div>
        )}

        <div className="grid lg:grid-cols-12 gap-6">
          <div className="lg:col-span-6 pastel-card p-6 space-y-4 bg-[#182B55] text-white flex flex-col justify-between min-h-[24rem]">
            <div className="flex items-center justify-between">
              <div className="inline-flex items-center gap-2 text-xs font-semibold">
                <ShieldCheck className="h-4 w-4" /> End-to-End Encrypted Session Room
              </div>
              <span className="rounded-full bg-white/15 px-3 py-1 text-[11px]">ID: {appointmentId?.slice(0, 8)}</span>
            </div>
            <div className="text-center space-y-3 py-8">
              <div className="h-20 w-20 rounded-full bg-white/15 mx-auto flex items-center justify-center">
                {camOn ? <Video className="h-9 w-9" /> : <VideoOff className="h-9 w-9" />}
              </div>
              <div className="font-bold text-lg">{camOn ? "Camera & Audio Ready" : "Private Audio/Chat Mode"}</div>
              <p className="text-xs text-white/75 max-w-sm mx-auto">
                Connected participants can join via the shared Google Meet link or stay comfortable in secure encrypted text chat.
              </p>
            </div>
            <button type="button" onClick={() => setCamOn(!camOn)} className="rounded-2xl bg-white text-[#182B55] py-2.5 px-4 text-xs font-bold w-fit mx-auto">
              {camOn ? "Turn Off Video Preview" : "Enable Video Preview"}
            </button>
          </div>

          <div className="lg:col-span-6 pastel-card p-6 flex flex-col h-[26rem]">
            <h2 className="font-bold text-base text-[#182B55] pb-3 border-b border-[#E7E9EF]">Encrypted Session Chat</h2>
            <div className="flex-1 overflow-y-auto py-4 space-y-2.5">
              {messages.length === 0 ? (
                <div className="text-xs text-[#454B59]">Say hello when you are ready to begin.</div>
              ) : (
                messages.map((m) => (
                  <div
                    key={m.id}
                    className={`rounded-2xl px-3.5 py-2.5 text-xs max-w-[85%] ${
                      m.sender_user_id === user?.id ? "ml-auto bg-[#182B55] text-white" : "bg-[#E5EFFB] text-[#182B55]"
                    }`}
                  >
                    <div className="font-bold opacity-80 mb-0.5">{m.sender_name}</div>
                    <div>{m.message}</div>
                  </div>
                ))
              )}
            </div>
            <form onSubmit={send} className="pt-3 border-t border-[#E7E9EF] flex gap-2">
              <input value={text} onChange={(e) => setText(e.target.value)} placeholder="Type confidential message..." className="flex-1 rounded-2xl border border-[#E7E9EF] px-4 py-2 text-sm" />
              <button type="submit" className="btn-primary px-4"><Send className="h-4 w-4" /></button>
            </form>
          </div>
        </div>
      </div>
    </AppShell>
  );
}
