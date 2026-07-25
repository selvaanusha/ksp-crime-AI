"use client";

import { useEffect, useState } from "react";
import { RefreshCw } from "lucide-react";
import AppShell from "@/components/AppShell";
import { useAuth } from "@/context/AuthContext";
import api from "@/lib/api";

export default function AdminPage() {
  const { user } = useAuth();
  const [users, setUsers] = useState([]);
  const [logs, setLogs] = useState([]);
  const [reindexing, setReindexing] = useState(false);
  const [reindexMsg, setReindexMsg] = useState("");

  const fetchData = () => {
    api.get("/api/admin/users").then((r) => setUsers(r.data)).catch(() => {});
    api.get("/api/admin/audit-logs").then((r) => setLogs(r.data)).catch(() => {});
  };

  useEffect(() => { if (user?.role === "admin") fetchData(); }, [user]);

  const toggleUser = async (u) => {
    const action = u.is_active ? "deactivate" : "activate";
    await api.put(`/api/admin/users/${u.id}/${action}`);
    fetchData();
  };

  const handleReindex = async () => {
    setReindexing(true);
    setReindexMsg("");
    try {
      const res = await api.post("/api/admin/reindex-vector-store");
      setReindexMsg(`Reindexed ${res.data.documents_indexed} documents.`);
    } catch (err) {
      setReindexMsg(err?.response?.data?.detail || "Reindex failed.");
    } finally {
      setReindexing(false);
    }
  };

  if (user?.role !== "admin") {
    return (
      <AppShell title="Admin Dashboard">
        <p className="text-sm text-[var(--muted)]">You do not have administrator access.</p>
      </AppShell>
    );
  }

  return (
    <AppShell title="Admin Dashboard">
      <div className="card p-4 mb-6 flex items-center justify-between">
        <div>
          <p className="text-sm font-semibold">RAG Vector Store</p>
          <p className="text-xs text-[var(--muted)]">Rebuild the semantic search index from current FIR/crime data.</p>
        </div>
        <button
          onClick={handleReindex}
          disabled={reindexing}
          className="flex items-center gap-1.5 text-sm rounded-lg bg-ksp-blue text-white px-4 py-2 hover:bg-blue-800 disabled:opacity-60"
        >
          <RefreshCw size={14} className={reindexing ? "animate-spin" : ""} />
          {reindexing ? "Reindexing…" : "Reindex Now"}
        </button>
      </div>
      {reindexMsg && <p className="text-xs text-emerald-600 mb-4">{reindexMsg}</p>}

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="card overflow-x-auto">
          <p className="px-4 py-3 text-sm font-semibold border-b border-[var(--border)]">User Accounts</p>
          <table className="w-full text-sm">
            <thead className="bg-[var(--bg)] text-[var(--muted)] text-xs uppercase">
              <tr>
                <th className="text-left px-4 py-2">Name</th>
                <th className="text-left px-4 py-2">Role</th>
                <th className="text-left px-4 py-2">District</th>
                <th className="text-left px-4 py-2">Status</th>
                <th className="text-left px-4 py-2"></th>
              </tr>
            </thead>
            <tbody>
              {users.map((u) => (
                <tr key={u.id} className="border-t border-[var(--border)]">
                  <td className="px-4 py-2">{u.full_name}</td>
                  <td className="px-4 py-2">{u.role}</td>
                  <td className="px-4 py-2">{u.district || "State-wide"}</td>
                  <td className="px-4 py-2">{u.is_active ? "Active" : "Inactive"}</td>
                  <td className="px-4 py-2">
                    <button onClick={() => toggleUser(u)} className="text-xs text-ksp-blue underline">
                      {u.is_active ? "Deactivate" : "Activate"}
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>

        <div className="card overflow-x-auto max-h-[480px] overflow-y-auto">
          <p className="px-4 py-3 text-sm font-semibold border-b border-[var(--border)] sticky top-0 bg-[var(--surface)]">
            Audit Log
          </p>
          <table className="w-full text-xs">
            <thead className="bg-[var(--bg)] text-[var(--muted)] uppercase">
              <tr>
                <th className="text-left px-4 py-2">Action</th>
                <th className="text-left px-4 py-2">Resource</th>
                <th className="text-left px-4 py-2">Time</th>
              </tr>
            </thead>
            <tbody>
              {logs.map((l) => (
                <tr key={l.id} className="border-t border-[var(--border)]">
                  <td className="px-4 py-2">{l.action}</td>
                  <td className="px-4 py-2 truncate max-w-[160px]">{l.resource}</td>
                  <td className="px-4 py-2">{new Date(l.created_at).toLocaleString()}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </AppShell>
  );
}
