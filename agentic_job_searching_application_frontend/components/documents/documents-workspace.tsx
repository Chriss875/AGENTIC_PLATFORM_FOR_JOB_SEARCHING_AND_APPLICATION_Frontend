"use client";

import { useEffect, useRef, useState, type ChangeEvent, type FormEvent } from "react";
import { Plus, Search, Upload } from "lucide-react";
import { useDashboardTheme } from "@/components/dashboard/dashboard-theme";
import type { DocumentAction, DocumentKind, DocumentSource, JobDocument } from "@/types/document";
import { documentExtension, filterDocuments, validateDocumentFile } from "@/lib/document-utils";
import DocumentCard from "./document-card";
import DocumentDialog from "./document-dialog";
import DocumentFilters from "./document-filters";
import DocumentCategorySwitch from "./document-category-switch";

export default function DocumentsWorkspace({ initialDocuments }: { initialDocuments: JobDocument[] }) {
  const isDarkMode = useDashboardTheme();
  const [documents, setDocuments] = useState(initialDocuments);
  const [kind, setKind] = useState<DocumentKind>("resume");
  const [source, setSource] = useState<DocumentSource | "all">("all");
  const [view, setView] = useState<"grid" | "list">("grid");
  const [query, setQuery] = useState("");
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");
  const [dialog, setDialog] = useState<{ action: DocumentAction; id: string } | null>(null);
  const [name, setName] = useState("");
  const inputRef = useRef<HTMLInputElement>(null);
  const dialogRef = useRef<HTMLDialogElement>(null);
  const objectUrls = useRef(new Set<string>());
  const visibleDocuments = filterDocuments(documents, kind, source, query);
  const activeDocument = documents.find((document) => document.id === dialog?.id);
  const border = isDarkMode ? "border-zinc-700" : "border-zinc-200";
  const muted = isDarkMode ? "text-zinc-400" : "text-zinc-500";
  const categoryLabel = kind === "resume" ? "resume"
    : kind === "cover-letter" ? "cover letter" : "academic transcript";
  const categoryTitle = kind === "resume" ? "Resumes"
    : kind === "cover-letter" ? "Cover Letter" : "Academic Transcript";

  useEffect(() => {
    const urls = objectUrls.current;
    return () => {
      urls.forEach((url) => URL.revokeObjectURL(url));
      urls.clear();
    };
  }, []);

  function openAction(action: DocumentAction, document: JobDocument) {
    setDialog({ action, id: document.id });
    setName(document.name);
    dialogRef.current?.showModal();
  }

  function addFiles(event: ChangeEvent<HTMLInputElement>) {
    const files = Array.from(event.target.files ?? []);
    const added: JobDocument[] = [];
    const errors: string[] = [];
    for (const file of files) {
      const problem = validateDocumentFile(file);
      const extension = documentExtension(file.name);
      if (problem || !extension) {
        errors.push(problem ?? `${file.name}: unsupported file.`);
        continue;
      }
      try {
        const url = URL.createObjectURL(file);
        objectUrls.current.add(url);
        added.push({
          id: crypto.randomUUID(),
          name: file.name.replace(/\.[^.]+$/, ""),
          kind, source: "uploaded", extension,
          createdAt: new Date().toISOString(), url,
        });
      } catch {
        errors.push(`${file.name}: the file could not be opened. Please try again.`);
      }
    }
    if (added.length > 0) {
      setDocuments((previous) => [...added, ...previous]);
      setSource("all");
      setQuery("");
    }
    setMessage(added.length ? `Added ${added.length} ${added.length === 1 ? "file" : "files"} to ${categoryTitle}.` : "");
    setError(errors.join(" "));
    event.target.value = "";
  }

  function renameDocument(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const nextName = name.trim();
    if (!activeDocument || !nextName) return;
    setDocuments((previous) => previous.map((document) =>
      document.id === activeDocument.id ? { ...document, name: nextName } : document,
    ));
    setMessage(`Document renamed to ${nextName}.`);
    setError("");
    dialogRef.current?.close();
  }

  function deleteDocument() {
    if (!activeDocument) return;
    const deleted = activeDocument;
    dialogRef.current?.close();
    setDocuments((previous) => previous.filter((document) => document.id !== deleted.id));
    if (objectUrls.current.delete(deleted.url)) URL.revokeObjectURL(deleted.url);
    setMessage(`${deleted.name} removed from this page.`);
    setError("");
  }

  function changeKind(nextKind: DocumentKind) {
    setKind(nextKind);
    setQuery("");
    setSource("all");
    setMessage("");
    setError("");
  }

  return (
    <div className="min-w-0 p-4 sm:p-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <DocumentCategorySwitch value={kind} onChange={changeKind} />
        <div className="ml-auto flex w-full items-center justify-end gap-3 sm:w-auto">
        <div className={`flex min-h-10 min-w-0 flex-1 items-center gap-2 rounded-xl border px-3 sm:w-64 sm:flex-none ${border}`}>
          <Search size={16} aria-hidden="true" className={muted} />
          <input type="search" aria-label="Search files" placeholder="Search files" value={query}
            onChange={(event) => setQuery(event.target.value)}
            className="min-w-0 flex-1 bg-transparent py-2 text-sm outline-none focus-visible:underline" />
        </div>
        <button type="button" onClick={() => inputRef.current?.click()}
          className={`flex min-h-10 items-center gap-2 rounded-xl border px-4 text-sm focus-visible:outline-2 focus-visible:outline-blue-600 ${border}`}>
          <Upload size={16} aria-hidden="true" /> Add file
        </button>
        <DocumentFilters kind={kind} source={source} view={view}
          onSourceChange={setSource} onViewChange={setView} />
        </div>
      </div>
      <input ref={inputRef} type="file" multiple
        accept=".pdf,.doc,.docx,application/pdf,application/msword,application/vnd.openxmlformats-officedocument.wordprocessingml.document"
        onChange={addFiles} className="hidden" aria-label={`Add ${categoryLabel} files`} />

      <p className={`mt-3 text-xs leading-5 ${muted}`}>
        PDF, DOC, or DOCX · Up to 10 MB per file. Added files stay in this page session.
      </p>
      <p role="status" className={`mt-2 text-sm ${muted}`}>{message}</p>
      {error && <p role="alert" className={`mt-2 text-sm ${isDarkMode ? "text-red-400" : "text-red-600"}`}>{error}</p>}

      <section aria-label={categoryTitle} className="mt-6">
        {visibleDocuments.length === 0 && (
          <div className={`mb-5 text-sm ${muted}`}>
            <p>{query.trim() || source !== "all" ? "No documents match your search or filters." : `No ${categoryLabel}s yet. Add your first file.`}</p>
            {(query.trim() || source !== "all") && (
              <button type="button" onClick={() => { setQuery(""); setSource("all"); }}
                className="mt-2 rounded px-1 py-1 underline focus-visible:outline-2 focus-visible:outline-blue-600">
                Clear search and filters
              </button>
            )}
          </div>
        )}
        <div className={view === "grid"
          ? "grid grid-cols-1 items-start gap-x-10 gap-y-8 sm:grid-cols-[repeat(auto-fill,minmax(240px,280px))]"
          : "space-y-3"}>
          {visibleDocuments.map((document) => (
            <DocumentCard key={document.id} document={document} view={view} onAction={openAction} />
          ))}
          <button type="button" onClick={() => inputRef.current?.click()}
            aria-label={`Add a new ${categoryLabel}`}
            className={`text-left focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-blue-600 ${view === "list" ? `flex w-full items-center gap-3 rounded-xl border p-4 ${border}` : ""}`}>
            <span className={`flex items-center justify-center ${muted} ${view === "grid"
              ? `aspect-[0.77] w-full border ${border} ${isDarkMode ? "bg-zinc-900" : "bg-white"}`
              : "size-8"}`}>
              <Plus size={view === "grid" ? 60 : 24} strokeWidth={1.5} aria-hidden="true" />
            </span>
            <span className={`block text-sm font-semibold ${view === "grid" ? "mt-2" : ""}`}>
              {kind === "resume" ? "New Resume"
                : kind === "cover-letter" ? "New Cover Letter" : "Add Academic Transcript"}
            </span>
          </button>
        </div>
      </section>
      <DocumentDialog dialogRef={dialogRef} document={activeDocument}
        action={dialog?.action ?? "view"} name={name} onNameChange={setName}
        onClose={() => setDialog(null)} onRename={renameDocument} onDelete={deleteDocument} />
    </div>
  );
}
