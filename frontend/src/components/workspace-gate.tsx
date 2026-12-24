"use client";

import { createContext, useContext, useEffect, useState, type FormEvent, type ReactNode } from "react";
import { connectWorkspace, endSession, type Workspace } from "@/lib/api";

const WorkspaceContext = createContext<Workspace | null>(null);
export const useWorkspace = () => useContext(WorkspaceContext);

export function WorkspaceGate({ children }: { children: ReactNode }) {
  const [workspace, setWorkspace] = useState<Workspace | null>(null);
  const [busy, setBusy] = useState(true);
  const [message, setMessage] = useState("");

  useEffect(() => {
    const controller = new AbortController();
    connectWorkspace("", controller.signal)
      .then(setWorkspace)
      .catch(error => {
        if (!controller.signal.aborted) setMessage(error.message);
      })
      .finally(() => {
        if (!controller.signal.aborted) setBusy(false);
      });
    return () => controller.abort();
  }, []);

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const key = String(new FormData(event.currentTarget).get("key") ?? "").trim();
    event.currentTarget.reset();
    setBusy(true);
    setMessage("");
    try {
      setWorkspace(await connectWorkspace(key));
    } catch (error) {
      setMessage(error instanceof Error ? error.message : "Could not open this workspace.");
    } finally {
      setBusy(false);
    }
  }

  if (workspace) return (
    <WorkspaceContext.Provider value={workspace}>
      {workspace.authenticated && (
        <div className="flex justify-between gap-3 border-b border-line bg-surface px-5 py-2 font-mono text-xs">
          <span className="truncate text-mint">{workspace.workspace} · {workspace.role}</span>
          <button className="shrink-0 hover:underline" onClick={endSession}>Lock workspace</button>
        </div>
      )}
      {children}
    </WorkspaceContext.Provider>
  );

  return (
    <main className="grid flex-1 place-items-center overflow-auto p-6">
      <form onSubmit={submit} className="w-full max-w-md space-y-5 rounded-xl border border-line bg-surface p-7">
        <span className="font-mono text-xs uppercase tracking-widest text-mint">Mnemora / Workspace</span>
        <h1 className="text-3xl tracking-tight">Open your workspace</h1>
        <label className="block text-sm">Workspace key
          <input name="key" type="password" autoComplete="off" disabled={busy}
            className="mt-2 block w-full rounded-lg border bg-background p-3 font-mono focus:outline-mint" />
        </label>
        <p className="text-sm text-muted-foreground">The key stays in memory until you reload or lock this tab.</p>
        {message && <p role="alert" className="text-sm text-amber-200">{message}</p>}
        <button disabled={busy} className="w-full rounded-lg bg-mint p-3 font-medium text-background disabled:opacity-60">
          {busy ? "Connecting…" : "Open workspace"}
        </button>
      </form>
    </main>
  );
}
