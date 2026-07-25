"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { Bell } from "lucide-react";
import { useAuth } from "@/context/AuthContext";
import Sidebar from "@/components/Sidebar";
import api from "@/lib/api";

export default function AppShell({ children, title }) {
  const { user, loading } = useAuth();
  const router = useRouter();
  const [notifications, setNotifications] = useState([]);
  const [showNotifs, setShowNotifs] = useState(false);

  useEffect(() => {
    if (!loading && !user) router.replace("/login");
  }, [user, loading, router]);

  useEffect(() => {
    if (!user) return;
    api.get("/api/notifications").then((res) => setNotifications(res.data)).catch(() => {});
  }, [user]);

  if (loading || !user) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-[var(--bg)] text-[var(--text)]">
        Loading…
      </div>
    );
  }

  return (
    <div className="flex min-h-screen bg-[var(--bg)] text-[var(--text)]">
      <Sidebar />
      <div className="flex-1 flex flex-col min-w-0">
        <header className="flex items-center justify-between border-b border-[var(--border)] bg-[var(--surface)] px-6 py-4 sticky top-0 z-10">
          <h1 className="text-lg font-semibold">{title}</h1>
          <div className="relative">
            <button
              onClick={() => setShowNotifs((s) => !s)}
              className="relative rounded-full p-2 hover:bg-[var(--bg)]"
            >
              <Bell size={18} />
              {notifications.length > 0 && (
                <span className="absolute -top-0.5 -right-0.5 h-4 w-4 rounded-full bg-red-600 text-[10px] text-white flex items-center justify-center">
                  {notifications.length}
                </span>
              )}
            </button>
            {showNotifs && (
              <div className="absolute right-0 mt-2 w-80 card shadow-xl p-3 max-h-96 overflow-y-auto z-20">
                <p className="text-sm font-semibold mb-2">Recent Activity</p>
                {notifications.length === 0 && (
                  <p className="text-xs text-[var(--muted)]">No new notifications.</p>
                )}
                {notifications.map((n, i) => (
                  <div key={i} className="text-xs py-2 border-b border-[var(--border)] last:border-0">
                    <p>{n.message}</p>
                    <p className="text-[var(--muted)] mt-0.5">{new Date(n.timestamp).toLocaleString()}</p>
                  </div>
                ))}
              </div>
            )}
          </div>
        </header>
        <main className="flex-1 p-6 overflow-y-auto">{children}</main>
      </div>
    </div>
  );
}
