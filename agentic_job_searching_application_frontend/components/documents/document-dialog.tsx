"use client";

import { Download, X } from "lucide-react";
import type { FormEvent, RefObject } from "react";
import { useDashboardTheme } from "@/components/dashboard/dashboard-theme";
import { downloadName } from "@/lib/document-utils";
import type { DocumentAction, JobDocument } from "@/types/document";
import PdfPreview from "./pdf-preview";

type Props = {
  dialogRef: RefObject<HTMLDialogElement | null>;
  document: JobDocument | undefined;
  action: DocumentAction;
  name: string;
  onNameChange: (name: string) => void;
  onClose: () => void;
  onRename: (event: FormEvent<HTMLFormElement>) => void;
  onDelete: () => void;
};

export default function DocumentDialog({
  dialogRef, document, action, name, onNameChange, onClose, onRename, onDelete,
}: Props) {
  const isDarkMode = useDashboardTheme();
  const border = isDarkMode ? "border-zinc-700" : "border-zinc-200";
  const muted = isDarkMode ? "text-zinc-400" : "text-zinc-500";
  const buttonClass = `rounded-xl border px-4 py-2 text-sm focus-visible:outline-2 focus-visible:outline-blue-600 ${border}`;

  return (
    <dialog ref={dialogRef} onClose={onClose} aria-labelledby="document-dialog-heading"
      className={`m-auto max-h-[90dvh] w-[calc(100%-2rem)] overflow-y-auto rounded-2xl border p-5 backdrop:bg-black/50 ${action === "view" ? "max-w-4xl" : "max-w-md"} ${border} ${isDarkMode ? "bg-zinc-900 text-white" : "bg-white text-black"}`}>
      {document && (
        <>
          <div className="flex items-start justify-between gap-4">
            <h2 id="document-dialog-heading" className="min-w-0 break-words text-lg font-medium">
              {action === "view" ? document.name : action === "rename" ? "Rename document" : "Delete document?"}
            </h2>
            <button type="button" onClick={() => dialogRef.current?.close()} aria-label="Close document dialog"
              className="flex size-8 shrink-0 items-center justify-center rounded-full focus-visible:outline-2 focus-visible:outline-blue-600">
              <X size={18} aria-hidden="true" />
            </button>
          </div>
          {action === "view" && (
            <div className="mt-4">
              {document.extension === "pdf" ? (
                <PdfPreview key={document.id} url={document.url} name={document.name} />
              ) : (
                <p className={`py-8 text-sm ${muted}`}>
                  Browser preview is available for PDF files. Download this {document.extension.toUpperCase()} file to open it.
                </p>
              )}
              <a href={document.url} download={downloadName(document)}
                className={`mt-4 inline-flex items-center gap-2 ${buttonClass}`}>
                <Download size={16} aria-hidden="true" /> Download
              </a>
            </div>
          )}
          {action === "rename" && (
            <form onSubmit={onRename} className="mt-4">
              <label htmlFor="document-name" className="text-sm font-medium">Document name</label>
              <input id="document-name" value={name} onChange={(event) => onNameChange(event.target.value)}
                required pattern={".*\\S.*"} maxLength={120} autoFocus
                className={`mt-2 w-full rounded-xl border px-3 py-2.5 text-sm focus-visible:outline-2 focus-visible:outline-blue-600 ${border} ${isDarkMode ? "bg-zinc-950 text-white" : "bg-white text-black"}`} />
              <p className={`mt-2 text-xs ${muted}`}>The file stays in {document.extension.toUpperCase()} format.</p>
              <div className="mt-6 flex justify-end gap-3">
                <button type="button" onClick={() => dialogRef.current?.close()} className={buttonClass}>Cancel</button>
                <button type="submit" className={`${buttonClass} border-zinc-500 bg-black text-white`}>Save name</button>
              </div>
            </form>
          )}
          {action === "delete" && (
            <div className="mt-4">
              <p className={`break-words text-sm leading-6 ${muted}`}>
                Remove “{document.name}” from this page? You can add the file again.
                Sample documents return after refresh.
              </p>
              <div className="mt-6 flex justify-end gap-3">
                <button type="button" autoFocus onClick={() => dialogRef.current?.close()} className={buttonClass}>Cancel</button>
                <button type="button" onClick={onDelete}
                  className={`rounded-xl px-4 py-2 text-sm focus-visible:outline-2 focus-visible:outline-red-600 ${isDarkMode ? "bg-red-950 text-red-300" : "bg-red-50 text-red-600"}`}>Delete</button>
              </div>
            </div>
          )}
        </>
      )}
    </dialog>
  );
}
