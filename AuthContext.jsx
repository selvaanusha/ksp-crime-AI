"use client";

import { createContext, useContext, useEffect, useState } from "react";
import Cookies from "js-cookie";
import { useRouter } from "next/navigation";
import api from "@/lib/api";

const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null);
  const [loading, setLoading] = useState(true);
  const router = useRouter();

  useEffect(() => {
    const stored = Cookies.get("ksp_user");
    if (stored) {
      try {
        setUser(JSON.parse(stored));
      } catch {
        Cookies.remove("ksp_user");
      }
    }
    setLoading(false);
  }, []);

  const login = async (email, password) => {
    const res = await api.post("/api/auth/login", { email, password });
    const { access_token, refresh_token, user: userData } = res.data;
    Cookies.set("ksp_access_token", access_token, { expires: 1 });
    Cookies.set("ksp_refresh_token", refresh_token, { expires: 7 });
    Cookies.set("ksp_user", JSON.stringify(userData), { expires: 1 });
    setUser(userData);
    router.push("/dashboard");
    return userData;
  };

  const logout = () => {
    Cookies.remove("ksp_access_token");
    Cookies.remove("ksp_refresh_token");
    Cookies.remove("ksp_user");
    setUser(null);
    router.push("/login");
  };

  return (
    <AuthContext.Provider value={{ user, login, logout, loading }}>
      {children}
    </AuthContext.Provider>
  );
}

export const useAuth = () => useContext(AuthContext);
