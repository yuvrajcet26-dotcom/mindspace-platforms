import React, { useEffect, useState } from "react";
import { Crown, Edit3, Plus, ShieldCheck, Trash2, UserCheck, Users, X } from "lucide-react";
import { apiRequest } from "../api/client";
import { UserProfile } from "../context/AuthContext";
import { PhotoInput } from "./PhotoInput";

interface TeamMemberItem {
  user_id: string;
  full_name: string;
  designation: string;
  role: "app_admin" | "counselor" | "doctor" | "professor" | "mentor";
  is_primary_owner: boolean;
  email: string;
  username: string;
  application_id: string;
  mobile_number?: string | null;
  profile_photo_url?: string | null;
  availability_status: string;
  is_active: boolean;
}

const TEAM_ROLE_OPTIONS = [
  { value: "app_admin", label: "Administration Owner (Full Owner Portal)" },
  { value: "counselor", label: "Application Support Counselor" },
  { value: "doctor", label: "Application Support Doctor" },
  { value: "professor", label: "Application Support Professor" },
  { value: "mentor", label: "Application Support Mentor" },
];

export function AppTeamManagementSection({
  currentUser,
  onChanged,
}: {
  currentUser: UserProfile | null;
  onChanged: () => Promise<void>;
}) {
  const [members, setMembers] = useState<TeamMemberItem[]>([]);
  const [showAdd, setShowAdd] = useState(false);
  const [editingId, setEditingId] = useState<string | null>(null);
  const [confirmRemoveId, setConfirmRemoveId] = useState<string | null>(null);
  const [msg, setMsg] = useState<string | null>(null);
  const [err, setErr] = useState<string | null>(null);

  const [newForm, setNewForm] = useState({
    full_name: "",
    designation: "Application Counselor",
    username: "",
    email: "",
    role: "counselor" as TeamMemberItem["role"],
    mobile_number: "+91-98200-00001",
    photo_url: "",
    password: "",
  });

  const [editForm, setEditForm] = useState({
    full_name: "",
    designation: "",
    username: "",
    email: "",
    role: "counselor" as TeamMemberItem["role"],
    mobile_number: "",
    availability_status: "available",
    is_active: true,
    new_password: "",
    profile_photo_url: "",
  });

  const isPrimaryOwner = Boolean(currentUser?.is_primary_owner || currentUser?.id === "user-app-yuvraj");

  const loadTeam = async () => {
    try {
      const list = await apiRequest<TeamMemberItem[]>("/organizations/app-admin/team");
      setMembers(list || []);
    } catch (e: any) {
      setErr(e.message || "Could not load application team list.");
    }
  };

  useEffect(() => {
    loadTeam();
  }, []);

  const handleCreate = async (e: React.FormEvent) => {
    e.preventDefault();
    setErr(null);
    setMsg(null);
    try {
      const res = await apiRequest<TeamMemberItem & { temporary_password?: string }>("/organizations/app-admin/team", {
        method: "POST",
        body: JSON.stringify(newForm),
      });
      setMsg(
        `Added ${res.full_name} (${res.designation} — ${res.role}). Username: ${res.username} • ID: ${res.application_id} • Email: ${res.email} • Temporary Password: ${res.temporary_password}`
      );
      setNewForm({
        full_name: "",
        designation: "Application Counselor",
        username: "",
        email: "",
        role: "counselor",
        mobile_number: "+91-98200-00001",
        photo_url: "",
        password: "",
      });
      setShowAdd(false);
      await loadTeam();
      await onChanged();
    } catch (e: any) {
      setErr(e.message || "Could not add application team member.");
    }
  };

  const startEdit = (m: TeamMemberItem) => {
    setEditingId(m.user_id);
    setErr(null);
    setMsg(null);
    setEditForm({
      full_name: m.full_name,
      designation: m.designation,
      username: m.username,
      email: m.email,
      role: m.role,
      mobile_number: m.mobile_number || "",
      availability_status: m.availability_status || "available",
      is_active: m.is_active,
      new_password: "",
      profile_photo_url: m.profile_photo_url || "",
    });
  };

  const handleSaveEdit = async (e: React.FormEvent, member: TeamMemberItem) => {
    e.preventDefault();
    setErr(null);
    setMsg(null);
    try {
      const payload: Record<string, any> = {
        full_name: editForm.full_name,
        designation: editForm.designation,
        username: editForm.username,
        email: editForm.email,
        mobile_number: editForm.mobile_number,
        availability_status: editForm.availability_status,
        is_active: editForm.is_active,
        profile_photo_url: editForm.profile_photo_url,
      };
      if (isPrimaryOwner && !member.is_primary_owner) {
        payload.role = editForm.role;
      }
      if (editForm.new_password.trim()) {
        payload.new_password = editForm.new_password.trim();
      }
      const updated = await apiRequest<TeamMemberItem>(`/organizations/app-admin/team/${member.user_id}`, {
        method: "PATCH",
        body: JSON.stringify(payload),
      });
      setMsg(`Updated ${updated.full_name} — ${updated.designation} (${updated.role}).`);
      setEditingId(null);
      await loadTeam();
      await onChanged();
    } catch (e: any) {
      setErr(e.message || "Could not update team member.");
    }
  };

  const handleRemove = async (member: TeamMemberItem) => {
    setErr(null);
    setMsg(null);
    try {
      await apiRequest(`/organizations/app-admin/team/${member.user_id}`, { method: "DELETE" });
      setConfirmRemoveId(null);
      setMsg(`Removed ${member.full_name} from the Application Team.`);
      await loadTeam();
      await onChanged();
    } catch (e: any) {
      setErr(e.message || "Could not remove team member.");
    }
  };

  return (
    <div className="pastel-card p-6 bg-white space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h3 className="font-bold text-lg text-[#182B55] flex items-center gap-2">
            <Users className="h-5 w-5 text-[#182B55]" /> Application Team &amp; Administrator Owner Portal Access ({members.length})
          </h3>
          <p className="text-xs text-[#454B59] mt-0.5">
            {isPrimaryOwner
              ? "Primary Administration Owner Controls Active — Add new members, update any team member's name or designation, reset passwords, and change other Administrator Owners."
              : "Co-Administration Owner View — Update Counselors, Doctors & Professors. Changing other Administrator Owners is restricted to the Primary Administration Owner."}
          </p>
        </div>
        <button
          type="button"
          onClick={() => setShowAdd(!showAdd)}
          className="btn-primary text-xs inline-flex items-center gap-1.5"
        >
          {showAdd ? <X className="h-3.5 w-3.5" /> : <Plus className="h-3.5 w-3.5" />}
          {showAdd ? "Close Form" : "Add Team Member / Owner"}
        </button>
      </div>

      {msg && <div className="rounded-2xl bg-[#E4F1E5] p-3.5 text-xs font-semibold text-[#166534]">{msg}</div>}
      {err && <div className="rounded-2xl bg-[#F8E5EF] p-3.5 text-xs font-semibold text-[#9D174D]">{err}</div>}

      {showAdd && (
        <form onSubmit={handleCreate} className="rounded-2xl border border-[#B8A4D9] bg-[#E8E0F5]/35 p-5 space-y-3 text-xs">
          <div className="font-bold text-sm text-[#182B55]">Add New Application Team Member or Administrator Owner</div>
          <div className="grid sm:grid-cols-3 gap-3">
            <input
              required
              placeholder="Full Name *"
              value={newForm.full_name}
              onChange={(e) => setNewForm({ ...newForm, full_name: e.target.value })}
              className="rounded-xl border border-[#E7E9EF] bg-white px-3 py-2"
            />
            <input
              required
              placeholder="Designation (e.g. Administration Owner, Senior Counselor) *"
              value={newForm.designation}
              onChange={(e) => setNewForm({ ...newForm, designation: e.target.value })}
              className="rounded-xl border border-[#E7E9EF] bg-white px-3 py-2"
            />
            <input
              type="email"
              required
              placeholder="Email Address *"
              value={newForm.email}
              onChange={(e) => setNewForm({ ...newForm, email: e.target.value })}
              className="rounded-xl border border-[#E7E9EF] bg-white px-3 py-2"
            />
            <input
              placeholder="Username (blank = name@mindspace_role)"
              value={newForm.username}
              onChange={(e) => setNewForm({ ...newForm, username: e.target.value })}
              className="rounded-xl border border-[#E7E9EF] bg-white px-3 py-2"
            />
            <select
              value={newForm.role}
              onChange={(e) => setNewForm({ ...newForm, role: e.target.value as TeamMemberItem["role"] })}
              className="rounded-xl border border-[#E7E9EF] bg-white px-3 py-2 font-semibold text-[#182B55]"
            >
              {TEAM_ROLE_OPTIONS.filter((opt) => isPrimaryOwner || opt.value !== "app_admin").map((opt) => (
                <option key={opt.value} value={opt.value}>
                  {opt.label}
                </option>
              ))}
            </select>
            <input
              placeholder="Mobile Number"
              value={newForm.mobile_number}
              onChange={(e) => setNewForm({ ...newForm, mobile_number: e.target.value })}
              className="rounded-xl border border-[#E7E9EF] bg-white px-3 py-2"
            />
            <input
              type="password"
              minLength={8}
              placeholder="Initial Password (leave blank to auto-generate)"
              value={newForm.password}
              onChange={(e) => setNewForm({ ...newForm, password: e.target.value })}
              className="rounded-xl border border-[#E7E9EF] bg-white px-3 py-2"
            />
          </div>
          <PhotoInput
            label="Team Member Photo (Optional)"
            value={newForm.photo_url}
            onChange={(val) => setNewForm({ ...newForm, photo_url: val })}
          />
          <button type="submit" className="btn-primary text-xs">
            Create Team Member &amp; Issue Credentials
          </button>
        </form>
      )}

      <div className="grid md:grid-cols-2 gap-4">
        {members.map((m) => {
          const isEditing = editingId === m.user_id;
          const canEditMember = isPrimaryOwner || m.role !== "app_admin" || m.user_id === currentUser?.id;
          const canChangeOwnerRole = isPrimaryOwner && !m.is_primary_owner;
          const canRemove =
            !m.is_primary_owner &&
            m.user_id !== currentUser?.id &&
            (isPrimaryOwner || m.role !== "app_admin");

          return (
            <div key={m.user_id} className="rounded-2xl border border-[#E7E9EF] bg-[#FAFBFD] p-4 space-y-3 text-xs">
              <div className="flex items-start justify-between gap-3">
                <div className="flex items-start gap-3 min-w-0">
                  <img
                    src={m.profile_photo_url || "/assets/team/counselor_meera.png"}
                    alt={m.full_name}
                    className="h-12 w-12 rounded-xl object-cover border border-[#E7E9EF] bg-white shrink-0"
                  />
                  <div className="min-w-0 space-y-0.5">
                    <div className="flex flex-wrap items-center gap-1.5">
                      <span className="font-bold text-sm text-[#182B55]">{m.full_name}</span>
                      {m.is_primary_owner && (
                        <span className="inline-flex items-center gap-1 rounded-full bg-[#FFF2CC] px-2 py-0.5 text-[10px] font-bold text-[#92400E]">
                          <Crown className="h-3 w-3" /> Primary Owner
                        </span>
                      )}
                      {m.role === "app_admin" && !m.is_primary_owner && (
                        <span className="inline-flex items-center gap-1 rounded-full bg-[#E8E0F5] px-2 py-0.5 text-[10px] font-bold text-[#182B55]">
                          <ShieldCheck className="h-3 w-3" /> Admin Owner
                        </span>
                      )}
                    </div>
                    <div className="font-semibold text-[#5E8C61]">{m.designation}</div>
                    <div className="text-[11px] text-[#454B59] break-all">
                      Username: <span className="font-mono font-bold text-[#182B55]">{m.username}</span> • ID: <span className="font-mono">{m.application_id}</span>
                    </div>
                    <div className="text-[11px] text-[#454B59] break-all">
                      Email: {m.email}
                    </div>
                    <div className="text-[11px] text-[#454B59]">
                      Role: <span className="font-semibold capitalize">{m.role.replace("_", " ")}</span> •{" "}
                      {m.mobile_number || "No mobile"} • Status:{" "}
                      <span className={m.is_active ? "text-[#166534] font-bold" : "text-[#9D174D] font-bold"}>
                        {m.is_active ? "Active" : "Suspended"}
                      </span>
                    </div>
                  </div>
                </div>

                <div className="flex items-center gap-1 shrink-0">
                  {canEditMember && (
                    <button
                      type="button"
                      onClick={() => (isEditing ? setEditingId(null) : startEdit(m))}
                      className="rounded-xl bg-[#E5EFFB] px-2.5 py-1.5 text-[11px] font-bold text-[#182B55] inline-flex items-center gap-1"
                    >
                      <Edit3 className="h-3 w-3" /> {isEditing ? "Close" : "Edit"}
                    </button>
                  )}
                  {canRemove &&
                    (confirmRemoveId === m.user_id ? (
                      <div className="flex items-center gap-1">
                        <button
                          type="button"
                          onClick={() => handleRemove(m)}
                          className="rounded-xl bg-[#9D174D] text-white px-2 py-1 text-[10px] font-bold"
                        >
                          Confirm
                        </button>
                        <button
                          type="button"
                          onClick={() => setConfirmRemoveId(null)}
                          className="rounded-xl bg-white border px-2 py-1 text-[10px]"
                        >
                          No
                        </button>
                      </div>
                    ) : (
                      <button
                        type="button"
                        onClick={() => setConfirmRemoveId(m.user_id)}
                        className="rounded-xl bg-[#F8E5EF] p-1.5 text-[#9D174D]"
                        title="Remove member"
                      >
                        <Trash2 className="h-3.5 w-3.5" />
                      </button>
                    ))}
                </div>
              </div>

              {isEditing && (
                <form onSubmit={(e) => handleSaveEdit(e, m)} className="pt-3 border-t border-[#E7E9EF] space-y-2.5 bg-white rounded-xl p-3">
                  <div className="grid sm:grid-cols-2 gap-2">
                    <div>
                      <label className="block text-[10px] font-bold text-[#454B59] mb-0.5">Full Name</label>
                      <input
                        required
                        value={editForm.full_name}
                        onChange={(e) => setEditForm({ ...editForm, full_name: e.target.value })}
                        className="w-full rounded-xl border border-[#E7E9EF] px-2.5 py-1.5"
                      />
                    </div>
                    <div>
                      <label className="block text-[10px] font-bold text-[#454B59] mb-0.5">Designation</label>
                      <input
                        required
                        value={editForm.designation}
                        onChange={(e) => setEditForm({ ...editForm, designation: e.target.value })}
                        className="w-full rounded-xl border border-[#E7E9EF] px-2.5 py-1.5"
                      />
                    </div>
                    <div>
                      <label className="block text-[10px] font-bold text-[#454B59] mb-0.5">Username (@mindspace_* rule)</label>
                      <input
                        required
                        value={editForm.username}
                        onChange={(e) => setEditForm({ ...editForm, username: e.target.value })}
                        className="w-full rounded-xl border border-[#E7E9EF] px-2.5 py-1.5 font-mono"
                      />
                    </div>
                    <div>
                      <label className="block text-[10px] font-bold text-[#454B59] mb-0.5">Email</label>
                      <input
                        required
                        type="email"
                        value={editForm.email}
                        onChange={(e) => setEditForm({ ...editForm, email: e.target.value })}
                        className="w-full rounded-xl border border-[#E7E9EF] px-2.5 py-1.5"
                      />
                    </div>
                    <div>
                      <label className="block text-[10px] font-bold text-[#454B59] mb-0.5">Mobile Number</label>
                      <input
                        value={editForm.mobile_number}
                        onChange={(e) => setEditForm({ ...editForm, mobile_number: e.target.value })}
                        className="w-full rounded-xl border border-[#E7E9EF] px-2.5 py-1.5"
                      />
                    </div>
                    <div>
                      <label className="block text-[10px] font-bold text-[#454B59] mb-0.5">
                        Role / Admin Owner Access {m.is_primary_owner ? "(Locked Primary Owner)" : ""}
                      </label>
                      <select
                        disabled={!canChangeOwnerRole}
                        value={editForm.role}
                        onChange={(e) => setEditForm({ ...editForm, role: e.target.value as TeamMemberItem["role"] })}
                        className="w-full rounded-xl border border-[#E7E9EF] px-2.5 py-1.5 disabled:bg-[#F3F4F6]"
                      >
                        {TEAM_ROLE_OPTIONS.map((opt) => (
                          <option key={opt.value} value={opt.value}>
                            {opt.label}
                          </option>
                        ))}
                      </select>
                    </div>
                    <div>
                      <label className="block text-[10px] font-bold text-[#454B59] mb-0.5">Reset Password (Optional)</label>
                      <input
                        type="password"
                        minLength={8}
                        placeholder="Leave blank to keep current"
                        value={editForm.new_password}
                        onChange={(e) => setEditForm({ ...editForm, new_password: e.target.value })}
                        className="w-full rounded-xl border border-[#E7E9EF] px-2.5 py-1.5"
                      />
                    </div>
                  </div>
                  <div className="flex flex-wrap items-center justify-between gap-2 pt-1">
                    {!m.is_primary_owner ? (
                      <label className="inline-flex items-center gap-2 font-semibold text-[#182B55]">
                        <input
                          type="checkbox"
                          checked={editForm.is_active}
                          onChange={(e) => setEditForm({ ...editForm, is_active: e.target.checked })}
                        />
                        Account Active (Allow Sign In)
                      </label>
                    ) : (
                      <span className="text-[11px] font-semibold text-[#5E8C61] inline-flex items-center gap-1">
                        <UserCheck className="h-3.5 w-3.5" /> Primary Owner Account Always Active
                      </span>
                    )}
                    <button type="submit" className="btn-primary py-1.5 px-4 text-xs">
                      Save Team Changes
                    </button>
                  </div>
                </form>
              )}
            </div>
          );
        })}
      </div>
    </div>
  );
}
