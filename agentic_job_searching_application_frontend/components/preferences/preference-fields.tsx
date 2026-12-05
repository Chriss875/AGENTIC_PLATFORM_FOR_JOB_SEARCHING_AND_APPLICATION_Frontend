"use client";

import { useEffect, useId, useRef, useState } from "react";
import { ChevronDown, X } from "lucide-react";
import { Combobox } from "@base-ui/react/combobox";
import { useDashboardTheme } from "@/components/dashboard/dashboard-theme";

export function usePreferenceInputClass() {
  const isDarkMode = useDashboardTheme();
  return `w-full rounded-xl border px-3 py-2.5 text-sm focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-blue-600 ${
    isDarkMode
      ? "border-zinc-700 bg-zinc-900 text-white placeholder:text-zinc-400"
      : "border-zinc-300 bg-white text-black placeholder:text-zinc-500"
  }`;
}

type ChoicesProps = {
  label: string;
  options: string[];
  values: string[];
  onChange: (values: string[]) => void;
};

export function TagField({ label, options, values, onChange }: ChoicesProps) {
  const id = useId();
  const [draft, setDraft] = useState("");
  const [open, setOpen] = useState(false);
  const fieldRef = useRef<HTMLDivElement>(null);
  const [boundary, setBoundary] = useState<Element | null>(null);
  const isDarkMode = useDashboardTheme();
  const query = draft.trim();
  const allOptions = Array.from(new Set([...options, ...values]));
  const isNewValue = query !== "" && !allOptions.some(
    (option) => option.toLowerCase() === query.toLowerCase(),
  );
  const items = isNewValue ? [...allOptions, query] : allOptions;
  const filteredItems = items.filter((item) =>
    !values.some((value) => value.toLowerCase() === item.toLowerCase())
    && item.toLowerCase().includes(query.toLowerCase()),
  );
  const placeholder = label === "Areas" ? "Enter a function..."
    : label === "Role titles" ? "Enter a job title..."
    : `Enter ${label.toLowerCase()}...`;

  useEffect(() => {
    if (!open || !boundary) return;
    const closeOnPageScroll = () => setOpen(false);
    // Listen only to the page itself; scrolling suggestions must stay possible.
    boundary.addEventListener("scroll", closeOnPageScroll, { passive: true });
    return () => boundary.removeEventListener("scroll", closeOnPageScroll);
  }, [open, boundary]);

  return (
    <div ref={fieldRef}>
      <label htmlFor={id} className="text-sm font-medium">{label}</label>
      <Combobox.Root
        multiple
        modal={false}
        items={items}
        filteredItems={filteredItems}
        value={values}
        inputValue={draft}
        onInputValueChange={setDraft}
        open={open}
        onOpenChange={(nextOpen) => {
          if (nextOpen) setBoundary(fieldRef.current?.closest("[data-dashboard-scroll]") ?? null);
          setOpen(nextOpen);
        }}
        openOnInputClick
        autoHighlight
        onValueChange={(nextValues) => {
          onChange(nextValues);
          setDraft("");
          setOpen(false);
        }}
      >
        <Combobox.InputGroup
          className={`mt-2 flex min-h-12 items-center rounded-xl border px-3 focus-within:ring-1 ${isDarkMode
            ? "border-zinc-700 bg-zinc-900 focus-within:border-zinc-400 focus-within:ring-zinc-400"
            : "border-zinc-300 bg-white focus-within:border-stone-400 focus-within:ring-stone-400"}`}
        >
          <Combobox.Input
            id={id}
            placeholder={placeholder}
            className={`min-w-0 flex-1 bg-transparent py-3 text-sm outline-none ${isDarkMode
              ? "text-white caret-white placeholder:text-zinc-400"
              : "text-black caret-black placeholder:text-zinc-500"}`}
          />
          <Combobox.Trigger
            aria-label={`Show ${label.toLowerCase()}`}
            className="ml-2 flex size-8 shrink-0 items-center justify-center rounded-md focus-visible:outline-2 focus-visible:outline-blue-600"
          >
            <ChevronDown size={16} aria-hidden="true" className={`transition-transform ${open ? "rotate-180" : ""}`} />
          </Combobox.Trigger>
        </Combobox.InputGroup>

        <Combobox.Portal>
          <Combobox.Positioner sideOffset={6} align="start" collisionBoundary={boundary ?? undefined}
            collisionPadding={8} sticky={false} className="z-40 data-[anchor-hidden]:hidden">
            <Combobox.Popup
              className={`max-h-[var(--available-height)] w-[var(--anchor-width)] max-w-[calc(100vw-2rem)] overflow-hidden rounded-xl border p-1 shadow-lg ${isDarkMode
                ? "border-zinc-700 bg-zinc-900 text-white"
                : "border-zinc-200 bg-white text-black"}`}
            >
              <Combobox.Empty className={`px-3 py-3 text-sm ${isDarkMode ? "text-zinc-400" : "text-zinc-500"}`}>
                No more suggestions. Type to add your own.
              </Combobox.Empty>
              <Combobox.List className="max-h-[min(18rem,calc(var(--available-height)_-_10px))] overflow-y-auto overscroll-contain">
                {(item: string) => (
                  <Combobox.Item key={item} value={item}
                    className={`cursor-pointer rounded-lg px-3 py-3 text-sm outline-none ${isDarkMode
                      ? "data-[highlighted]:bg-zinc-800"
                      : "data-[highlighted]:bg-zinc-100"}`}
                  >
                    {isNewValue && item === query ? `Add “${item}”` : item}
                  </Combobox.Item>
                )}
              </Combobox.List>
            </Combobox.Popup>
          </Combobox.Positioner>
        </Combobox.Portal>
      </Combobox.Root>

      {values.length > 0 && (
        <ul aria-label={`Selected ${label.toLowerCase()}`} className="mt-3 flex flex-wrap gap-2">
          {values.map((value) => (
            <li key={value} className={`flex max-w-full items-center gap-2 rounded-full px-3 py-1 text-sm ${isDarkMode ? "bg-zinc-800" : "bg-zinc-100"}`}>
              <span className="min-w-0 break-words">{value}</span>
              <button type="button" onClick={() => onChange(values.filter((item) => item !== value))}
                aria-label={`Remove ${value} from ${label}`}
                className="flex size-6 shrink-0 items-center justify-center rounded-full focus-visible:outline-2 focus-visible:outline-blue-600">
                <X size={14} aria-hidden="true" />
              </button>
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}

export function CheckboxGroup({ label, options, values, onChange }: ChoicesProps) {
  return (
    <fieldset>
      <legend className="text-sm font-medium">{label}</legend>
      <div className="mt-3 space-y-3">
        {options.map((option) => (
          <label key={option} className="flex cursor-pointer items-center gap-3 text-sm">
            <input type="checkbox" value={option} checked={values.includes(option)}
              onChange={() => onChange(values.includes(option)
                ? values.filter((value) => value !== option) : [...values, option])}
              className="size-4 accent-[#28EC5C]" />
            <span>{option}</span>
          </label>
        ))}
      </div>
    </fieldset>
  );
}
