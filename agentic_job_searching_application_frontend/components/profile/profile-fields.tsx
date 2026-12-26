"use client";

import { Pencil, Plus, Trash2 } from "lucide-react";
import type { ReactNode } from "react";
import { useDashboardTheme } from "@/components/dashboard/dashboard-theme";

export const profilePrimaryButton = "inline-flex items-center justify-center gap-2 rounded-xl border border-zinc-500 bg-black px-4 py-2 text-sm font-medium text-white focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-blue-600 disabled:cursor-not-allowed disabled:opacity-40";
export const profileSecondaryButton = "inline-flex items-center justify-center gap-2 rounded-xl border border-zinc-400 px-4 py-2 text-sm font-medium focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-blue-600";

export function ProfileCard({ title, editing, onEdit, onSave, onCancel, children, saving = false }: {
  title: string; editing: boolean; onEdit: () => void; onSave: () => void; onCancel: () => void; children: ReactNode; saving?: boolean;
}) {
  const dark = useDashboardTheme();
  return (
    <section className={`rounded-2xl border p-5 sm:p-6 ${dark ? "border-zinc-800 bg-zinc-900" : "border-zinc-200 bg-white"}`}>
      <div className="mb-5 flex items-center justify-between gap-3">
        <h2 className="text-lg font-semibold">{title}</h2>
        {!editing && <button type="button" aria-label={`Edit ${title}`} onClick={onEdit}
          className={`flex size-8 items-center justify-center rounded-lg border focus-visible:outline-2 focus-visible:outline-blue-600 ${dark ? "border-zinc-600" : "border-zinc-200"}`}>
          <Pencil size={15} aria-hidden="true" />
        </button>}
      </div>
      {editing ? (
        <form onSubmit={(event) => { event.preventDefault(); onSave(); }}>
          <div className="space-y-4">{children}</div>
          <div className="mt-5 flex justify-end gap-2">
            <button type="button" onClick={onCancel} className={profileSecondaryButton}>Cancel</button>
            <button type="submit" disabled={saving} className={profilePrimaryButton}>{saving ? "Saving…" : "Save changes"}</button>
          </div>
        </form>
      ) : children}
    </section>
  );
}

export function ProfileField({ label, value, onChange, multiline = false, type = "text", required = false, placeholder }: {
  label: string; value: string; onChange: (value: string) => void; multiline?: boolean; type?: string; required?: boolean; placeholder?: string;
}) {
  const dark = useDashboardTheme();
  const style = `mt-2 w-full rounded-xl border px-3 py-2.5 text-sm outline-none focus:ring-2 focus:ring-zinc-400 ${dark ? "border-zinc-600 bg-zinc-950 text-white placeholder:text-zinc-400" : "border-zinc-300 bg-white text-zinc-900 placeholder:text-zinc-500"}`;
  return <label className="block text-sm font-medium">{label}{required && <span aria-hidden="true" className={dark ? "text-red-400" : "text-red-600"}> *</span>}
    {multiline ? <textarea rows={4} maxLength={5000} value={value} required={required} placeholder={placeholder}
      onChange={(event) => onChange(event.target.value)} className={`${style} min-h-28 resize-y`} />
      : <input type={type} maxLength={type === "url" ? 2048 : 300} value={value} required={required} placeholder={placeholder}
        onChange={(event) => onChange(event.target.value)} className={style} />}
  </label>;
}

export function ProfileEntries<T extends { id: string }>({ title, entries, onAdd, onRemove, children }: {
  title: string; entries: T[]; onAdd: () => void; onRemove: (id: string) => void; children: (entry: T) => ReactNode;
}) {
  const dark = useDashboardTheme();
  return <div className="space-y-4">
    {entries.map((entry, index) => <fieldset key={entry.id} className={`rounded-xl border p-4 ${dark ? "border-zinc-700" : "border-zinc-200"}`}>
      <legend className="px-1 text-sm font-medium">{title} {index + 1}</legend>
      <div className="space-y-4">{children(entry)}</div>
      <button type="button" onClick={() => onRemove(entry.id)} aria-label={`Remove ${title.toLowerCase()} ${index + 1}`}
        className="mt-3 inline-flex items-center gap-2 rounded-lg px-2 py-2 text-sm text-red-600 focus-visible:outline-2 focus-visible:outline-blue-600">
        <Trash2 size={15} aria-hidden="true" /> Remove
      </button>
    </fieldset>)}
    <button type="button" onClick={onAdd} className={profileSecondaryButton}><Plus size={15} aria-hidden="true" /> Add {title.toLowerCase()}</button>
  </div>;
}
