// Shimmering placeholder blocks for loading skeletons (the light sweep effect).

const shimmerCss = `
.preferences-shimmer {
  background-color: #f1f3f6;
  background-image: linear-gradient(90deg, #f1f3f6 0%, #f8f9fb 50%, #f1f3f6 100%);
  background-size: 200% 100%;
  animation: preferences-shimmer 1.6s ease-in-out infinite;
}
.preferences-shimmer-dark {
  background-color: #27272a;
  background-image: linear-gradient(90deg, #27272a 0%, #323236 50%, #27272a 100%);
}
@keyframes preferences-shimmer {
  0% { background-position: 200% 0; }
  100% { background-position: -200% 0; }
}
@media (prefers-reduced-motion: reduce) {
  .preferences-shimmer { animation: none; }
}`;

/** Render once inside a skeleton so its blocks animate. */
export function ShimmerStyles() {
  return <style>{shimmerCss}</style>;
}

/** Class names for one placeholder block; add size classes such as "h-4 w-28". */
export function shimmerBlock(isDarkMode: boolean): string {
  return `preferences-shimmer rounded-xl ${isDarkMode ? "preferences-shimmer-dark" : ""}`;
}
