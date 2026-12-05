"use client";

import { useSyncExternalStore } from "react";
import { usePathname } from "next/navigation";

const subscribe = () => () => {};
const clientSnapshot = () => true;
const serverSnapshot = () => false;

// Keep the shared shell consistent during hydration, then read the browser route.
export function useDashboardPathname() {
  const pathname = usePathname();
  const isHydrated = useSyncExternalStore(subscribe, clientSnapshot, serverSnapshot);
  return isHydrated ? pathname : "";
}
