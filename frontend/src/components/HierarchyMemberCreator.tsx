import React, { useState } from "react";
import { UserPlus } from "lucide-react";
import { apiRequest } from "../api/client";
import { PhotoInput } from "./PhotoInput";

export interface HierarchyRoleOption {
  value: string;
  label: string;
}

export function HierarchyMemberCreator({
  allowedRoles,
  defaultRole,
  defaultClass = "SY-Comp-A",
  title,
  subtitle,
  onCreated,
}: {
  allowedRoles: HierarchyRoleOption[];
  defaultRole: string;
  defaultClass?: string;
  title: string;
  subtitle?: string;
  onCreated?: () => void;
}) {
  const [form, setForm] = useState({
    full_name: "",
    username: "",
    email: "",
    password: "",
    role: defaultRole,
    photo_url: "",
    phone_number: "+91-98200-00001",
    department: "Computer Engineering",
    mentoring_class: defaultClass,
    org_subrole: defaultRole,
    experience_years: 5,
    qualifications: "",
    bio: "",
  });
  const [submitting, setSubmitting] = useState(false);
  const [notice, setNotice] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const needsPhoto = ["professor", "counselor", "doctor", "hod", "principal"].includes(form.role);

  const handleCreate = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setNotice(null);
    if (needsPhoto && (!form.photo_url.trim() || form.photo_url.trim().length < 5)) {
      setError(`Profile photo is mandatory when creating a ${form.role.toUpperCase()} account.`);
      return;
    }
    setSubmitting(true);
    try {
      const cleanUsername = form.username.trim()
        ? form.username.trim().toLowerCase().replace(/\s+/g, "_").replace(/[^a-zA-Z0-9_.-]/g, "_")
        : null;
      const res = await apiRequest<any>("/organizations/staff", {
        method: "POST",
        body: JSON.stringify({
          full_name: form.full_name.trim(),
          username: cleanUsername,
          email: form.email.trim().toLowerCase(),
          password: form.password.trim() || null,
          role: form.role,
          photo_url: form.photo_url.trim() || null,
          phone_number: (form.phone_number || "+91-98200-00001").trim(),
          department: (form.department || "Computer Engineering").trim(),
          mentoring_class: ["professor", "mentor", "student"].includes(form.role) ? form.mentoring_class : null,
          org_subrole: form.org_subrole || form.role,
          experience_years: Number(form.experience_years) || 5,
          qualifications: form.qualifications.trim() || "Verified Campus Member",
          bio: form.bio.trim() || `${form.role.toUpperCase()} — ${form.department}`,
        }),
      });
      setNotice(
        `Created ${res.full_name} (${res.role.replace(/_/g, " ")})! MindSpace ID: ${res.application_id} • Role Code: ${res.role_code || "Issued"} • Default Password: ${res.default_password} (also emailed).`
      );
      setForm((prev) => ({
        ...prev,
        full_name: "",
        username: "",
        email: "",
        password: "",
        photo_url: "",
        bio: "",
      }));
      onCreated?.();
    } catch (err: any) {
      setError(err.message || "Could not create member account.");
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <form onSubmit={handleCreate} className="pastel-card p-6 space-y-4 bg-[#E5EFFB]/40 border border-[#E7E9EF]">
      <div>
        <h3 className="font-bold text-lg text-[#182B55] flex items-center gap-2">
          <UserPlus className="h-5 w-5" /> {title}
        </h3>
        {subtitle && <p className="text-xs text-[#454B59] mt-0.5">{subtitle}</p>}
      </div>

      {notice && <div className="rounded-2xl bg-[#E4F1E5] p-3.5 text-xs font-semibold text-[#166534]">{notice}</div>}
      {error && <div className="rounded-2xl bg-[#F8E5EF] p-3.5 text-xs font-semibold text-[#9D174D]">{error}</div>}

      <div className="grid sm:grid-cols-2 lg:grid-cols-4 gap-3 text-sm">
        <select
          value={form.role}
          onChange={(e) => setForm({ ...form, role: e.target.value, org_subrole: e.target.value })}
          className="rounded-xl border border-[#E7E9EF] bg-white px-3 py-2 font-semibold text-[#182B55]"
        >
          {allowedRoles.map((r) => (
            <option key={r.value} value={r.value}>
              {r.label}
            </option>
          ))}
        </select>
        <input
          required
          placeholder="Full Name *"
          value={form.full_name}
          onChange={(e) => setForm({ ...form, full_name: e.target.value })}
          className="rounded-xl border border-[#E7E9EF] bg-white px-3 py-2"
        />
        <input
          required
          type="email"
          placeholder="Official / Student Email *"
          value={form.email}
          onChange={(e) => setForm({ ...form, email: e.target.value })}
          className="rounded-xl border border-[#E7E9EF] bg-white px-3 py-2"
        />
        <input
          required
          placeholder="Department (e.g. CSE / IT)"
          value={form.department}
          onChange={(e) => setForm({ ...form, department: e.target.value })}
          className="rounded-xl border border-[#E7E9EF] bg-white px-3 py-2"
        />
        <input
          placeholder="User ID (Auto MindSpace ID if blank)"
          value={form.username}
          onChange={(e) => setForm({ ...form, username: e.target.value })}
          className="rounded-xl border border-[#E7E9EF] bg-white px-3 py-2"
        />
        <input
          type="password"
          placeholder="Initial Password (Auto if blank)"
          value={form.password}
          onChange={(e) => setForm({ ...form, password: e.target.value })}
          className="rounded-xl border border-[#E7E9EF] bg-white px-3 py-2"
        />
        <input
          placeholder="Phone Number"
          value={form.phone_number}
          onChange={(e) => setForm({ ...form, phone_number: e.target.value })}
          className="rounded-xl border border-[#E7E9EF] bg-white px-3 py-2"
        />
        {["professor", "mentor", "student"].includes(form.role) ? (
          <input
            placeholder={form.role === "student" ? "Class / Batch (e.g. SY-CSE-A)" : "Mentoring Class (e.g. TE-CSE-A)"}
            value={form.mentoring_class}
            onChange={(e) => setForm({ ...form, mentoring_class: e.target.value })}
            className="rounded-xl border border-[#E7E9EF] bg-white px-3 py-2"
          />
        ) : (
          <input
            placeholder="Qualifications / Designation"
            value={form.qualifications}
            onChange={(e) => setForm({ ...form, qualifications: e.target.value })}
            className="rounded-xl border border-[#E7E9EF] bg-white px-3 py-2"
          />
        )}
      </div>

      <PhotoInput
        label={needsPhoto ? `Mandatory Profile Photo (${form.role.toUpperCase()})` : "Profile Photo (Optional for Students)"}
        required={needsPhoto}
        value={form.photo_url}
        onChange={(val) => setForm({ ...form, photo_url: val })}
      />

      <button type="submit" disabled={submitting} className="btn-primary text-xs py-2.5 px-5">
        <UserPlus className="h-4 w-4" />
        {submitting ? "Creating & Sending Credentials..." : `Create ${form.role.replace(/_/g, " ").toUpperCase()} Account`}
      </button>
    </form>
  );
}
