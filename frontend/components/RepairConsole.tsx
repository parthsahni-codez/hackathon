"use client";

import type { AgentStatus } from "@/lib/types";

export type TerminalLine = {
  text: string;
  tone?: "default" | "accent" | "success" | "error" | "muted";
};

type RepairConsoleProps = {
  lines: TerminalLine[];
  agents: AgentStatus[];
  region?: string;
  title?: string;
};

function toneClass(tone: TerminalLine["tone"]) {
  switch (tone) {
    case "accent":
      return "text-tertiary-fixed";
    case "success":
      return "text-success";
    case "error":
      return "text-error";
    case "muted":
      return "text-on-surface-variant opacity-60";
    default:
      return "text-on-surface-variant";
  }
}

function agentBadge(state: AgentStatus["state"]) {
  switch (state) {
    case "running":
      return "bg-secondary-container/30 text-secondary border border-secondary-container animate-pulse";
    case "done":
      return "bg-success/10 text-success";
    case "error":
      return "bg-error-container/40 text-error";
    default:
      return "bg-surface-bright text-on-surface-variant border border-outline-variant";
  }
}

export function RepairConsole({ lines, agents, region = "sandbox", title = "deployr-repair" }: RepairConsoleProps) {
  return (
    <div className="relative z-10 flex aspect-square w-full flex-col overflow-hidden rounded-xl border border-outline-variant bg-black shadow-2xl md:aspect-auto md:h-[500px]">
      <div className="flex h-10 shrink-0 items-center gap-2 border-b border-outline-variant bg-surface-container-lowest px-4">
        <div className="h-3 w-3 rounded-full bg-outline-variant" />
        <div className="h-3 w-3 rounded-full bg-outline-variant" />
        <div className="h-3 w-3 rounded-full bg-outline-variant" />
        <div className="ml-auto flex items-center gap-2">
          <span className="material-symbols-outlined text-[14px] text-on-surface-variant">terminal</span>
          <span className="font-mono text-label-md text-on-surface-variant">{title}</span>
        </div>
      </div>

      <div className="grid h-full min-h-0 flex-grow grid-cols-1 md:grid-cols-5">
        <div className="flex min-h-0 flex-col border-r border-outline-variant bg-black p-4 font-mono text-code-block md:col-span-2">
          <div className="flex-1 space-y-1 overflow-y-auto">
            {lines.length === 0 ? (
              <p className="text-on-surface-variant">Waiting for repair session…</p>
            ) : (
              lines.map((line, i) => (
                <div key={i} className={toneClass(line.tone)}>
                  {line.text}
                </div>
              ))
            )}
          </div>
        </div>

        <div className="flex min-h-0 flex-col gap-4 overflow-y-auto bg-surface-container-low p-4 md:col-span-3">
          <div className="flex items-center justify-between border-b border-outline-variant pb-2">
            <div className="flex items-center gap-2">
              <span className="h-2 w-2 animate-pulse rounded-full bg-success" />
              <span className="font-mono text-label-md tracking-widest text-primary">REPAIR AGENTS</span>
            </div>
            <span className="text-body-md text-on-surface-variant">{region}</span>
          </div>

          {agents.map((agent) => (
            <div
              key={agent.name}
              className={`flex flex-col gap-2 rounded-lg border p-4 ${
                agent.state === "running"
                  ? "border-outline-variant border-t-2 border-t-success bg-surface-container"
                  : "border-[#27272A] bg-surface-container"
              }`}
            >
              <div className="flex items-start justify-between">
                <div>
                  <h3 className="font-mono text-label-md text-primary">{agent.label}</h3>
                  <p className="mt-1 font-mono text-[12px] text-on-surface-variant">{agent.detail || agent.name}</p>
                </div>
                <span className={`rounded px-2 py-1 font-mono text-[10px] ${agentBadge(agent.state)}`}>
                  {agent.state.toUpperCase()}
                </span>
              </div>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
