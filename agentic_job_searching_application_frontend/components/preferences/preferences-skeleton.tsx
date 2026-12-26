"use client";

import { useDashboardTheme } from "@/components/dashboard/dashboard-theme";
import { ShimmerStyles, shimmerBlock } from "@/components/ui/shimmer";


// Placeholder shown while preferences load: the same cards and fields as the
// real form, drawn as shimmering blocks.
export default function PreferencesSkeleton() {
  const isDarkMode = useDashboardTheme();
  const block = shimmerBlock(isDarkMode);
  const card = `rounded-2xl border p-5 sm:p-6 ${isDarkMode ? "border-zinc-800 bg-zinc-900" : "border-zinc-200 bg-white"}`;

  // [title width, then one entry per field: "input" or a number of checkbox rows]
  const cards: Array<{ title: string; fields: Array<"input" | number> }> = [
    { title: "w-24", fields: ["input", "input", 5, 3] },
    { title: "w-32", fields: [4, "input", "input", "input", "input"] },
    { title: "w-28", fields: ["input", "input", 3] },
    { title: "w-40", fields: [3, "input", "input", "input"] },
  ];

  return (
    <div role="status" aria-busy="true" aria-label="Loading preferences"
      className="w-full max-w-3xl space-y-6 pb-8">
      <ShimmerStyles />
      <span className="sr-only">Loading preferences…</span>
      {cards.map((c, index) => (
        <div key={index} className={card}>
          <div className={`h-6 ${c.title} ${block}`} />
          <div className="mt-6 space-y-6">
            {c.fields.map((field, i) => (
              <div key={i} className="space-y-3">
                <div className={`h-4 w-28 ${block}`} />
                {field === "input" ? (
                  <div className={`h-11 w-full ${block}`} />
                ) : (
                  Array.from({ length: field }, (_, row) => (
                    <div key={row} className="flex items-center gap-3">
                      <div className={`size-4 ${block}`} />
                      <div className={`h-4 ${row % 2 ? "w-40" : "w-56"} ${block}`} />
                    </div>
                  ))
                )}
              </div>
            ))}
          </div>
        </div>
      ))}
      <div className="flex gap-3">
        <div className={`h-11 w-40 ${block}`} />
        <div className={`h-11 w-32 ${block}`} />
      </div>
    </div>
  );
}
