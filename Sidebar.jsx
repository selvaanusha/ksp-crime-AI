"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import {
  LayoutDashboard, MessageSquare, FileText, Search, UserX, Car,
  Shield, Bell, LogOut, Sun, Moon,
} from "lucide-react";
import { useAuth } from "@/context/AuthContext";
import { useTheme } from "@/context/ThemeContext";

const NAV_ITEMS = [
  { href: "/dashboard", label: "Dashboard", icon: LayoutDashboard },
  { href: "/chat", label: "AI Chatbot", icon: MessageSquare },
  { href: "/records", label: "Crime Records", icon: Search },
  { href: "/fir", label: "FIR Management", icon: FileText },
  { href: "/missing-persons", label: "Missing Persons", icon: UserX },
  { href: "/stolen-vehicles", label: "Stolen Vehicles", icon: Car },
  { href: "/admin", label: "Admin Dashboard", icon: Shield, adminOnly: true },
];

export default function Sidebar() {
  const pathname = usePathname();
  const { user, logout } = useAuth();
  const { theme, toggleTheme } = useTheme();

  return (
    <aside className="hidden md:flex md:flex-col w-64 shrink-0 border-r border-[var(--border)] bg-[var(--surface)] h-screen sticky top-0">
      <div className="flex items-center gap-2 px-5 py-5 border-b border-[var(--border)]">
        <Shield className="text-ksp-gold" size={22} />
        <div>
          <p className="text-sm font-bold leading-tight text-[var(--text)]">KSP Crime AI</p>
          <p className="text-[10px] text-[var(--muted)]">Karnataka State Police</p>
        </div>
      </div>

      <nav className="flex-1 px-3 py-4 space-y-1 overflow-y-auto">
        {NAV_ITEMS.filter((item) => !item.adminOnly || user?.role === "admin").map((item) => {
          const Icon = item.icon;
          const active = pathname?.startsWith(item.href);
          return (
            <Link
              key={item.href}
              href={item.href}
              className={`flex items-center gap-3 rounded-lg px-3 py-2 text-sm transition ${
                active
                  ? "bg-ksp-blue text-white"
                  : "text-[var(--text)] hover:bg-[var(--bg)]"
              }`}
            >
              <Icon size={17} />
              {item.label}
            </Link>
          );
        })}
      </nav>

      <div className="border-t border-[var(--border)] p-3 space-y-2">
        <button
          onClick={toggleTheme}
          className="w-full flex items-center gap-2 rounded-lg px-3 py-2 text-sm text-[var(--text)] hover:bg-[var(--bg)]"
        >
          {theme === "light" ? <Moon size={16} /> : <Sun size={16} />}
          {theme === "light" ? "Dark Mode" : "Light Mode"}
        </button>
        <div className="px-3 py-2 text-xs text-[var(--muted)]">
          <p className="font-medium text-[var(--text)]">{user?.full_name}</p>
          <p>{user?.role} {user?.district ? `· ${user.district}` : "· State-wide"}</p>
        </div>
        <button
          onClick={logout}
          className="w-full flex items-center gap-2 rounded-lg px-3 py-2 text-sm text-red-600 hover:bg-red-50 dark:hover:bg-red-900/20"
        >
          <LogOut size={16} /> Logout
        </button>
      </div>
    </aside>
  );
}
