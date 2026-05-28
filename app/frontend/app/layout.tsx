import type { Metadata } from "next";
import Link from "next/link";
import "./globals.css";

export const metadata: Metadata = {
  title: "AI Coding Navigator",
  description: "从产品想法到开源选型、二开规划与 Docker 部署的 AI 助手",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="zh">
      <body className="min-h-screen font-sans">
        <header className="border-b border-slate-200 bg-white">
          <div className="mx-auto flex max-w-page items-center justify-between px-6 py-4">
            <Link href="/" className="text-lg font-semibold text-brand no-underline">
              AI Coding Navigator
            </Link>
            <nav className="flex gap-4 text-sm text-slate-600">
              <a href="https://github.com" target="_blank" rel="noreferrer">
                GitHub
              </a>
              <Link href="/settings" className="no-underline">设置</Link>
              <Link href="/" className="no-underline">新建想法</Link>
            </nav>
          </div>
        </header>
        <main className="mx-auto max-w-page px-6 py-8">{children}</main>
        <footer className="border-t border-slate-200 bg-white py-6 text-center text-xs text-slate-500">
          MVP v0.1 · 不替代法律意见 · 不在生成内容中写入真实密钥
        </footer>
      </body>
    </html>
  );
}
