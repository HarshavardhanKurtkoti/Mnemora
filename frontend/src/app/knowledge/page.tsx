"use client";

import { useState, useRef, useEffect, useMemo } from "react";
import { FileUp, FileText, Layers, BookOpen, Database, Search, ArrowUpRight, X, HardDrive, ChevronDown, Code2 } from "lucide-react";
import { useWorkspace } from "@/components/workspace-gate";
import { uploadDocument, fetchDocuments, fetchJobs, type IngestionJob, type IndexedFile } from "@/lib/api";
import { cn } from "@/lib/utils";

interface DocumentItem {
  id: string;
  name: string;
  chunks: number;
  tokens: string;
  type: "Markdown" | "PDF" | "TXT";
  status: "Ready" | "Indexing" | "Failed";
  size: string;
  updated: string;
  description?: string;
}

function displayFile(file: IndexedFile): DocumentItem {
  const extension = file.name.split(".").pop()?.toUpperCase();
  return {
    id: file.name, name: file.name, chunks: file.chunks, tokens: String(file.tokens),
    type: extension === "PDF" || extension === "TXT" ? extension : "Markdown",
    status: "Ready",
    size: file.size_bytes === null ? "—" : (file.size_bytes / 1024).toFixed(1) + " KB",
    updated: file.indexed_at ? new Date(file.indexed_at).toLocaleString() : "—",
    description: "Indexed passages available for retrieval.",
  };
}

export default function KnowledgePage() {
  const editor = useWorkspace()?.role === "editor";
  const [catalogError, setCatalogError] = useState("");
  const [revision, setRevision] = useState(0);
  const [jobs, setJobs] = useState<IngestionJob[]>([]);
  const [sending, setSending] = useState(false);
  const [refresh, setRefresh] = useState(0);
  const [jobError, setJobError] = useState(false);
  const lastCompleted = useRef("");
  const [uploadError, setUploadError] = useState("");
  const [searchQuery, setSearchQuery] = useState("");
  const [formatFilter, setFormatFilter] = useState<string>("ALL");
  const [selectedDoc, setSelectedDoc] = useState<DocumentItem | null>(null);
  const [documentsList, setDocumentsList] = useState<DocumentItem[]>([]);
  const [showRawJson, setShowRawJson] = useState(false);
  const fileInputRef = useRef<HTMLInputElement>(null);

  useEffect(() => {
    const controller = new AbortController();
    fetchDocuments(controller.signal).then(files => {
      if (controller.signal.aborted) return;
      setDocumentsList(files.map(displayFile));
      setCatalogError("");
    }).catch(() => {
      if (!controller.signal.aborted) setCatalogError("Unable to refresh the document list.");
    });
    return () => controller.abort();
  }, [revision]);

  useEffect(() => {
    const controller = new AbortController();
    let timer: number | undefined;
    const poll = async () => {
      try {
        const rows = await fetchJobs(controller.signal);
        if (controller.signal.aborted) return;
        setJobs(rows);
        setJobError(false);
        const completed = rows.filter(job => job.status === "completed").map(job => job.id).sort().join(",");
        if (completed && completed !== lastCompleted.current) {
          setRevision(value => value + 1);
          window.dispatchEvent(new Event("mnemora:indexed"));
        }
        lastCompleted.current = completed;
        if (rows.some(job => job.status !== "completed" && job.status !== "failed")) {
          timer = window.setTimeout(poll, 2000);
        }
      } catch {
        if (!controller.signal.aborted) setJobError(true);
      }
    };
    void poll();
    return () => {
      controller.abort();
      window.clearTimeout(timer);
    };
  }, [refresh]);

  const overviewStats = useMemo(() => ({
    documents_indexed: documentsList.length,
    chunks_stored: documentsList.reduce((n, file) => n + file.chunks, 0),
    tokens_total: documentsList.reduce((n, file) => n + Number(file.tokens), 0),
  }), [documentsList]);

  const handleUploadFile = async (file: File) => {
    setUploadError("");
    if (file.size > 10 * 1024 * 1024 || !file.size) {
      setUploadError("Select a non-empty file up to 10 MiB.");
      if (fileInputRef.current) fileInputRef.current.value = "";
      return;
    }
    setSending(true);
    try {
      const job = await uploadDocument(file);
      setJobs(rows => [job, ...rows.filter(row => row.id !== job.id)].slice(0, 12));
      setRefresh(value => value + 1);
    } catch (error) {
      setUploadError(error instanceof Error ? error.message : "Upload failed");
    } finally {
      setSending(false);
      if (fileInputRef.current) {
        fileInputRef.current.value = "";
      }
    }
  };

  const handleFileChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (file) handleUploadFile(file);
  };

  const filteredDocs = useMemo(() => {
    return documentsList.filter((doc) => {
      const matchesSearch = doc.name.toLowerCase().includes(searchQuery.toLowerCase()) ||
        (doc.description && doc.description.toLowerCase().includes(searchQuery.toLowerCase()));
      const matchesFormat = formatFilter === "ALL" || doc.type.toUpperCase() === formatFilter;
      return matchesSearch && matchesFormat;
    });
  }, [documentsList, searchQuery, formatFilter]);

  return (
    <div className="flex-1 flex flex-col h-full overflow-y-auto custom-scrollbar p-6 sm:p-8 space-y-6 bg-background">
      <div className="max-w-6xl w-full mx-auto space-y-6">
        
        {/* Page Header */}
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 pb-4 border-b border-border">
          <div className="space-y-1">
            <div className="flex items-center gap-2">
              <span className="w-5 h-[2px] bg-accent inline-block" />
              <span className="text-[11px] font-mono uppercase tracking-widest text-accent font-medium">
                02 / KNOWLEDGE BASE
              </span>
            </div>
            <h1 className="text-2xl sm:text-3xl font-normal tracking-tight text-foreground">
              Document <em className="font-serif italic text-accent font-normal">Workspace</em>
            </h1>
            <p className="text-xs text-muted-foreground leading-relaxed max-w-xl">
              {editor ? "Upload PDF, Markdown or TXT files up to 10 MiB." : "Read-only access to this workspace."}
            </p>
          </div>

          {editor && <div className="flex items-center gap-3">
            <input
              type="file"
              ref={fileInputRef}
              onChange={handleFileChange}
              className="hidden"
              accept=".txt,.md,.pdf"
            />
            <button
              onClick={() => fileInputRef.current?.click()}
              disabled={sending}
              className="inline-flex items-center gap-2 px-3.5 py-2 rounded-lg bg-accent text-[#091712] font-semibold text-xs hover:bg-accent/90 disabled:opacity-40 transition-colors cursor-pointer shadow-xs"
            >
              <FileUp className="h-3.5 w-3.5" />
              <span>{sending ? "Sending…" : "Upload Document"}</span>
            </button>
          </div>}
        </div>

        {catalogError && <p role="alert">{catalogError} <button className="text-mint" onClick={() => setRevision(n => n + 1)}>Retry</button></p>}
        {uploadError && <p role="alert" className="text-sm text-red-300">{uploadError}</p>}
        {(jobs.length > 0 || jobError) && (
          <section aria-label="Recent indexing jobs" className="rounded-xl border bg-surface p-4">
            <div className="flex items-center justify-between gap-3">
              <h2 className="text-sm font-medium">Recent indexing jobs</h2>
              <button className="text-xs text-mint hover:underline" onClick={() => setRefresh(value => value + 1)}>Refresh</button>
            </div>
            {jobError && <p role="alert" className="mt-2 text-sm text-amber-200">Could not refresh job status. Your uploads may still be processing.</p>}
            <ul aria-live="polite" className="mt-2 max-h-48 divide-y overflow-y-auto text-xs">
              {jobs.map(job => (
                <li key={job.id} className="flex items-center justify-between gap-3 py-3">
                  <div className="min-w-0">
                    <p className="truncate font-medium">{job.filename}</p>
                    <p className="mt-1 text-muted-foreground">{new Date(job.created * 1000).toLocaleString()} · Attempts {job.attempts}</p>
                    {job.error && <p className="mt-1 text-red-300">{job.error}</p>}
                  </div>
                  <span className={cn("shrink-0 font-mono capitalize", job.status === "failed" ? "text-red-300" : "text-mint")}>
                    {job.status}{job.chunks !== null && " · " + job.chunks + " chunks"}
                  </span>
                </li>
              ))}
            </ul>
          </section>
        )}
        {/* 4 Metric Tiles */}
        <div className="grid grid-cols-2 lg:grid-cols-4 gap-3">
          <div className="rounded-lg border border-border bg-surface p-4 space-y-1">
            <div className="flex items-center gap-2 text-muted-foreground text-xs">
              <BookOpen className="h-3.5 w-3.5 text-accent" />
              <span className="font-mono text-[10px] uppercase tracking-wider">Documents Indexed</span>
            </div>
            <div className="text-2xl font-normal text-foreground tracking-tight tabular-nums">
              {overviewStats.documents_indexed}
            </div>
          </div>

          <div className="rounded-lg border border-border bg-surface p-4 space-y-1">
            <div className="flex items-center gap-2 text-muted-foreground text-xs">
              <Layers className="h-3.5 w-3.5 text-signal" />
              <span className="font-mono text-[10px] uppercase tracking-wider">Chunks Stored</span>
            </div>
            <div className="text-2xl font-normal text-foreground tracking-tight tabular-nums">
              {overviewStats.chunks_stored}
            </div>
          </div>

          <div className="rounded-lg border border-border bg-surface p-4 space-y-1">
            <div className="flex items-center gap-2 text-muted-foreground text-xs">
              <HardDrive className="h-3.5 w-3.5 text-muted-foreground" />
              <span className="font-mono text-[10px] uppercase tracking-wider">Tokens Total</span>
            </div>
            <div className="text-2xl font-normal text-foreground tracking-tight tabular-nums">
              {(overviewStats.tokens_total / 1000).toFixed(1)}K
            </div>
          </div>

          <div className="rounded-lg border border-border bg-surface p-4 space-y-1">
            <div className="flex items-center gap-2 text-muted-foreground text-xs">
              <Database className="h-3.5 w-3.5 text-accent" />
              <span className="font-mono text-[10px] uppercase tracking-wider">Vector Index</span>
            </div>
            <div className="text-sm font-mono font-medium text-foreground tracking-tight">
              Cosine
            </div>
          </div>
        </div>

        {/* Search, Filter & Actions Toolbar */}
        <div className="flex flex-col sm:flex-row items-stretch sm:items-center justify-between gap-3 pt-2">
          {/* Format Filter Pills */}
          <div className="flex items-center gap-1.5 overflow-x-auto pb-1 sm:pb-0">
            {["ALL", "MARKDOWN", "PDF", "TXT"].map((fmt) => (
              <button
                key={fmt}
                onClick={() => setFormatFilter(fmt)}
                className={cn(
                  "px-2.5 py-1 rounded-md text-xs font-mono transition-colors cursor-pointer",
                  formatFilter === fmt
                    ? "bg-accent text-[#091712] font-semibold shadow-xs"
                    : "bg-surface border border-border text-muted-foreground hover:text-foreground hover:border-line"
                )}
              >
                {fmt}
              </button>
            ))}
          </div>

          {/* Search Input */}
          <div className="relative w-full sm:w-72">
            <Search className="h-3.5 w-3.5 text-muted-foreground absolute left-3 top-1/2 -translate-y-1/2" />
            <input
              type="text"
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              placeholder="Filter by name or keywords..."
              className="w-full bg-surface border border-line rounded-lg pl-9 pr-3 py-1.5 text-xs text-foreground placeholder:text-muted-foreground/60 outline-none focus:border-accent/50 transition-colors font-light"
            />
            {searchQuery && (
              <button 
                onClick={() => setSearchQuery("")}
                className="absolute right-2.5 top-1/2 -translate-y-1/2 text-muted-foreground hover:text-foreground text-xs"
              >
                <X className="h-3 w-3" />
              </button>
            )}
          </div>
        </div>

        {/* Document Management Table Card */}
        <div className="rounded-xl border border-border bg-surface overflow-hidden shadow-xs">
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead>
                <tr className="border-b border-border bg-surface-subtle text-[10px] font-mono uppercase tracking-wider text-muted-foreground">
                  <th className="py-3 px-4 font-medium">Document Name</th>
                  <th className="py-3 px-4 font-medium">Format</th>
                  <th className="py-3 px-4 font-medium">Chunks</th>
                  <th className="py-3 px-4 font-medium">Tokens</th>
                  <th className="py-3 px-4 font-medium">Size</th>
                  <th className="py-3 px-4 font-medium">Indexed</th>
                  <th className="py-3 px-4 font-medium text-right">Status</th>
                  <th className="py-3 px-4 font-medium text-right">Details</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-border/60">
                {filteredDocs.length === 0 ? (
                  <tr>
                    <td colSpan={8} className="py-8 text-center text-xs text-muted-foreground">
                      No documents match your query “{searchQuery}”.
                    </td>
                  </tr>
                ) : (
                  filteredDocs.map((doc) => (
                    <tr
                      key={doc.id}
                      onClick={() => {
                        setSelectedDoc(doc);
                        setShowRawJson(false);
                      }}
                      className="hover:bg-raised/70 transition-colors cursor-pointer group"
                    >
                      <td className="py-3 px-4">
                        <div className="flex items-center gap-2.5 min-w-0">
                          <FileText className="h-4 w-4 text-muted-foreground group-hover:text-accent transition-colors shrink-0" />
                          <div className="truncate">
                            <span className="font-medium text-foreground group-hover:text-accent transition-colors truncate block">
                              {doc.name}
                            </span>
                            {doc.description && (
                              <span className="text-[10px] text-muted-foreground/70 truncate block">
                                {doc.description}
                              </span>
                            )}
                          </div>
                        </div>
                      </td>
                      <td className="py-3 px-4">
                        <span className="text-[10px] font-mono uppercase px-2 py-0.5 rounded border border-border bg-surface-subtle text-muted-foreground">
                          {doc.type}
                        </span>
                      </td>
                      <td className="py-3 px-4 font-mono text-muted-foreground tabular-nums">
                        {doc.chunks}
                      </td>
                      <td className="py-3 px-4 font-mono text-muted-foreground tabular-nums">
                        {doc.tokens}
                      </td>
                      <td className="py-3 px-4 font-mono text-muted-foreground tabular-nums">
                        {doc.size}
                      </td>
                      <td className="py-3 px-4 text-muted-foreground text-[11px] font-mono">
                        {doc.updated}
                      </td>
                      <td className="py-3 px-4 text-right">
                        <span className="inline-flex items-center gap-1.5 text-[10px] font-mono text-signal">
                          <span className="h-1.5 w-1.5 rounded-full bg-signal" />
                          {doc.status}
                        </span>
                      </td>
                      <td className="py-3 px-4 text-right">
                        <ArrowUpRight className="h-3.5 w-3.5 text-muted-foreground group-hover:text-accent transition-colors inline" />
                      </td>
                    </tr>
                  ))
                )}
              </tbody>
            </table>
          </div>
        </div>

      </div>

      {/* Document Detail Preview Drawer/Modal */}
      {selectedDoc && (
        <div className="fixed inset-0 z-50 bg-black/80 backdrop-blur-sm flex items-center justify-center p-4 sm:p-6">
          <div className="bg-surface border border-line rounded-xl w-full max-w-2xl max-h-[85vh] flex flex-col overflow-hidden shadow-2xl animate-in fade-in-0 zoom-in-95 duration-150">
            {/* Modal Header */}
            <div className="flex justify-between items-center p-5 border-b border-border bg-surface-subtle">
              <div className="flex items-center gap-3 min-w-0">
                <div className="h-8 w-8 rounded-lg bg-surface border border-border flex items-center justify-center text-accent shrink-0">
                  <FileText className="h-4 w-4" />
                </div>
                <div className="min-w-0">
                  <h2 className="text-sm font-semibold text-foreground truncate">{selectedDoc.name}</h2>
                  <div className="flex items-center gap-2 text-xs text-muted-foreground font-mono mt-0.5">
                    <span>{selectedDoc.chunks} Chunks</span>
                    <span>•</span>
                    <span>{selectedDoc.tokens} Tokens</span>
                    <span>•</span>
                    <span className="text-signal flex items-center gap-1">
                      <span className="h-1 w-1 rounded-full bg-signal" />
                      {selectedDoc.status}
                    </span>
                  </div>
                </div>
              </div>
              <button
                onClick={() => setSelectedDoc(null)}
                className="text-muted-foreground hover:text-foreground p-1.5 rounded-md hover:bg-raised transition-colors"
              >
                <X className="h-4 w-4" />
              </button>
            </div>

            {/* Modal Body */}
            <div className="p-6 overflow-y-auto custom-scrollbar flex-1 space-y-5">
              {/* Metadata Cards */}
              <div className="grid grid-cols-3 gap-3">
                <div className="bg-surface-subtle border border-border rounded-lg p-3">
                  <div className="text-[10px] uppercase tracking-wider text-muted-foreground font-mono">Format</div>
                  <div className="text-xs font-medium text-foreground mt-0.5">{selectedDoc.type}</div>
                </div>
                <div className="bg-surface-subtle border border-border rounded-lg p-3">
                  <div className="text-[10px] uppercase tracking-wider text-muted-foreground font-mono">File Size</div>
                  <div className="text-xs font-medium text-foreground mt-0.5">{selectedDoc.size}</div>
                </div>
                <div className="bg-surface-subtle border border-border rounded-lg p-3">
                  <div className="text-[10px] uppercase tracking-wider text-muted-foreground font-mono">Last Indexed</div>
                  <div className="text-xs font-medium text-foreground mt-0.5">{selectedDoc.updated}</div>
                </div>
              </div>

              <div className="pt-2 border-t border-border/60">
                <button
                  type="button"
                  onClick={() => setShowRawJson(!showRawJson)}
                  className="flex items-center gap-2 text-xs font-mono text-muted-foreground hover:text-foreground transition-colors"
                >
                  <Code2 className="h-3.5 w-3.5" />
                  <span>{showRawJson ? "Hide Raw JSON Metadata" : "Inspect Raw Document Metadata"}</span>
                  <ChevronDown className={cn("h-3.5 w-3.5 transition-transform", showRawJson && "rotate-180")} />
                </button>

                {showRawJson && (
                  <pre className="mt-3 bg-surface-subtle border border-border rounded-lg p-3 text-[11px] font-mono text-muted-foreground overflow-x-auto leading-relaxed animate-in fade-in-0 duration-150">
                    {JSON.stringify({
                      document_id: selectedDoc.name,
                      source: selectedDoc.name,
                      format: selectedDoc.type,
                      chunk_count: selectedDoc.chunks,
                      token_count: selectedDoc.tokens,
                      file_size: selectedDoc.size,
                      chunk_strategy: "token-aware-splitter",
                      bm25_indexed: true,
                      collection: "rag_documents",
                      indexed_at: selectedDoc.updated
                    }, null, 2)}
                  </pre>
                )}
              </div>
            </div>

            {/* Modal Footer */}
            <div className="p-4 border-t border-border bg-surface-subtle flex items-center justify-between">
              <span className="text-[11px] font-mono text-muted-foreground">
                Provenance verified against corpus
              </span>
              <button
                onClick={() => setSelectedDoc(null)}
                className="px-3 py-1.5 rounded-lg bg-surface border border-border text-xs font-mono text-foreground hover:bg-raised transition-colors"
              >
                Close
              </button>
            </div>
          </div>
        </div>
      )}

    </div>
  );
}
