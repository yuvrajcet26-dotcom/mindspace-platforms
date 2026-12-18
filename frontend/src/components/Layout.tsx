import React, { useEffect, useState } from "react";
import { Link, NavLink, useNavigate } from "react-router-dom";
import {
  Activity,
  Bell,
  BookOpen,
  Building2,
  Calendar,
  ClipboardCheck,
  Globe,
  LayoutDashboard,
  LogOut,
  Menu,
  MessageCircleHeart,
  Settings,
  ShieldCheck,
  Sparkles,
  Users,
  X,
} from "lucide-react";
import { apiRequest } from "../api/client";
import { useAuth } from "../context/AuthContext";
import { useLanguage } from "../context/LanguageContext";
import { AuthTab } from "./AccountAccessModal";
import { BrandLogo } from "./BrandLogo";
import { CalmiFloatingWidget } from "./CalmiFloatingWidget";

export function PublicLayout({
  children,
  onOpenAuth,
}: {
  children: React.ReactNode;
  onOpenAuth?: (tab: AuthTab) => void;
}) {
  const { language, setLanguage, t } = useLanguage();
  const { user, logout } = useAuth();
  const navigate = useNavigate();
  const [mobileOpen, setMobileOpen] = useState(false);
  const [footerContact, setFooterContact] = useState({ email: "work64994@gmail.com", phone: "+91 7262039577" });

  useEffect(() => {
    apiRequest<any>("/site/public")
      .then((res) => {
        if (res?.config) {
          setFooterContact({
            email: res.config.contact_email || "work64994@gmail.com",
            phone: res.config.contact_phone || "+91 7262039577",
          });
        }
      })
      .catch(() => {});
  }, []);

  const navItems = [
    { to: "/", label: t("navHome") },
    { to: "/about", label: t("navAbout") },
    { to: "/features", label: t("navFeatures") },
    { to: "/how-it-works", label: t("navHowItWorks") },
    { to: "/resources", label: t("navResources") },
    { to: "/contact", label: t("navContact") },
  ];

  return (
    <div className="min-h-screen flex flex-col bg-[#FFFDF9]">
      <header className="sticky top-0 z-40 border-b border-[#E7E9EF] bg-[#FFFDF9]/90 backdrop-blur-md">
        <div className="mx-auto max-w-7xl px-4 sm:px-6 py-3 flex flex-wrap items-center justify-between gap-3">
          <BrandLogo compactPill />

          <nav className="hidden lg:flex items-center gap-5">
            {navItems.map((item) => (
              <NavLink
                key={item.to}
                to={item.to}
                end={item.to === "/"}
                className={({ isActive }) =>
                  `text-sm font-medium transition-colors ${
                    isActive ? "text-[#182B55] font-bold" : "text-[#454B59] hover:text-[#182B55]"
                  }`
                }
              >
                {item.label}
              </NavLink>
            ))}
          </nav>

          <div className="hidden lg:flex items-center gap-2">
            <button
              type="button"
              onClick={() => setLanguage(language === "en" ? "hi" : "en")}
              className="inline-flex items-center gap-1.5 rounded-xl border border-[#E7E9EF] bg-[#E8E0F5]/55 px-2.5 py-2 text-xs font-semibold text-[#182B55] hover:bg-[#E8E0F5]"
              aria-label="Toggle language"
            >
              <Globe className="h-3.5 w-3.5" />
              {language === "en" ? "EN / हिं" : "हिं / EN"}
            </button>
            {user ? (
              <div className="flex items-center gap-2">
                <Link to="/dashboard" className="btn-primary py-2 px-4 text-xs rounded-xl">
                  Open Dashboard
                </Link>
                <button
                  type="button"
                  onClick={async () => {
                    await logout();
                    navigate("/login");
                  }}
                  className="inline-flex items-center gap-1.5 rounded-xl border border-[#F8E5EF] bg-[#F8E5EF]/80 px-3 py-2 text-xs font-bold text-[#9D174D] hover:bg-[#F8E5EF]"
                >
                  <LogOut className="h-3.5 w-3.5" /> Logout
                </button>
              </div>
            ) : onOpenAuth ? (
              <>
                <button
                  type="button"
                  onClick={() => onOpenAuth("signin")}
                  className="px-3.5 py-2 rounded-xl text-sm font-semibold border border-[#E7E9EF] bg-white hover:bg-[#E8E0F5]/45 text-[#182B55] transition"
                >
                  {t("signIn")}
                </button>
                <button
                  type="button"
                  onClick={() => onOpenAuth("register")}
                  className="px-3.5 py-2 rounded-xl text-sm font-semibold bg-[#182B55] text-white hover:bg-[#233D78] transition"
                >
                  {t("getStarted")}
                </button>
              </>
            ) : (
              <>
                <Link
                  to="/login"
                  className="px-3.5 py-2 rounded-xl text-sm font-semibold border border-[#E7E9EF] bg-white hover:bg-[#E8E0F5]/45 text-[#182B55]"
                >
                  {t("signIn")}
                </Link>
                <Link
                  to="/register"
                  className="px-3.5 py-2 rounded-xl text-sm font-semibold bg-[#182B55] text-white hover:bg-[#233D78]"
                >
                  {t("getStarted")}
                </Link>
              </>
            )}
          </div>

          <button
            type="button"
            className="lg:hidden p-2 rounded-xl border border-[#E7E9EF] bg-white"
            onClick={() => setMobileOpen(!mobileOpen)}
            aria-label="Menu"
          >
            {mobileOpen ? <X className="h-5 w-5" /> : <Menu className="h-5 w-5" />}
          </button>
        </div>

        {mobileOpen && (
          <div className="lg:hidden border-t border-[#E7E9EF] bg-white px-4 py-4 space-y-3">
            {navItems.map((item) => (
              <Link
                key={item.to}
                to={item.to}
                onClick={() => setMobileOpen(false)}
                className="block py-1.5 text-sm font-medium text-[#182B55]"
              >
                {item.label}
              </Link>
            ))}
            <div className="pt-2 flex flex-wrap gap-2">
              <button
                type="button"
                onClick={() => setLanguage(language === "en" ? "hi" : "en")}
                className="btn-secondary py-2 px-3 text-xs"
              >
                {language === "en" ? "हिन्दी" : "English"}
              </button>
              {user ? (
                <>
                  <Link to="/dashboard" onClick={() => setMobileOpen(false)} className="btn-primary py-2 px-4 text-xs">
                    Dashboard
                  </Link>
                  <button
                    type="button"
                    onClick={async () => {
                      setMobileOpen(false);
                      await logout();
                      navigate("/login");
                    }}
                    className="inline-flex items-center gap-1.5 rounded-xl border border-[#F8E5EF] bg-[#F8E5EF]/80 px-3 py-2 text-xs font-bold text-[#9D174D]"
                  >
                    <LogOut className="h-3.5 w-3.5" /> Logout
                  </button>
                </>
              ) : (
                <>
                  <Link to="/login" onClick={() => setMobileOpen(false)} className="btn-secondary py-2 px-4 text-xs">
                    {t("signIn")}
                  </Link>
                  <Link to="/register" onClick={() => setMobileOpen(false)} className="btn-primary py-2 px-4 text-xs">
                    {t("getStarted")}
                  </Link>
                </>
              )}
            </div>
          </div>
        )}
      </header>

      <main className="flex-1">{children}</main>

      <footer className="border-t border-[#E7E9EF] bg-[#E8E0F5]/30 py-8 text-sm text-[#454B59]">
        <div className="mx-auto max-w-7xl px-4 sm:px-6 flex flex-col md:flex-row items-center justify-between gap-4">
          <div className="flex items-center gap-3">
            <img
              src="/mindspace-poster-logo.png"
              alt="MINDSPACE logo"
              className="h-8 w-8 rounded-lg object-cover border border-[#E7E9EF]"
            />
            <span className="text-xs sm:text-sm font-medium">
              © {new Date().getFullYear()} MINDSPACE — Where Technology Meets Emotional Support.
            </span>
          </div>
          <div className="flex flex-wrap items-center gap-5 text-xs font-semibold text-[#182B55]">
            <Link to="/about" className="hover:underline">About</Link>
            <Link to="/resources" className="hover:underline">Resource Hub</Link>
            <Link to="/privacy" className="hover:underline">Privacy Policy</Link>
            <Link to="/terms" className="hover:underline">Terms</Link>
            <Link to="/contact" className="hover:underline">Contact & Help</Link>
            <a href={`mailto:${footerContact.email}`} className="hover:underline">{footerContact.email}</a>
            <a href={`tel:${footerContact.phone.replace(/\s+/g, "")}`} className="hover:underline">{footerContact.phone}</a>
          </div>
        </div>
      </footer>

      <CalmiFloatingWidget />
    </div>
  );
}

interface NotificationItem {
  id: string;
  title: string;
  message: string;
  is_read: boolean;
  action_url?: string | null;
}

export function AppShell({ children, title }: { children: React.ReactNode; title?: string }) {
  const { user, logout } = useAuth();
  const { language, setLanguage } = useLanguage();
  const navigate = useNavigate();
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const [notifOpen, setNotifOpen] = useState(false);
  const [notifications, setNotifications] = useState<NotificationItem[]>([]);

  useEffect(() => {
    if (!user) return;
    apiRequest<NotificationItem[]>("/users/me/notifications")
      .then(setNotifications)
      .catch(() => {});
  }, [user]);

  const unreadCount = notifications.filter((n) => !n.is_read).length;

  const markRead = async (id: string) => {
    try {
      await apiRequest(`/users/me/notifications/${id}/read`, { method: "PATCH" });
      setNotifications((prev) => prev.map((n) => (n.id === id ? { ...n, is_read: true } : n)));
    } catch {
      // ignore
    }
  };

  const getLinks = () => {
    const role = user?.role || "individual";
    if (role === "app_admin") {
      return [
        { to: "/app-admin", label: "App Owner & Leaves", icon: LayoutDashboard },
        { to: "/org/analytics", label: "Platform Analytics", icon: Activity },
        { to: "/community", label: "Team Chat & MINDMATES", icon: Users },
        { to: "/resources", label: "Resource Hub", icon: BookOpen },
        { to: "/settings", label: "Profile, Password & Leaves", icon: Settings },
      ];
    }
    if (role === "org_admin") {
      return [
        { to: "/org/admin", label: "Admin Dashboard", icon: LayoutDashboard },
        { to: "/org/analytics", label: "Campus Analytics", icon: Activity },
        { to: "/org/users", label: "User Management", icon: Users },
        { to: "/community", label: "MINDMATES Moderation", icon: ShieldCheck },
        { to: "/resources", label: "Resource Hub", icon: BookOpen },
        { to: "/org/settings", label: "Org Settings", icon: Building2 },
        { to: "/settings", label: "Profile & Privacy", icon: Settings },
      ];
    }
    if (role === "hod") {
      return [
        { to: "/hod", label: "HOD Supervision", icon: LayoutDashboard },
        { to: "/org/analytics", label: "Campus Analytics", icon: Activity },
        { to: "/community", label: "Group & 1-on-1 Chat", icon: Users },
        { to: "/resources", label: "Resource Hub", icon: BookOpen },
        { to: "/settings", label: "Profile & Leaves", icon: Settings },
      ];
    }
    if (role === "principal") {
      return [
        { to: "/principal", label: "Principal Governance", icon: LayoutDashboard },
        { to: "/org/analytics", label: "Campus Analytics", icon: Activity },
        { to: "/community", label: "Campus Chat", icon: Users },
        { to: "/resources", label: "Resource Hub", icon: BookOpen },
        { to: "/settings", label: "Profile & Leaves", icon: Settings },
      ];
    }
    if (role === "professor" || role === "mentor") {
      return [
        { to: "/professor", label: role === "mentor" ? "Mentor Dashboard" : "Academic Wellbeing", icon: LayoutDashboard },
        { to: "/org/analytics", label: "Anonymous Trends", icon: Activity },
        { to: "/community", label: "Student & Group Chat", icon: Users },
        { to: "/resources", label: "Resource Sharing", icon: BookOpen },
        { to: "/settings", label: "Profile & Leaves", icon: Settings },
      ];
    }
    if (role === "counselor" || role === "doctor") {
      return [
        { to: "/counselor/portal", label: role === "doctor" ? "Doctor Portal" : "Counselor Portal", icon: LayoutDashboard },
        { to: "/counselor/appointments", label: "Appointments & Meet", icon: Calendar },
        { to: "/counselor/profile", label: role === "doctor" ? "Doctor Profile" : "Counselor Profile", icon: Users },
        { to: "/org/analytics", label: "Wellbeing Analytics", icon: Activity },
        { to: "/community", label: "Chat & MINDMATES", icon: Sparkles },
        { to: "/resources", label: "Resource Hub", icon: BookOpen },
        { to: "/settings", label: "Account & Leaves", icon: Settings },
      ];
    }
    return [
      { to: role === "student" ? "/student" : "/dashboard", label: "My Wellbeing", icon: LayoutDashboard },
      { to: "/calmi", label: "CALMI Companion", icon: MessageCircleHeart },
      { to: "/assessments", label: "Wellbeing Check-ins", icon: ClipboardCheck },
      { to: "/assessments/history", label: "Check-in History", icon: BookOpen },
      { to: "/insights", label: "Emotional Insights & ML", icon: Activity },
      { to: "/booking", label: "Talk to a Counselor", icon: Calendar },
      { to: "/community", label: "MINDMATES Community", icon: Users },
      { to: "/resources", label: "Resource Hub", icon: Sparkles },
      { to: "/settings", label: "Profile & Privacy", icon: Settings },
    ];
  };

  const enabledMods = user?.organization_enabled_modules;
  const routeModuleMap: Record<string, string> = {
    "/calmi": "calmi",
    "/assessments": "assessments",
    "/assessments/history": "assessments",
    "/community": "mindmates",
    "/booking": "counseling",
  };
  const links = getLinks().filter((item) => {
    if (!enabledMods || user?.role === "app_admin" || user?.role === "org_admin" || user?.is_app_team) return true;
    const modKey = routeModuleMap[item.to];
    return !modKey || enabledMods.includes(modKey);
  });

  return (
    <div className="min-h-screen flex bg-[#FFFDF9]">
      <aside
        className={`fixed inset-y-0 left-0 z-40 w-64 bg-white border-r border-[#E7E9EF] transform transition-transform lg:static lg:translate-x-0 ${
          sidebarOpen ? "translate-x-0" : "-translate-x-full"
        } flex flex-col justify-between`}
      >
        <div>
          <div className="h-16 px-4 border-b border-[#E7E9EF] flex items-center justify-between">
            <BrandLogo
              to={
                user?.role === "app_admin"
                  ? "/app-admin"
                  : user?.role === "org_admin"
                  ? "/org/admin"
                  : user?.role === "hod"
                  ? "/hod"
                  : user?.role === "principal"
                  ? "/principal"
                  : user?.role === "professor" || user?.role === "mentor"
                  ? "/professor"
                  : user?.role === "counselor" || user?.role === "doctor"
                  ? "/counselor/portal"
                  : user?.role === "student"
                  ? "/student"
                  : "/dashboard"
              }
            />
            <button type="button" className="lg:hidden p-1" onClick={() => setSidebarOpen(false)}>
              <X className="h-5 w-5" />
            </button>
          </div>
          <div className="p-3.5 space-y-1">
            {links.map((item) => {
              const Icon = item.icon;
              return (
                <NavLink
                  key={item.to}
                  to={item.to}
                  onClick={() => setSidebarOpen(false)}
                  className={({ isActive }) =>
                    `flex items-center gap-3 px-3.5 py-2.5 rounded-2xl text-sm font-medium transition-colors ${
                      isActive
                        ? "bg-[#E8E0F5]/85 text-[#182B55] font-bold"
                        : "text-[#454B59] hover:bg-[#E5EFFB]/60 hover:text-[#182B55]"
                    }`
                  }
                >
                  <Icon className="h-4 w-4 shrink-0" />
                  <span>{item.label}</span>
                </NavLink>
              );
            })}
          </div>
        </div>

        <div className="p-3.5 border-t border-[#E7E9EF] space-y-3">
          <div className="rounded-2xl bg-gradient-to-br from-[#E8E0F5]/60 via-[#F8E5EF]/50 to-[#E5EFFB]/60 p-3 flex items-center gap-2.5">
            <img
              src="/assets/robots/calmi-calm.png"
              alt="CALMI Companion"
              className="h-10 w-10 rounded-full object-cover border border-white shadow-sm shrink-0"
            />
            <div className="text-[11px] leading-tight text-[#182B55] space-y-0.5">
              <div className="font-bold">MindSpace Care Desk</div>
              <div className="text-[#454B59]">Support: +91 7262039577</div>
              <Link to="/resources#crisis-support" className="inline-block font-semibold text-[#6D569C] hover:underline">
                24/7 Emergency Helplines →
              </Link>
            </div>
          </div>
          <button
            type="button"
            onClick={async () => {
              await logout();
              navigate("/login");
            }}
            className="w-full flex items-center gap-2 px-3.5 py-2.5 rounded-2xl text-sm font-bold text-[#9D174D] bg-[#F8E5EF]/60 hover:bg-[#F8E5EF]"
          >
            <LogOut className="h-4 w-4" /> Logout
          </button>
        </div>
      </aside>

      <div className="flex-1 flex flex-col min-w-0">
        <header className="h-16 bg-[#FFFDF9]/90 backdrop-blur border-b border-[#E7E9EF] px-4 sm:px-6 flex items-center justify-between gap-4 sticky top-0 z-30">
          <div className="flex items-center gap-3">
            <button
              type="button"
              className="lg:hidden p-2 rounded-xl border border-[#E7E9EF] bg-white"
              onClick={() => setSidebarOpen(true)}
            >
              <Menu className="h-5 w-5" />
            </button>
            <div>
              <h1 className="text-base sm:text-lg font-bold text-[#182B55] truncate">
                {title || "MindSpace Support Space"}
              </h1>
              {user?.organization_name && (
                <div className="text-[11px] text-[#454B59]">
                  {user.organization_name}
                  {user.organization_is_live === false && (
                    <span className="ml-2 rounded-full bg-[#FFF2CC] px-2 py-0.5 text-[10px] font-bold text-[#92400E]">
                      Org Paused
                    </span>
                  )}
                </div>
              )}
            </div>
          </div>

          <div className="flex items-center gap-3 relative">
            <button
              type="button"
              onClick={() => setLanguage(language === "en" ? "hi" : "en")}
              className="rounded-xl border border-[#E7E9EF] bg-[#E8E0F5]/55 px-2.5 py-1.5 text-xs font-semibold text-[#182B55]"
            >
              {language === "en" ? "EN / हिं" : "हिं / EN"}
            </button>

            <button
              type="button"
              onClick={() => setNotifOpen(!notifOpen)}
              className="relative p-2 rounded-xl border border-[#E7E9EF] bg-white hover:bg-[#E5EFFB]/50"
              aria-label="Notifications"
            >
              <Bell className="h-4 w-4 text-[#182B55]" />
              {unreadCount > 0 && (
                <span className="absolute -top-1 -right-1 h-4 w-4 rounded-full bg-[#182B55] text-[10px] text-white flex items-center justify-center">
                  {unreadCount}
                </span>
              )}
            </button>

            {notifOpen && (
              <div className="absolute right-0 top-12 w-80 bg-white rounded-2xl border border-[#E7E9EF] shadow-xl p-3 z-50 space-y-2 max-h-80 overflow-y-auto">
                <div className="text-xs font-bold text-[#182B55] px-1">Notifications</div>
                {notifications.length === 0 ? (
                  <div className="text-xs text-[#454B59] px-1 py-2">No notifications yet.</div>
                ) : (
                  notifications.map((n) => (
                    <div
                      key={n.id}
                      onClick={() => markRead(n.id)}
                      className={`p-2.5 rounded-xl text-xs cursor-pointer ${
                        n.is_read ? "bg-[#FAFBFD]" : "bg-[#E5EFFB]/60"
                      }`}
                    >
                      <div className="font-semibold text-[#182B55]">{n.title}</div>
                      <div className="text-[#454B59] mt-0.5">{n.message}</div>
                    </div>
                  ))
                )}
              </div>
            )}

            <div className="hidden sm:flex items-center gap-2 pl-2 border-l border-[#E7E9EF]">
              <Link to="/settings" title="Profile & Change Password" className="flex items-center gap-2 hover:opacity-85">
                <div className="h-8 w-8 rounded-full bg-[#E8E0F5] text-[#182B55] font-bold text-xs flex items-center justify-center">
                  {user?.full_name?.slice(0, 2).toUpperCase() || "MS"}
                </div>
                <div className="text-xs leading-tight">
                  <div className="font-semibold text-[#182B55]">{user?.full_name}</div>
                  <div className="text-[11px] text-[#454B59] capitalize">
                    {user?.role?.replace("_", " ")} {user?.application_id ? `• ${user.application_id}` : ""}
                  </div>
                </div>
              </Link>
            </div>
            <button
              type="button"
              onClick={async () => {
                await logout();
                navigate("/login");
              }}
              className="inline-flex items-center gap-1.5 rounded-xl border border-[#F8E5EF] bg-[#F8E5EF]/80 px-3 py-1.5 text-xs font-bold text-[#9D174D] hover:bg-[#F8E5EF]"
            >
              <LogOut className="h-3.5 w-3.5" />
              <span>Logout</span>
            </button>
          </div>
        </header>

        <main className="flex-1 p-4 sm:p-6 lg:p-8 max-w-7xl w-full mx-auto">{children}</main>
      </div>

      <CalmiFloatingWidget />
    </div>
  );
}
