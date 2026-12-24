"use client";

import { LoaderCircle } from "lucide-react";

const labels: Record<string, string> = {
  inspect: "Comparing retrieval strategies",
  retrieval: "Searching your documents",
  reranking: "Ranking passages by relevance",
  generation: "Writing the answer and checking citations",
};

export function PipelineProgress({ isActive, stage }: { isActive: boolean; stage: string }) {
  if (!isActive) return null;
  return (
    <div role="status" className="my-6 flex items-center gap-3 rounded-xl border border-emerald-400/20 bg-emerald-400/5 p-5 text-sm text-emerald-300">
      <LoaderCircle className="size-4 animate-spin motion-reduce:animate-none" aria-hidden />
      {labels[stage] ?? "Connecting to your workspace"}…
    </div>
  );
}
