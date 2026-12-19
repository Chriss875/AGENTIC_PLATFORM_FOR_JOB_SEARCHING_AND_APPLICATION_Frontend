import {Suspense, type ReactNode} from "react";
import {cookies} from "next/headers";
import {redirect} from "next/navigation";
import {auth} from "@/auth";
import DashboardShell from "@/components/dashboard/dashboard-shell";

type Props = {
    children: ReactNode;
};

async function DashboardWithPreferences({children}: Props){
    // proxy.ts already redirects signed-out visitors; this double-checks on the server.
    const session = await auth();
    if (!session?.user) redirect("/sign-in");
    const account = {
        name: session.user.name ?? "",
        email: session.user.email ?? "",
        image: session.user.image ?? "",
    };

    const cookieStore = await cookies();

    const initialCollapsed = 
    cookieStore.get("sidebar-collapsed")?.value == "true";

    return(
        <DashboardShell initialCollapsed={initialCollapsed} account={account}>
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
