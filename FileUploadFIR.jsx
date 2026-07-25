"use client";

import { useRef, useState } from "react";
import { Paperclip, X, Loader2 } from "lucide-react";
import api from "@/lib/api";

export default function FileUploadFIR({ firId, onUploaded }) {
  const inputRef = useRef(null);
  const [file, setFile] = useState(null);
  const [uploading, setUploading] = useState(false);
  const [error, setError] = useState("");

  const handleSelect = (e) => {
    const f = e.target.files?.[0];
    if (f) setFile(f);
  };

  const handleUpload = async () => {
    if (!file || !firId) return;
    setUploading(true);
    setError("");
    try {
      const formData = new FormData();
      formData.append("file", file);
      const res = await api.post(`/api/firs/${firId}/upload-pdf`, formData, {
        headers: { "Content-Type": "multipart/form-data" },
      });
      onUploaded && onUploaded(res.data);
      setFile(null);
    } catch (err) {
      setError(err?.response?.data?.detail || "Upload failed");
    } finally {
      setUploading(false);
    }
  };

  return (
    <div className="flex items-center gap-2">
      <input ref={inputRef} type="file" accept="application/pdf" className="hidden" onChange={handleSelect} />
      {!file ? (
        <button
          type="button"
          onClick={() => inputRef.current?.click()}
          className="flex items-center gap-1.5 text-xs rounded-lg border border-[var(--border)] px-3 py-1.5 hover:bg-[var(--bg)]"
        >
          <Paperclip size={14} /> Attach FIR PDF
        </button>
      ) : (
        <div className="flex items-center gap-2 text-xs rounded-lg border border-[var(--border)] px-3 py-1.5">
          <span className="truncate max-w-[140px]">{file.name}</span>
          <button onClick={() => setFile(null)}><X size={13} /></button>
          <button
            onClick={handleUpload}
            disabled={uploading}
            className="text-ksp-blue font-medium flex items-center gap-1"
          >
            {uploading ? <Loader2 size={13} className="animate-spin" /> : "Upload"}
          </button>
        </div>
      )}
      {error && <span className="text-xs text-red-600">{error}</span>}
    </div>
  );
}
