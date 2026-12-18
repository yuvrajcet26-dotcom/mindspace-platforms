import React, { createContext, useCallback, useContext, useEffect, useState } from "react";
import { apiRequest, clearStoredTokens, getStoredTokens, setStoredTokens } from "../api/client";

export interface UserProfile {
  id: string;
  full_name: string;
  username: string;
  application_id?: string | null;
  email: string;
  role: "individual" | "org_admin" | "app_admin" | "student" | "professor" | "mentor" | "counselor" | "doctor" | "hod" | "principal";
  designation?: string | null;
  is_primary_owner?: boolean;
  is_app_team?: boolean;
  preferred_language: "en" | "hi";
  country: string;
  age?: number | null;
  date_of_birth?: string | null;
  mobile_number?: string | null;
  profile_photo_url?: string | null;
  pseudonymous_handle: string;
  email_verified: boolean;
  is_active: boolean;
  oauth_provider?: string | null;
  organization_id?: string | null;
  organization_name?: string | null;
  organization_code?: string | null;
  organization_role_codes?: Record<string, string> | null;
  organization_is_live?: boolean;
  organization_enabled_modules?: string[] | null;
  membership_status?: string | null;
  mentoring_class?: string | null;
  org_subrole?: string | null;
  availability_status?: string | null;
  trusted_contact_name?: string | null;
  trusted_contact_phone?: string | null;
  created_at: string;
}

interface AuthContextValue {
  user: UserProfile | null;
  loading: boolean;
  setSession: (access: string, refresh: string, profile: UserProfile) => void;
  refreshUser: () => Promise<void>;
  logout: () => Promise<void>;
}

const AuthContext = createContext<AuthContextValue>({
  user: null,
  loading: true,
  setSession: () => {},
  refreshUser: async () => {},
  logout: async () => {},
});

export function AuthProvider({ children }: { children: React.ReactNode }) {
  const [user, setUser] = useState<UserProfile | null>(null);
  const [loading, setLoading] = useState(true);

  const refreshUser = useCallback(async () => {
    const { access } = getStoredTokens();
    if (!access) {
      setUser(null);
      setLoading(false);
      return;
    }
    try {
      const profile = await apiRequest<UserProfile>("/auth/me");
      setUser(profile);
    } catch {
      clearStoredTokens();
      setUser(null);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    refreshUser();
  }, [refreshUser]);

  const setSession = (access: string, refresh: string, profile: UserProfile) => {
    setStoredTokens(access, refresh);
    setUser(profile);
  };

  const logout = async () => {
    const { refresh } = getStoredTokens();
    try {
      if (refresh) {
        await apiRequest("/auth/logout", {
          method: "POST",
          body: JSON.stringify({ refresh_token: refresh }),
        });
      }
    } catch {
      // ignore signout error
    } finally {
      clearStoredTokens();
      setUser(null);
    }
  };

  return (
    <AuthContext.Provider value={{ user, loading, setSession, refreshUser, logout }}>
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  return useContext(AuthContext);
}
