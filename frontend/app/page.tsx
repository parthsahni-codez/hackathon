"use client";

import { useRouter } from "next/navigation";
import { useRef, useState } from "react";
import { Header } from "@/components/Header";
import { RepairConsole, type TerminalLine } from "@/components/RepairConsole";
import { submitRepository } from "@/lib/api";
import type { AgentStatus } from "@/lib/types";

const DEMO_LINES: TerminalLine[] = [
  { text: "~/projects/acme-app $ deployr repair --repo github.com/acme/api", tone: "muted" },
  { text: "Forking repository into sandbox…", tone: "accent" },
  { text: "Running npm install in isolated container", tone: "muted" },
  { text: "Build failed — TS2322 type error in src/index.ts", tone: "error" },
  { text: "Build Analyzer → Planner → Refactor → Reviewer", tone: "accent" },
  { text: "Applying validated unified diff patches…", tone: "muted" },
  { text: "Rebuild passed", tone: "success" },
  { text: "Opening pull request ai/fix-build-…", tone: "accent" },
];

const DEMO_AGENTS: AgentStatus[] = [
  { name: "build_analyzer", label: "Build Analyzer", state: "done", detail: "3 errors classified" },
  { name: "planner", label: "Planner", state: "done", detail: "2-file repair plan" },
  { name: "refactor", label: "Refactor", state: "running", detail: "Generating diffs" },
  { name: "reviewer", label: "Reviewer", state: "idle", detail: "Awaiting patch" },
  { name: "security", label: "Security", state: "idle", detail: "Static analysis" },
];

export default function LandingPage() {
  const router = useRouter();
  const formRef = useRef<HTMLFormElement>(null);
  const [url, setUrl] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const scrollToForm = () => formRef.current?.scrollIntoView({ behavior: "smooth" });

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    setError(null);
    setLoading(true);
    try {
      const res = await submitRepository(url.trim());
      router.push(`/repair/${res.session_id}`);
    } catch (err) {
      setError((err as Error).message);
    } finally {
      setLoading(false);
    }
  }

  return (
    <>
      <div className="h-1 w-full bg-success" />
      <Header onGetStarted={scrollToForm} />

      <main className="relative flex flex-grow flex-col justify-center overflow-hidden">
        <div className="pointer-events-none absolute -left-1/4 top-0 -z-10 h-full w-1/2 -translate-x-1/4 -translate-y-1/4 rounded-full bg-secondary-container opacity-20 blur-[120px] mix-blend-screen" />

        <div className="mx-auto grid w-full max-w-container-max grid-cols-1 items-center gap-12 px-6 py-24 md:px-12 md:py-32 lg:grid-cols-2">
          <div className="z-10 flex flex-col items-start gap-6">
            <h1 className="max-w-2xl text-display-lg font-bold text-primary">
              Your fastest path to production for{" "}
              <span className="bg-gradient-to-r from-secondary-container to-tertiary-fixed-dim bg-clip-text text-transparent">
                any app
              </span>
            </h1>
            <p className="max-w-xl text-body-lg text-on-surface-variant">
              Paste a public GitHub repo — Deployr clones it in an isolated sandbox, runs your build, and uses
              specialized AI agents to fix failures and open a PR.
            </p>

            <form
              ref={formRef}
              onSubmit={handleSubmit}
              className="flex w-full max-w-xl flex-col gap-3 pt-2 sm:flex-row"
            >
              <input
                type="url"
                required
                value={url}
                onChange={(e) => setUrl(e.target.value)}
                placeholder="https://github.com/owner/repo"
                className="flex-1 rounded border border-outline-variant bg-surface-container-low px-4 py-3 font-mono text-body-md text-on-surface placeholder:text-on-surface-variant focus:border-secondary-container focus:outline-none focus:ring-1 focus:ring-secondary-container"
              />
              <button
                type="submit"
                disabled={loading}
                className="flex items-center justify-center gap-2 rounded bg-primary px-6 py-3 text-label-md font-semibold text-on-primary transition-colors hover:bg-primary-fixed disabled:opacity-60"
              >
                {loading ? "Starting…" : "Repair repo"}
                <span className="material-symbols-outlined text-[18px]">arrow_forward</span>
              </button>
            </form>
            {error && <p className="text-body-md text-error">{error}</p>}
            <p className="text-body-md text-on-surface-variant">Public Node.js / TypeScript repos only (MVP).</p>
          </div>

          <RepairConsole lines={DEMO_LINES} agents={DEMO_AGENTS} title="deployr-cli" region="us-east-1" />
        </div>
      </main>
    </>
  );
}
