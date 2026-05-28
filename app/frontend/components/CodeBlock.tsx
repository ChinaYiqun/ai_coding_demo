"use client";

import { useState } from "react";

export default function CodeBlock({
  code,
  language = "text",
  filename,
  downloadUrl,
}: {
  code: string;
  language?: string;
  filename?: string;
  downloadUrl?: string;
}) {
  const [copied, setCopied] = useState(false);

  const onCopy = async () => {
    try {
      await navigator.clipboard.writeText(code);
      setCopied(true);
      setTimeout(() => setCopied(false), 1500);
    } catch {
      // ignore
    }
  };

  return (
    <div className="overflow-hidden rounded-lg border border-slate-200 bg-slate-900">
      <div className="flex items-center justify-between border-b border-slate-700 bg-slate-800 px-3 py-2 text-xs text-slate-300">
        <span>{filename ?? language}</span>
        <div className="flex gap-2">
          {downloadUrl && (
            <a
              className="rounded bg-slate-700 px-2 py-1 text-slate-100 no-underline hover:bg-slate-600"
              href={downloadUrl}
              download
            >
              下载
            </a>
          )}
          <button
            type="button"
            onClick={onCopy}
            className="rounded bg-slate-700 px-2 py-1 text-slate-100 hover:bg-slate-600"
          >
            {copied ? "已复制" : "复制"}
          </button>
        </div>
      </div>
      <pre className="max-h-[28rem] overflow-auto p-3 text-xs leading-relaxed text-slate-100">
        <code>{code}</code>
      </pre>
    </div>
  );
}
