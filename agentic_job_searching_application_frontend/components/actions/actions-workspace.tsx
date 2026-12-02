"use client";
import {useDashboardTheme} from "@/components/dashboard/dashboard-theme";
import { useState } from "react";
import type { ApplicationAction } from "@/types/application-action";
import {BriefcaseBusiness} from "lucide-react";
import ActionDetails from "./action-details";

type Props = {
  actions: ApplicationAction[];
};

export default function ActionsWorkspace({actions}: Props){
    const isDarkMode = useDashboardTheme();
    
    const borderColor= isDarkMode
          ? "border-zinc-800"
          : "border-zinc-200";

    const [selectedActionId, setSelectedActionId] =
    useState<string | null>(null);

    const orderedActions = [...actions].sort((first, second) => {
     return (
     first.companyId.localeCompare(second.companyId) ||
     first.applicationId.localeCompare(second.applicationId) ||
     first.order - second.order
  );
  });

   const selectedAction = actions.find(
  (action) => action.id === selectedActionId
);
  
  const applicationActions = selectedAction
     ? orderedActions.filter(
        (action) =>
            action.applicationId === selectedAction.applicationId
     )
     : [];
  
const actionGroups = new Map<string, ApplicationAction[]>();

for (const action of orderedActions) {
  const group = actionGroups.get(action.applicationId);

  if (group) {
    group.push(action);
  } else {
    actionGroups.set(action.applicationId, [action]);
  }
}

    return (
        <div className="grid min-h-full xl:grid-cols-[minmax(0,1fr)_minmax(0,1fr)]">
           <section
        aria-labelledby="action-list-heading"
        className={`min-w-0 border-b p-5 xl:border-r xl:border-b-0 ${borderColor}`}
      >
        <h2
          id="action-list-heading"
          className="text-sm font-medium"
        >
          Manage applications that need your attention to move forward.
        </h2>
        <div className="mt-5 flex flex-wrap gap-3">
          <span className="rounded-full bg-black px-4 py-2 text-xs font-medium text-white">
            Needs your Input
          </span>

          <span className="rounded-full bg-black px-4 py-2 text-xs font-medium text-white">
            Apply Manually
          </span>
        </div>
         <div className="mt-6 space-y-4">
  {Array.from(actionGroups.entries()).map(
    ([applicationId, applicationActions]) => (
      <ul
        key={applicationId}
        className={`overflow-hidden rounded-xl border ${borderColor}`}
      >
        {applicationActions.map((action) => (
          <li
            key={action.id}
            className={`border-b last:border-b-0 ${borderColor}`}
          >
            <button
              type="button"
              onClick={() => setSelectedActionId(action.id)}
              aria-pressed={selectedActionId === action.id}
              className={`flex w-full items-center gap-3 p-4 text-left focus-visible:outline-2 focus-visible:outline-offset-[-2px] focus-visible:outline-blue-600 ${
                selectedActionId === action.id
                  ? isDarkMode
                    ? "bg-zinc-800"
                    : "bg-zinc-100"
                  : isDarkMode
                    ? "hover:bg-zinc-900"
                    : "hover:bg-zinc-50"
              }`}
            >
              {action.companyLogo ? (
                <img
                  src={action.companyLogo}
                  alt=""
                  width={36}
                  height={36}
                  className="size-9 shrink-0 rounded-lg bg-white object-contain p-1"
                />
              ) : (
                <BriefcaseBusiness
                  size={28}
                  className="shrink-0"
                  aria-hidden="true"
                />
              )}

              <span className="min-w-0">
                <span className="line-clamp-2 block text-sm font-medium">
                  {action.question}
                </span>

                <span className="mt-1 block text-xs text-zinc-500">
                  {action.position} · {action.companyName}
                </span>
              </span>
            </button>
          </li>
        ))}
      </ul>
    )
  )}
</div>
      </section>
      <section
        aria-labelledby="action-question-heading"
        className="min-w-0 p-5"
      >
        {selectedAction ? (
            <ActionDetails 
               key={selectedAction.id}
               actions={selectedAction}
               applicationActions={applicationActions}
               />
        ):(
            <div className= "flex min-h-64 items-center justify-center">
                <h2
                  id="action-question-heading"
                  className="text-sm text-zinc-500">
                    Select an action
                  </h2>
            </div>
        )}
      </section>
    </div>
    )
}
