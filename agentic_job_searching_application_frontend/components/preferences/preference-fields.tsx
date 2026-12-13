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

// Space (px) kept free below a field so its suggestion list can open downward.
const LIST_SPACE = 340;

type TagFieldProps = ChoicesProps & {
  /** Extra search words per option, such as Swahili names. */
  aliases?: Record<string, string[]>;
  /** Keep at most one value: choosing another replaces it. */
  single?: boolean;
  /** Placeholder shown while nothing is selected. */
  placeholder?: string;
};

export function TagField({ label, options, values, onChange, aliases, single = false, placeholder: emptyPlaceholder }: TagFieldProps) {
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
    && (item.toLowerCase().includes(query.toLowerCase())
      || (aliases?.[item] ?? []).some((alias) => alias.toLowerCase().includes(query.toLowerCase()))),
  );
  const placeholder = values.length > 0 ? (single ? "Type to change…" : "Add more…")
    : emptyPlaceholder ? emptyPlaceholder
    : label === "Role titles" ? "Select or type a job title..."
    : label === "Areas" ? "Select or type your own function..."
    : `Select or type ${label.toLowerCase()}...`;

  const openedAt = useRef(0);

  useEffect(() => {
    if (!open || !boundary) return;
    const closeOnPageScroll = () => {
      // Ignore the scroll we trigger ourselves to make room below the field.
      if (Date.now() - openedAt.current > 400) setOpen(false);
    };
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
          if (nextOpen) {
            const scroller = fieldRef.current?.closest("[data-dashboard-scroll]") ?? null;
            setBoundary(scroller);
            // The list always opens downward, so make sure there is room for it.
            if (scroller && fieldRef.current) {
              const room = scroller.getBoundingClientRect().bottom - fieldRef.current.getBoundingClientRect().bottom;
              if (room < LIST_SPACE) scroller.scrollBy({ top: LIST_SPACE - room });
            }
            openedAt.current = Date.now();
          }
          setOpen(nextOpen);
        }}
        openOnInputClick
        autoHighlight
        onValueChange={(nextValues) => {
          onChange(single ? nextValues.slice(-1) : nextValues);
          setDraft("");
          setOpen(false);
        }}
      >
        <Combobox.InputGroup
          className={`mt-2 flex min-h-12 flex-wrap items-center gap-2 rounded-xl border px-3 py-2 focus-within:ring-1 ${isDarkMode
            ? "border-zinc-700 bg-zinc-900 focus-within:border-zinc-400 focus-within:ring-zinc-400"
            : "border-zinc-300 bg-white focus-within:border-stone-400 focus-within:ring-stone-400"}`}
        >
          {values.map((value) => (
            <span key={value} className={`flex max-w-full items-center gap-1 rounded-full py-1 pr-1 pl-3 text-sm ${isDarkMode ? "bg-zinc-800" : "bg-zinc-100"}`}>
              <span className="min-w-0 break-words">{value}</span>
              <button type="button" onClick={() => onChange(values.filter((item) => item !== value))}
                aria-label={`Remove ${value} from ${label}`}
                className="flex size-6 shrink-0 items-center justify-center rounded-full focus-visible:outline-2 focus-visible:outline-blue-600">
                <X size={14} aria-hidden="true" />
              </button>
            </span>
          ))}
          <Combobox.Input
            id={id}
            onKeyDown={(event) => {
              // With the list closed, Escape would clear every selected tag; keep them.
              if (event.key === "Escape" && !open) event.preventBaseUIHandler();
              if (event.key === "Backspace" && draft === "" && values.length > 0) {
                onChange(values.slice(0, -1));
              }
            }}
            placeholder={placeholder}
            className={`min-w-[7rem] flex-1 bg-transparent py-1.5 text-sm outline-none ${isDarkMode
              ? "text-white caret-white placeholder:text-zinc-400"
              : "text-black caret-black placeholder:text-zinc-500"}`}
          />
          <Combobox.Trigger
            aria-label={`Show ${label.toLowerCase()}`}
            className="ml-auto flex size-8 shrink-0 items-center justify-center rounded-md focus-visible:outline-2 focus-visible:outline-blue-600"
          >
            <ChevronDown size={16} aria-hidden="true" className={`transition-transform ${open ? "rotate-180" : ""}`} />
          </Combobox.Trigger>
        </Combobox.InputGroup>

        <Combobox.Portal>
          <Combobox.Positioner side="bottom" collisionAvoidance={{ side: "none", align: "shift" }} sideOffset={6} align="start" collisionBoundary={boundary ?? undefined}
            collisionPadding={8} sticky={false} className="z-40 data-[anchor-hidden]:hidden">
            <Combobox.Popup
              className={`w-[var(--anchor-width)] max-w-[calc(100vw-2rem)] overflow-hidden rounded-xl border p-1 shadow-lg ${isDarkMode
                ? "border-zinc-700 bg-zinc-900 text-white"
                : "border-zinc-200 bg-white text-black"}`}
            >
              <Combobox.Empty className={`px-3 py-3 text-sm empty:hidden ${isDarkMode ? "text-zinc-400" : "text-zinc-500"}`}>
                Can’t find yours? Type it and press Enter to add it.
              </Combobox.Empty>
              <Combobox.List className="max-h-72 overflow-y-auto overscroll-contain">
                {(item: string) => (
                  <Combobox.Item key={item} value={item}
                    className={`cursor-pointer rounded-lg px-3 py-3 text-sm outline-none ${isDarkMode
                      ? "data-[highlighted]:bg-zinc-800"
                      : "data-[highlighted]:bg-zinc-100"}`}
                  >
                    {isNewValue && item === query
                      ? <span className="font-medium">+ Add “{item}”</span> : item}
                  </Combobox.Item>
                )}
              </Combobox.List>
              {isNewValue && (
                <p className={`mt-1 border-t px-3 py-2 text-xs ${isDarkMode
                  ? "border-zinc-800 text-zinc-400" : "border-zinc-200 text-zinc-500"}`}>
                  Not listed? Press Enter to add it.
                </p>
              )}
            </Combobox.Popup>
          </Combobox.Positioner>
        </Combobox.Portal>
      </Combobox.Root>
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

export function RadioGroup({ label, options, value, onChange }: {
  label: string;
  options: { value: string; label: string }[];
  value: string;
  onChange: (value: string) => void;
}) {
  const name = useId();
  return (
    <fieldset>
      <legend className="text-sm font-medium">{label}</legend>
      <div className="mt-3 space-y-3">
        {options.map((option) => (
          <label key={option.value} className="flex cursor-pointer items-center gap-3 text-sm">
            <input type="radio" name={name} value={option.value} checked={value === option.value}
              onChange={() => onChange(option.value)} className="size-4 accent-[#28EC5C]" />
            <span>{option.label}</span>
          </label>
        ))}
      </div>
    </fieldset>
  );
}

export function SelectField({ label, options, value, onChange, hint }: {
  label: string;
  options: { value: string; label: string }[];
  value: string;
  onChange: (value: string) => void;
  hint?: string;
}) {
  const id = useId();
  const inputClass = usePreferenceInputClass();
  return (
    <div>
      <label htmlFor={id} className="text-sm font-medium">{label}</label>
      <div className="relative mt-2">
        <select id={id} value={value} onChange={(event) => onChange(event.target.value)}
          className={`appearance-none pr-11 ${inputClass}`}>
          {options.map((option) => (
            <option key={option.value} value={option.value}>{option.label}</option>
          ))}
        </select>
        <ChevronDown size={16} aria-hidden="true"
          className="pointer-events-none absolute top-1/2 right-4 -translate-y-1/2" />
      </div>
      {hint && <p className="mt-2 text-sm text-zinc-500">{hint}</p>}
    </div>
  );
}

export function ToggleField({ label, hint, checked, onChange }: {
  label: string;
  hint?: string;
  checked: boolean;
  onChange: (checked: boolean) => void;
}) {
  return (
    <label className="flex cursor-pointer items-start gap-3 text-sm">
      <input type="checkbox" checked={checked} onChange={(event) => onChange(event.target.checked)}
        className="mt-0.5 size-4 shrink-0 accent-[#28EC5C]" />
      <span>
        <span className="font-medium">{label}</span>
        {hint && <span className="mt-1 block text-zinc-500">{hint}</span>}
      </span>
    </label>
  );
}

/** A dropdown with suggestions where the person may also type their own single value. */
export function ComboField({ label, options, value, onChange, placeholder }: {
  label: string;
  options: string[];
  value: string;
  onChange: (value: string) => void;
  placeholder?: string;
}) {
  return <TagField single label={label} options={options} values={value ? [value] : []}
    onChange={(values) => onChange(values[0] ?? "")} placeholder={placeholder} />;
}
