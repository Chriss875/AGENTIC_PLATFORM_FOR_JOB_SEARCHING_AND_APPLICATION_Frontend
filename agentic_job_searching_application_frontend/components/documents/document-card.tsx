"use client";

import { Menu } from "@base-ui/react/menu";
import { Download, EllipsisVertical, Eye, FileText, Pencil, Trash2 } from "lucide-react";
import { useDashboardTheme } from "@/components/dashboard/dashboard-theme";
import type { DocumentAction, JobDocument } from "@/types/document";
import { documentDate, downloadName } from "@/lib/document-utils";

type Props = {
  document: JobDocument;
  view: "grid" | "list";
  onAction: (action: DocumentAction, document: JobDocument) => void;
};

export default function DocumentCard({ document, view, onAction }: Props) {
  const isDarkMode = useDashboardTheme();
  const border = isDarkMode ? "border-zinc-700" : "border-zinc-200";
  const muted = isDarkMode ? "text-zinc-400" : "text-zinc-500";
  const itemClass = `flex cursor-pointer items-center gap-3 rounded-lg px-3 py-2 text-sm outline-none ${isDarkMode ? "data-[highlighted]:bg-zinc-800" : "data-[highlighted]:bg-zinc-100"}`;

  return (
    <article className={view === "list" ? `flex items-center gap-3 rounded-xl border p-3 ${border}` : "min-w-0"}>
      <button type="button" onClick={() => onAction("view", document)}
        aria-label={`View ${document.name}`}
        className={`flex items-center justify-center focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-blue-600 ${view === "grid"
          ? `aspect-[0.77] w-full border ${border} ${isDarkMode ? "bg-zinc-900" : "bg-white"}`
          : "size-10 shrink-0 rounded-lg"}`}>
        <span className={`flex flex-col items-center gap-2 ${muted}`}>
          <FileText size={view === "grid" ? 40 : 24} strokeWidth={1.25} aria-hidden="true" />
          {view === "grid" && <span className="text-xs uppercase">{document.extension}</span>}
        </span>
      </button>
      <div className={view === "list" ? "min-w-0 flex-1" : "mt-2"}>
        <div className="flex items-start justify-between gap-2">
          <h3 className="min-w-0 break-words text-sm font-semibold">{document.name}</h3>
          <Menu.Root modal={false}>
            <Menu.Trigger aria-label={`Actions for ${document.name}`}
              className="flex size-7 shrink-0 items-center justify-center rounded-md focus-visible:outline-2 focus-visible:outline-blue-600">
              <EllipsisVertical size={17} aria-hidden="true" />
            </Menu.Trigger>
            <Menu.Portal>
              <Menu.Positioner align="end" sideOffset={4} className="z-50">
                <Menu.Popup data-dashboard finalFocus={false}
                  className={`min-w-40 rounded-xl border p-1 shadow-lg ${border} ${isDarkMode ? "bg-zinc-900 text-white" : "bg-white text-black"}`}>
                  <Menu.Item onClick={() => onAction("view", document)} className={itemClass}>
                    <Eye size={16} aria-hidden="true" /> View
                  </Menu.Item>
                  <Menu.Item onClick={() => onAction("rename", document)} className={itemClass}>
                    <Pencil size={16} aria-hidden="true" /> Rename
                  </Menu.Item>
                  <Menu.LinkItem href={document.url} download={downloadName(document)} closeOnClick className={itemClass}>
                    <Download size={16} aria-hidden="true" /> Download
                  </Menu.LinkItem>
                  <Menu.Item onClick={() => onAction("delete", document)}
                    className={`${itemClass} ${isDarkMode ? "text-red-400" : "text-red-600"}`}>
                    <Trash2 size={16} aria-hidden="true" /> Delete
                  </Menu.Item>
                </Menu.Popup>
              </Menu.Positioner>
            </Menu.Portal>
          </Menu.Root>
        </div>
        <p className={`mt-1 text-xs ${muted}`}>
          {documentDate(document.createdAt)} · {document.extension.toUpperCase()}
        </p>
      </div>
    </article>
  );
}
