"use client";
import { createContext, useContext } from "react";


export const DashboardThemeContext = createContext(false);

export function useDashboardTheme() {
  return useContext(DashboardThemeContext);
}
