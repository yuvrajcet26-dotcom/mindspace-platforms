import React from "react";
import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";
import { AuthProvider, useAuth } from "./context/AuthContext";
import { LanguageProvider } from "./context/LanguageContext";
import {
  ForgotPasswordPage,
  LoginPage,
  OAuthCallbackPage,
  OrganizationRegisterPage,
  RegisterPage,
  ResetPasswordPage,
  VerifyEmailPage,
} from "./pages/auth/AuthPages";
import { AssessmentHistoryPage, AssessmentsPage } from "./pages/individual/AssessmentsPage";
import { CalmiPage } from "./pages/individual/CalmiPage";
import { EmotionalInsightsPage, ProfileSettingsPage } from "./pages/individual/InsightsAndSettingsPages";
import { MemberDashboard, ProfessorDashboard } from "./pages/individual/MemberDashboards";
import { AppAdminDashboard } from "./pages/organization/AppAdminDashboard";
import { HodDashboard, PrincipalDashboard } from "./pages/organization/HierarchyDashboards";
import {
  OrgAdminDashboard,
  OrgAnalyticsReportsPage,
  OrgSettingsPage,
  OrgUserManagementPage,
} from "./pages/organization/OrganizationPages";
import { LandingPage } from "./pages/public/LandingPage";
import {
  AboutPage,
  ContactPage,
  FeaturesPage,
  HowItWorksPage,
  PrivacyPolicyPage,
  TermsPage,
} from "./pages/public/PublicPages";
import { MindmatesCommunityPage, ResourceHubPage } from "./pages/support/CommunityAndResourcesPages";
import {
  AppointmentBookingPage,
  CounselorPortalPage,
  OnlineCounselingRoomPage,
} from "./pages/support/CounselingPages";

function ProtectedRoute({ children, roles }: { children: React.ReactNode; roles?: string[] }) {
  const { user, loading } = useAuth();
  if (loading) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-[#FAFBFD] text-sm font-semibold text-[#182B55]">
        Loading your MindSpace...
      </div>
    );
  }
  if (!user) return <Navigate to="/login" replace />;
  if (roles && !roles.includes(user.role)) {
    return <Navigate to="/dashboard" replace />;
  }
  return <>{children}</>;
}

function SmartDashboardRouter() {
  const { user } = useAuth();
  if (!user) return <Navigate to="/login" replace />;
  if (user.role === "app_admin") return <Navigate to="/app-admin" replace />;
  if (user.role === "org_admin") return <Navigate to="/org/admin" replace />;
  if (user.role === "hod") return <Navigate to="/hod" replace />;
  if (user.role === "principal") return <Navigate to="/principal" replace />;
  if (user.role === "professor" || user.role === "mentor") return <Navigate to="/professor" replace />;
  if (user.role === "student") return <Navigate to="/student" replace />;
  if (user.role === "counselor" || user.role === "doctor") return <Navigate to="/counselor/portal" replace />;
  return <MemberDashboard variant="individual" />;
}

export default function App() {
  return (
    <LanguageProvider>
      <AuthProvider>
        <BrowserRouter>
          <Routes>
            {/* Public Pages */}
            <Route path="/" element={<LandingPage />} />
            <Route path="/about" element={<AboutPage />} />
            <Route path="/features" element={<FeaturesPage />} />
            <Route path="/how-it-works" element={<HowItWorksPage />} />
            <Route path="/resources" element={<ResourceHubPage />} />
            <Route path="/contact" element={<ContactPage />} />
            <Route path="/privacy" element={<PrivacyPolicyPage />} />
            <Route path="/terms" element={<TermsPage />} />

            {/* Authentication & Registration */}
            <Route path="/login" element={<LoginPage />} />
            <Route path="/register" element={<RegisterPage />} />
            <Route path="/register/organization" element={<OrganizationRegisterPage />} />
            <Route path="/forgot-password" element={<ForgotPasswordPage />} />
            <Route path="/reset-password" element={<ResetPasswordPage />} />
            <Route path="/verify-email" element={<VerifyEmailPage />} />
            <Route path="/oauth/callback" element={<OAuthCallbackPage />} />

            {/* Individual & Student Dashboards */}
            <Route
              path="/dashboard"
              element={
                <ProtectedRoute>
                  <SmartDashboardRouter />
                </ProtectedRoute>
              }
            />
            <Route
              path="/student"
              element={
                <ProtectedRoute roles={["student", "individual"]}>
                  <MemberDashboard variant="student" />
                </ProtectedRoute>
              }
            />
            <Route
              path="/calmi"
              element={
                <ProtectedRoute>
                  <CalmiPage />
                </ProtectedRoute>
              }
            />
            <Route
              path="/assessments"
              element={
                <ProtectedRoute>
                  <AssessmentsPage />
                </ProtectedRoute>
              }
            />
            <Route
              path="/assessments/history"
              element={
                <ProtectedRoute>
                  <AssessmentHistoryPage />
                </ProtectedRoute>
              }
            />
            <Route
              path="/insights"
              element={
                <ProtectedRoute>
                  <EmotionalInsightsPage />
                </ProtectedRoute>
              }
            />
            <Route
              path="/booking"
              element={
                <ProtectedRoute>
                  <AppointmentBookingPage />
                </ProtectedRoute>
              }
            />
            <Route
              path="/community"
              element={
                <ProtectedRoute>
                  <MindmatesCommunityPage />
                </ProtectedRoute>
              }
            />
            <Route
              path="/settings"
              element={
                <ProtectedRoute>
                  <ProfileSettingsPage />
                </ProtectedRoute>
              }
            />

            {/* Organization, Hierarchy & Professor Routes */}
            <Route
              path="/organization"
              element={
                <ProtectedRoute roles={["org_admin", "professor", "mentor", "hod", "principal"]}>
                  <SmartDashboardRouter />
                </ProtectedRoute>
              }
            />
            <Route
              path="/app-admin"
              element={
                <ProtectedRoute roles={["app_admin"]}>
                  <AppAdminDashboard />
                </ProtectedRoute>
              }
            />
            <Route
              path="/org/admin"
              element={
                <ProtectedRoute roles={["org_admin"]}>
                  <OrgAdminDashboard />
                </ProtectedRoute>
              }
            />
            <Route
              path="/hod"
              element={
                <ProtectedRoute roles={["hod"]}>
                  <HodDashboard />
                </ProtectedRoute>
              }
            />
            <Route
              path="/principal"
              element={
                <ProtectedRoute roles={["principal"]}>
                  <PrincipalDashboard />
                </ProtectedRoute>
              }
            />
            <Route
              path="/professor"
              element={
                <ProtectedRoute roles={["professor", "mentor"]}>
                  <ProfessorDashboard />
                </ProtectedRoute>
              }
            />
            <Route
              path="/org/users"
              element={
                <ProtectedRoute roles={["org_admin"]}>
                  <OrgUserManagementPage />
                </ProtectedRoute>
              }
            />
            <Route
              path="/org/analytics"
              element={
                <ProtectedRoute roles={["org_admin", "app_admin", "professor", "mentor", "hod", "principal", "counselor", "doctor"]}>
                  <OrgAnalyticsReportsPage />
                </ProtectedRoute>
              }
            />
            <Route
              path="/org/settings"
              element={
                <ProtectedRoute roles={["org_admin"]}>
                  <OrgSettingsPage />
                </ProtectedRoute>
              }
            />

            {/* Counselor & Doctor Portal & Online Session */}
            <Route
              path="/counselor/portal"
              element={
                <ProtectedRoute roles={["counselor", "doctor"]}>
                  <CounselorPortalPage mode="portal" />
                </ProtectedRoute>
              }
            />
            <Route
              path="/counselor/appointments"
              element={
                <ProtectedRoute roles={["counselor", "doctor"]}>
                  <CounselorPortalPage mode="appointments" />
                </ProtectedRoute>
              }
            />
            <Route
              path="/counselor/profile"
              element={
                <ProtectedRoute roles={["counselor", "doctor"]}>
                  <CounselorPortalPage mode="profile" />
                </ProtectedRoute>
              }
            />
            <Route
              path="/counseling/session/:appointmentId"
              element={
                <ProtectedRoute>
                  <OnlineCounselingRoomPage />
                </ProtectedRoute>
              }
            />

            <Route path="*" element={<Navigate to="/" replace />} />
          </Routes>
        </BrowserRouter>
      </AuthProvider>
    </LanguageProvider>
  );
}
