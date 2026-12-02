import {Suspense, type ReactNode} from "react";
import {cookies} from "next/headers";
import DashboardShell from "@/components/dashboard/dashboard-shell";

type Props = {
    children: ReactNode;
};

async function DashboardWithPreferences({children}: Props){
    const cookieStore = await cookies();

    const initialCollapsed = 
    cookieStore.get("sidebar-collapsed")?.value == "true";

    return(
        <DashboardShell initialCollapsed={initialCollapsed}>
            {children}
        </DashboardShell>
    );
}

 export default function DashboardLayout({ children }: Props) {
  return (
    <Suspense
      fallback={
        <div
          role="status"
          className="flex min-h-screen items-center justify-center"
        >
          Loading dashboard…
        </div>
      }
    >
      <DashboardWithPreferences>
        {children}
      </DashboardWithPreferences>
    </Suspense>
  );
}
