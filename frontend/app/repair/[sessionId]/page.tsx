"use client";

import Link from "next/link";
import { useParams } from "next/navigation";
import { Header } from "@/components/Header";
import { RepairConsole } from "@/components/RepairConsole";
import { cancelSession } from "@/lib/api";
import { useRepairSession } from "@/lib/useRepairSession";

export default function RepairSessionPage() {
  const params = useParams();
  const sessionId = typeof params.sessionId === "string" ? params.sessionId : null;
  const { session, lines, agents } = useRepairSession(sessionId);

  const isTerminal = session?.status && ["COMPLETED", "FAILED", "CANCELLED"].includes(session.status);

  async function handleCancel() {
    if (!sessionId) return;
    try {
      await cancelSession(sessionId);
    } catch {
      /* ignore */
    }
  }

  return (
    <>
      <div className="h-1 w-full bg-success" />
      <Header />

      <main className="mx-auto max-w-container-max px-6 py-12 md:px-12">
        <div className="mb-8 flex flex-col gap-4 md:flex-row md:items-end md:justify-between">
          <div>
            <Link
              href="/"
              className="mb-2 inline-flex items-center gap-1 text-body-md text-on-surface-variant hover:text-primary"
            >
              <span className="material-symbols-outlined text-[16px]">arrow_back</span>
              Back
            </Link>
            <h1 className="text-headline-lg font-semibold text-primary">Repair session</h1>
            <p className="mt-1 font-mono text-body-md text-on-surface-variant">{sessionId}</p>
            {session?.repository && (
              <p className="mt-2 text-body-md text-on-surface-variant">
                {session.repository.owner}/{session.repository.name}
              </p>
            )}
          </div>

          <div className="flex flex-wrap items-center gap-3">
            <StatusBadge status={session?.status || "PENDING"} />
            {!isTerminal && sessionId && (
              <button
                type="button"
                onClick={handleCancel}
                className="rounded border border-outline-variant px-4 py-2 text-label-md text-on-surface-variant hover:border-error hover:text-error"
              >
                Cancel
              </button>
            )}
            {session?.pr_url && (
              <a
                href={session.pr_url}
                target="_blank"
                rel="noreferrer"
                className="rounded bg-primary px-4 py-2 text-label-md font-medium text-on-primary hover:bg-primary-fixed"
              >
                View PR
              </a>
            )}
          </div>
        </div>

        {session?.error_message && (
          <div className="mb-6 rounded-lg border border-error-container bg-error-container/20 p-4 text-body-md text-error">
            {session.error_message}
          </div>
        )}

        <RepairConsole
          lines={lines}
          agents={agents}
          title={`session-${sessionId?.slice(0, 8)}`}
          region={session?.status || "connecting"}
        />

        {session?.current_iteration != null && (
          <p className="mt-4 text-body-md text-on-surface-variant">
            Iteration {session.current_iteration}
            {session.iteration_count != null && ` / ${session.iteration_count} completed`}
          </p>
        )}
      </main>
    </>
  );
}

function StatusBadge({ status }: { status: string }) {
  const colors: Record<string, string> = {
    COMPLETED: "bg-success/10 text-success",
    FAILED: "bg-error-container/30 text-error",
    CANCELLED: "text-on-surface-variant border border-outline-variant",
    RUNNING: "bg-secondary-container/30 text-secondary animate-pulse",
    BUILDING: "bg-secondary-container/30 text-secondary animate-pulse",
    PENDING: "bg-surface-bright text-on-surface-variant",
  };
  return (
    <span className={`rounded px-3 py-1 font-mono text-label-md ${colors[status] || colors.PENDING}`}>
      {status}
    </span>
  );
}
