"use client";

/**
 * 极简 Markdown 渲染：支持 #/##/### 标题、列表、代码块、链接、行内 code、粗体、图片占位（不渲染图，转为链接）。
 * 不依赖第三方库；只做 README 摘要这种短文本，不追求 100% 兼容。
 */

function escapeHtml(s: string): string {
  return s
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;");
}

function inline(s: string): string {
  let out = escapeHtml(s);
  // images -> small "[image]" link
  out = out.replace(/!\[([^\]]*)\]\(([^)\s]+)(?:\s+"[^"]*")?\)/g, (_m, alt, url) => {
    return `<a href="${url}" target="_blank" rel="noreferrer" class="text-slate-400 underline">[image: ${alt || "img"}]</a>`;
  });
  // links
  out = out.replace(/\[([^\]]+)\]\(([^)\s]+)(?:\s+"[^"]*")?\)/g, (_m, text, url) => {
    return `<a href="${url}" target="_blank" rel="noreferrer" class="text-brand">${text}</a>`;
  });
  // bold + italic
  out = out.replace(/\*\*([^*]+)\*\*/g, "<strong>$1</strong>");
  out = out.replace(/(^|[^*])\*([^*\n]+)\*/g, "$1<em>$2</em>");
  // inline code
  out = out.replace(/`([^`]+)`/g, '<code class="rounded bg-slate-100 px-1 py-0.5 font-mono text-[12px]">$1</code>');
  return out;
}

function renderBlocks(md: string): string {
  const lines = md.split(/\r?\n/);
  const out: string[] = [];
  let i = 0;

  const flushList = (items: string[], ordered: boolean) => {
    if (!items.length) return;
    const tag = ordered ? "ol" : "ul";
    const cls = ordered ? "list-decimal" : "list-disc";
    out.push(`<${tag} class="${cls} space-y-1 pl-5">`);
    for (const it of items) out.push(`<li>${inline(it)}</li>`);
    out.push(`</${tag}>`);
  };

  while (i < lines.length) {
    const line = lines[i];

    // code fence
    if (line.trim().startsWith("```")) {
      const lang = line.trim().slice(3).trim();
      const buf: string[] = [];
      i += 1;
      while (i < lines.length && !lines[i].trim().startsWith("```")) {
        buf.push(lines[i]);
        i += 1;
      }
      i += 1; // skip closing
      out.push(
        `<pre class="overflow-x-auto rounded-md bg-slate-900 p-3 text-[12px] text-slate-100"><code data-lang="${lang}">${escapeHtml(
          buf.join("\n")
        )}</code></pre>`
      );
      continue;
    }

    // headings
    const h = line.match(/^(#{1,6})\s+(.+)$/);
    if (h) {
      const level = h[1].length;
      const cls =
        level === 1
          ? "mt-3 text-base font-semibold"
          : level === 2
          ? "mt-3 text-sm font-semibold"
          : "mt-2 text-sm font-medium";
      out.push(`<h${level} class="${cls} text-slate-800">${inline(h[2])}</h${level}>`);
      i += 1;
      continue;
    }

    // unordered list
    if (/^\s*[-*+]\s+/.test(line)) {
      const items: string[] = [];
      while (i < lines.length && /^\s*[-*+]\s+/.test(lines[i])) {
        items.push(lines[i].replace(/^\s*[-*+]\s+/, ""));
        i += 1;
      }
      flushList(items, false);
      continue;
    }

    // ordered list
    if (/^\s*\d+\.\s+/.test(line)) {
      const items: string[] = [];
      while (i < lines.length && /^\s*\d+\.\s+/.test(lines[i])) {
        items.push(lines[i].replace(/^\s*\d+\.\s+/, ""));
        i += 1;
      }
      flushList(items, true);
      continue;
    }

    // blockquote
    if (line.startsWith("> ")) {
      const buf: string[] = [];
      while (i < lines.length && lines[i].startsWith("> ")) {
        buf.push(lines[i].slice(2));
        i += 1;
      }
      out.push(
        `<blockquote class="border-l-4 border-slate-200 pl-3 text-slate-600">${inline(
          buf.join(" ")
        )}</blockquote>`
      );
      continue;
    }

    // paragraph (collect until blank line)
    if (line.trim()) {
      const buf: string[] = [line];
      i += 1;
      while (i < lines.length && lines[i].trim() && !/^(#{1,6}\s+|\s*[-*+]\s+|\s*\d+\.\s+|>\s|```)/.test(lines[i])) {
        buf.push(lines[i]);
        i += 1;
      }
      out.push(`<p>${inline(buf.join(" "))}</p>`);
      continue;
    }

    i += 1;
  }
  return out.join("\n");
}

export default function Markdown({ source, className = "" }: { source: string; className?: string }) {
  const html = renderBlocks(source || "");
  return (
    <div
      className={`prose prose-sm max-w-none text-slate-700 [&_a]:break-words ${className}`}
      dangerouslySetInnerHTML={{ __html: html }}
    />
  );
}
