"use client";

import { Database, Sparkles, AlertTriangle, User } from "lucide-react";

const TYPE_CONFIG = {
  database_fact: { icon: Database, label: "Database Fact", color: "text-emerald-600 bg-emerald-50 dark:bg-emerald-900/20" },
  ai_summary: { icon: Sparkles, label: "AI Summary", color: "text-purple-600 bg-purple-50 dark:bg-purple-900/20" },
  refusal: { icon: AlertTriangle, label: "No Result / Restricted", color: "text-amber-600 bg-amber-50 dark:bg-amber-900/20" },
};

export default function MessageBubble({ role, content, answerType, sources, sqlUsed }) {
  const isUser = role === "user";
  const config = TYPE_CONFIG[answerType];

  return (
    <div className={`flex ${isUser ? "justify-end" : "justify-start"} mb-4`}>
      <div className={`max-w-[80%] ${isUser ? "order-2" : ""}`}>
        {!isUser && config && (
          <span className={`inline-flex items-center gap-1 text-[10px] font-semibold px-2 py-0.5 rounded-full mb-1 ${config.color}`}>
            <config.icon size={11} /> {config.label}
          </span>
        )}
        <div
          className={`rounded-2xl px-4 py-2.5 text-sm whitespace-pre-wrap leading-relaxed ${
            isUser
              ? "bg-ksp-blue text-white rounded-br-sm"
              : "card rounded-bl-sm"
          }`}
        >
          {content}
        </div>

        {!isUser && sources && sources.length > 0 && (
          <details className="mt-1.5 text-xs text-[var(--muted)]">
            <summary className="cursor-pointer select-none">
              {sources.length} source{sources.length > 1 ? "s" : ""} referenced
            </summary>
            <ul className="mt-1 space-y-1 pl-3">
              {sources.map((s, i) => (
                <li key={i} className="border-l-2 border-[var(--border)] pl-2">
                  <span className="font-medium">[{s.type}] {s.reference}</span>
                  <br />
                  <span>{s.snippet}</span>
                </li>
              ))}
            </ul>
          </details>
        )}

        {!isUser && sqlUsed && (
          <details className="mt-1 text-xs text-[var(--muted)]">
            <summary className="cursor-pointer select-none">SQL query used</summary>
            <pre className="mt-1 bg-[var(--bg)] rounded-md p-2 overflow-x-auto">{sqlUsed}</pre>
          </details>
        )}
      </div>
      {isUser && (
        <div className="order-1 mr-2 mt-1 h-7 w-7 rounded-full bg-ksp-navy text-white flex items-center justify-center shrink-0">
          <User size={14} />
        </div>
      )}
    </div>
  );
}
