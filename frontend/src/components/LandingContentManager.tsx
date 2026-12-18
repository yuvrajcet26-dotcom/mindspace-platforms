import React, { useEffect, useState } from "react";
import { Globe, Info, Mail, Megaphone, Phone, Pin, Plus, Save, Trash2 } from "lucide-react";
import { apiRequest } from "../api/client";

type EditorTab = "overall" | "about" | "contact";

export function LandingContentManager() {
  const [tab, setTab] = useState<EditorTab>("overall");
  const [notices, setNotices] = useState<any[]>([]);
  const [msg, setMsg] = useState<string | null>(null);
  const [err, setErr] = useState<string | null>(null);
  const [saving, setSaving] = useState(false);

  const [cfg, setCfg] = useState({
    hero_badge: "",
    hero_title: "",
    hero_tagline: "",
    hero_subtitle: "",
    about_title: "",
    about_description: "",
    about_email: "work64994@gmail.com",
    about_highlights_text: "",
    contact_title: "",
    contact_description: "",
    contact_email: "work64994@gmail.com",
    contact_phone: "+91 7262039577",
    helpline_text: "",
  });

  const [noticeForm, setNoticeForm] = useState({
    title: "",
    category: "Announcement" as "Announcement" | "Event" | "Notice" | "Urgent",
    message: "",
    is_pinned: true,
  });

  const loadAll = async () => {
    try {
      const [pub, nList] = await Promise.all([
        apiRequest<any>("/site/public"),
        apiRequest<any[]>("/site/admin/notices"),
      ]);
      const c = pub?.config || {};
      setCfg({
        hero_badge: c.hero_badge || "",
        hero_title: c.hero_title || "",
        hero_tagline: c.hero_tagline || "",
        hero_subtitle: c.hero_subtitle || "",
        about_title: c.about_title || "",
        about_description: c.about_description || "",
        about_email: c.about_email || "work64994@gmail.com",
        about_highlights_text: (c.about_highlights || []).join("\n"),
        contact_title: c.contact_title || "",
        contact_description: c.contact_description || "",
        contact_email: c.contact_email || "work64994@gmail.com",
        contact_phone: c.contact_phone || "+91 7262039577",
        helpline_text: c.helpline_text || "",
      });
      setNotices(nList || []);
    } catch (e: any) {
      setErr(e.message || "Could not load Landing Page CMS data.");
    }
  };

  useEffect(() => {
    loadAll();
  }, []);

  const saveConfig = async (e: React.FormEvent) => {
    e.preventDefault();
    setSaving(true);
    setMsg(null);
    setErr(null);
    try {
      await apiRequest("/site/admin/config", {
        method: "PATCH",
        body: JSON.stringify({
          hero_badge: cfg.hero_badge,
          hero_title: cfg.hero_title,
          hero_tagline: cfg.hero_tagline,
          hero_subtitle: cfg.hero_subtitle,
          about_title: cfg.about_title,
          about_description: cfg.about_description,
          about_email: cfg.about_email,
          about_highlights: cfg.about_highlights_text
            .split("\n")
            .map((s) => s.trim())
            .filter(Boolean),
          contact_title: cfg.contact_title,
          contact_description: cfg.contact_description,
          contact_email: cfg.contact_email,
          contact_phone: cfg.contact_phone,
          helpline_text: cfg.helpline_text,
        }),
      });
      setMsg("Landing page information saved! Public Landing, About Us & Contact Us pages updated live.");
      await loadAll();
    } catch (e: any) {
      setErr(e.message || "Could not save landing page settings.");
    } finally {
      setSaving(false);
    }
  };

  const publishNotice = async (e: React.FormEvent) => {
    e.preventDefault();
    setMsg(null);
    setErr(null);
    try {
      await apiRequest("/site/admin/notices", {
        method: "POST",
        body: JSON.stringify(noticeForm),
      });
      setMsg("Notice published to the Landing Page Notice Board!");
      setNoticeForm({ title: "", category: "Announcement", message: "", is_pinned: false });
      await loadAll();
    } catch (e: any) {
      setErr(e.message || "Could not publish notice.");
    }
  };

  const toggleNotice = async (n: any, field: "is_active" | "is_pinned") => {
    await apiRequest(`/site/admin/notices/${n.id}`, {
      method: "PATCH",
      body: JSON.stringify({ [field]: !n[field] }),
    });
    await loadAll();
  };

  const deleteNotice = async (id: string) => {
    await apiRequest(`/site/admin/notices/${id}`, { method: "DELETE" });
    setMsg("Notice deleted from Notice Board.");
    await loadAll();
  };

  return (
    <div className="grid lg:grid-cols-12 gap-6">
      {/* Left 7 Cols: 3-Button Easy Editor (Overall Info | About Us | Contact Us) */}
      <form onSubmit={saveConfig} className="lg:col-span-7 pastel-card p-6 bg-white space-y-4">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div>
            <h3 className="font-bold text-lg text-[#182B55] flex items-center gap-2">
              <Globe className="h-5 w-5 text-[#182B55]" /> Landing Page &amp; Public Site Editor
            </h3>
            <p className="text-xs text-[#454B59]">
              Choose one of the 3 options below to edit Overall Landing Page, About Us &amp; Email, or Contact Us Phone &amp; Email.
            </p>
          </div>
        </div>

        {/* Simple 3-Option Selector Buttons */}
        <div className="flex flex-wrap gap-2">
          <button
            type="button"
            onClick={() => setTab("overall")}
            className={`px-3.5 py-2 rounded-xl text-xs font-bold inline-flex items-center gap-1.5 border transition ${
              tab === "overall" ? "bg-[#182B55] text-white border-[#182B55]" : "bg-[#FAFBFD] border-[#E7E9EF] text-[#182B55]"
            }`}
          >
            <Globe className="h-3.5 w-3.5" /> 1. Overall Landing Page
          </button>
          <button
            type="button"
            onClick={() => setTab("about")}
            className={`px-3.5 py-2 rounded-xl text-xs font-bold inline-flex items-center gap-1.5 border transition ${
              tab === "about" ? "bg-[#182B55] text-white border-[#182B55]" : "bg-[#FAFBFD] border-[#E7E9EF] text-[#182B55]"
            }`}
          >
            <Info className="h-3.5 w-3.5" /> 2. About Us &amp; Email
          </button>
          <button
            type="button"
            onClick={() => setTab("contact")}
            className={`px-3.5 py-2 rounded-xl text-xs font-bold inline-flex items-center gap-1.5 border transition ${
              tab === "contact" ? "bg-[#182B55] text-white border-[#182B55]" : "bg-[#FAFBFD] border-[#E7E9EF] text-[#182B55]"
            }`}
          >
            <Phone className="h-3.5 w-3.5" /> 3. Contact Us (Phone &amp; Email)
          </button>
        </div>

        {msg && <div className="rounded-xl bg-[#E4F1E5] p-3 text-xs font-semibold text-[#166534]">{msg}</div>}
        {err && <div className="rounded-xl bg-[#F8E5EF] p-3 text-xs font-semibold text-[#9D174D]">{err}</div>}

        {tab === "overall" && (
          <div className="space-y-3 text-xs">
            <div>
              <label className="block font-bold text-[#182B55] mb-1">Top Hero Pill / Tagline Badge</label>
              <input
                required
                value={cfg.hero_badge}
                onChange={(e) => setCfg({ ...cfg, hero_badge: e.target.value })}
                className="w-full rounded-xl border border-[#E7E9EF] px-3 py-2"
              />
            </div>
            <div>
              <label className="block font-bold text-[#182B55] mb-1">Main Hero Headline</label>
              <input
                required
                value={cfg.hero_title}
                onChange={(e) => setCfg({ ...cfg, hero_title: e.target.value })}
                className="w-full rounded-xl border border-[#E7E9EF] px-3 py-2 font-semibold"
              />
            </div>
            <div>
              <label className="block font-bold text-[#182B55] mb-1">Hero Sub-Tagline</label>
              <input
                required
                value={cfg.hero_tagline}
                onChange={(e) => setCfg({ ...cfg, hero_tagline: e.target.value })}
                className="w-full rounded-xl border border-[#E7E9EF] px-3 py-2"
              />
            </div>
            <div>
              <label className="block font-bold text-[#182B55] mb-1">Hero Supporting Description</label>
              <textarea
                required
                rows={3}
                value={cfg.hero_subtitle}
                onChange={(e) => setCfg({ ...cfg, hero_subtitle: e.target.value })}
                className="w-full rounded-xl border border-[#E7E9EF] px-3 py-2"
              />
            </div>
          </div>
        )}

        {tab === "about" && (
          <div className="space-y-3 text-xs">
            <div>
              <label className="block font-bold text-[#182B55] mb-1">About Us Heading</label>
              <input
                required
                value={cfg.about_title}
                onChange={(e) => setCfg({ ...cfg, about_title: e.target.value })}
                className="w-full rounded-xl border border-[#E7E9EF] px-3 py-2 font-semibold"
              />
            </div>
            <div>
              <label className="block font-bold text-[#182B55] mb-1">About Us Email Address</label>
              <div className="relative">
                <Mail className="h-3.5 w-3.5 text-[#454B59] absolute left-3 top-2.5" />
                <input
                  required
                  type="email"
                  value={cfg.about_email}
                  onChange={(e) => setCfg({ ...cfg, about_email: e.target.value })}
                  className="w-full rounded-xl border border-[#E7E9EF] pl-8 pr-3 py-2"
                />
              </div>
            </div>
            <div>
              <label className="block font-bold text-[#182B55] mb-1">About Us Main Text</label>
              <textarea
                required
                rows={4}
                value={cfg.about_description}
                onChange={(e) => setCfg({ ...cfg, about_description: e.target.value })}
                className="w-full rounded-xl border border-[#E7E9EF] px-3 py-2"
              />
            </div>
            <div>
              <label className="block font-bold text-[#182B55] mb-1">What MindSpace Gives You (One bullet per line)</label>
              <textarea
                rows={4}
                value={cfg.about_highlights_text}
                onChange={(e) => setCfg({ ...cfg, about_highlights_text: e.target.value })}
                className="w-full rounded-xl border border-[#E7E9EF] px-3 py-2 font-mono text-[11px]"
              />
            </div>
          </div>
        )}

        {tab === "contact" && (
          <div className="space-y-3 text-xs">
            <div>
              <label className="block font-bold text-[#182B55] mb-1">Contact Us Heading</label>
              <input
                required
                value={cfg.contact_title}
                onChange={(e) => setCfg({ ...cfg, contact_title: e.target.value })}
                className="w-full rounded-xl border border-[#E7E9EF] px-3 py-2 font-semibold"
              />
            </div>
            <div className="grid sm:grid-cols-2 gap-3">
              <div>
                <label className="block font-bold text-[#182B55] mb-1">Contact Email Address</label>
                <input
                  required
                  type="email"
                  value={cfg.contact_email}
                  onChange={(e) => setCfg({ ...cfg, contact_email: e.target.value })}
                  className="w-full rounded-xl border border-[#E7E9EF] px-3 py-2"
                />
              </div>
              <div>
                <label className="block font-bold text-[#182B55] mb-1">Contact Mobile / Phone Number</label>
                <input
                  required
                  value={cfg.contact_phone}
                  onChange={(e) => setCfg({ ...cfg, contact_phone: e.target.value })}
                  placeholder="+91 7262039577"
                  className="w-full rounded-xl border border-[#E7E9EF] px-3 py-2 font-mono font-bold text-[#182B55]"
                />
              </div>
            </div>
            <div>
              <label className="block font-bold text-[#182B55] mb-1">Contact Description</label>
              <textarea
                required
                rows={2}
                value={cfg.contact_description}
                onChange={(e) => setCfg({ ...cfg, contact_description: e.target.value })}
                className="w-full rounded-xl border border-[#E7E9EF] px-3 py-2"
              />
            </div>
          </div>
        )}

        <button type="submit" disabled={saving} className="btn-primary text-xs inline-flex items-center gap-1.5">
          <Save className="h-3.5 w-3.5" /> {saving ? "Saving..." : "Save Public Website Info"}
        </button>
      </form>

      {/* Right 5 Cols: Official Admin Notice Board Publisher */}
      <div className="lg:col-span-5 pastel-card p-6 bg-[#FFFDF9] space-y-4">
        <div>
          <h3 className="font-bold text-lg text-[#182B55] flex items-center gap-2">
            <Megaphone className="h-5 w-5 text-[#92400E]" /> Admin Notice Board Publisher
          </h3>
          <p className="text-xs text-[#454B59]">
            Publish live announcements and notices directly onto the public Landing Page Notice Board.
          </p>
        </div>

        <form onSubmit={publishNotice} className="rounded-2xl bg-[#FFF2CC]/45 border border-[#E7E9EF] p-4 space-y-2.5 text-xs">
          <input
            required
            placeholder="Notice Headline *"
            value={noticeForm.title}
            onChange={(e) => setNoticeForm({ ...noticeForm, title: e.target.value })}
            className="w-full rounded-xl border border-[#E7E9EF] bg-white px-3 py-2 font-semibold"
          />
          <div className="grid grid-cols-2 gap-2">
            <select
              value={noticeForm.category}
              onChange={(e) => setNoticeForm({ ...noticeForm, category: e.target.value as any })}
              className="rounded-xl border border-[#E7E9EF] bg-white px-2.5 py-2"
            >
              <option value="Announcement">Announcement</option>
              <option value="Event">Event</option>
              <option value="Notice">Notice</option>
              <option value="Urgent">Urgent</option>
            </select>
            <label className="inline-flex items-center gap-2 bg-white rounded-xl border border-[#E7E9EF] px-3 py-2 font-semibold text-[#182B55]">
              <input
                type="checkbox"
                checked={noticeForm.is_pinned}
                onChange={(e) => setNoticeForm({ ...noticeForm, is_pinned: e.target.checked })}
              />
              Pin Notice
            </label>
          </div>
          <textarea
            required
            rows={2}
            placeholder="Write notice message for students & colleges..."
            value={noticeForm.message}
            onChange={(e) => setNoticeForm({ ...noticeForm, message: e.target.value })}
            className="w-full rounded-xl border border-[#E7E9EF] bg-white px-3 py-2"
          />
          <button type="submit" className="btn-primary text-xs w-full justify-center">
            <Plus className="h-3.5 w-3.5" /> Publish Notice Live
          </button>
        </form>

        <div className="space-y-2 max-h-72 overflow-y-auto pr-1 text-xs">
          {notices.length === 0 ? (
            <p className="text-[#454B59]">No notices created yet.</p>
          ) : (
            notices.map((n) => (
              <div key={n.id} className="rounded-xl border border-[#E7E9EF] bg-white p-3 space-y-1.5">
                <div className="flex items-start justify-between gap-2">
                  <div className="font-bold text-[#182B55]">
                    {n.is_pinned && <Pin className="h-3 w-3 inline mr-1 text-[#9D174D]" />}
                    {n.title}
                  </div>
                  <span className="rounded-full bg-[#E8E0F5] px-2 py-0.5 text-[10px] font-bold shrink-0">
                    {n.category}
                  </span>
                </div>
                <p className="text-[#454B59] text-[11px]">{n.message}</p>
                <div className="flex flex-wrap items-center justify-between gap-2 pt-1 text-[10px]">
                  <span className="text-[#454B59]">By {n.author_name}</span>
                  <div className="flex items-center gap-1.5">
                    <button
                      type="button"
                      onClick={() => toggleNotice(n, "is_pinned")}
                      className="rounded-lg bg-[#FFF2CC] px-2 py-1 font-bold text-[#92400E]"
                    >
                      {n.is_pinned ? "Unpin" : "Pin"}
                    </button>
                    <button
                      type="button"
                      onClick={() => toggleNotice(n, "is_active")}
                      className={`rounded-lg px-2 py-1 font-bold ${
                        n.is_active ? "bg-[#E4F1E5] text-[#166534]" : "bg-[#E7E9EF] text-[#454B59]"
                      }`}
                    >
                      {n.is_active ? "Published" : "Hidden"}
                    </button>
                    <button
                      type="button"
                      onClick={() => deleteNotice(n.id)}
                      className="rounded-lg bg-[#F8E5EF] p-1 text-[#9D174D]"
                      title="Delete Notice"
                    >
                      <Trash2 className="h-3 w-3" />
                    </button>
                  </div>
                </div>
              </div>
            ))
          )}
        </div>
      </div>
    </div>
  );
}
