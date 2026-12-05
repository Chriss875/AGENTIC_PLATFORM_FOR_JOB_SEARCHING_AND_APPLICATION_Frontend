import type { DocumentExtension, DocumentKind, DocumentSource, JobDocument } from "@/types/document";

export const MAX_DOCUMENT_SIZE = 10 * 1024 * 1024;

export function documentExtension(name: string): DocumentExtension | null {
  const extension = name.split(".").pop()?.toLowerCase();
  return extension === "pdf" || extension === "doc" || extension === "docx" ? extension : null;
}

export function validateDocumentFile(file: { name: string; size: number }): string | null {
  if (!documentExtension(file.name)) return `${file.name}: choose a PDF, DOC, or DOCX file.`;
  if (file.size === 0) return `${file.name}: the file is empty.`;
  if (file.size > MAX_DOCUMENT_SIZE) return `${file.name}: the maximum file size is 10 MB.`;
  return null;
}

export function filterDocuments(
  documents: JobDocument[], kind: DocumentKind,
  source: DocumentSource | "all", query: string,
) {
  const search = query.trim().toLowerCase();
  return documents.filter((document) =>
    document.kind === kind &&
    (source === "all" || document.source === source) &&
    document.name.toLowerCase().includes(search),
  );
}

export function downloadName(document: JobDocument) {
  return `${document.name.replace(/[\\/:*?"<>|]/g, "_")}.${document.extension}`;
}

export function documentDate(createdAt: string) {
  return new Intl.DateTimeFormat("en-GB", {
    day: "numeric", month: "short", year: "numeric", timeZone: "UTC",
  }).format(new Date(createdAt));
}
