"use client";

import {useDashboardTheme} from "@/components/dashboard/dashboard-theme";
import { useState } from "react";
import type { ActionCategory, ApplicationAction } from "@/types/application-action";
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

    const [answers, setAnswers] = useState<Record<string, string>>({});

    const [submittedIds, setSubmittedIds] = useState<string[]>([]);

    const [withdrawnApplicationIds, setWithdrawnApplicationIds] =
     useState<string[]>([]);

    const [feedback, setFeedback] = useState("");
    const [activeFilter, setActiveFilter] = useState<ActionCategory>("needs-input");

    const activeActions = actions.filter(
    (action) =>
    !withdrawnApplicationIds.includes(action.applicationId)
  );

    const orderedActions = [...activeActions].sort((first, second) => {
      return (
      first.companyId.localeCompare(second.companyId) ||
      first.applicationId.localeCompare(second.applicationId) ||
      first.order - second.order
   );
   });

   const visibleActions = orderedActions.filter(
     (action) => action.category === activeFilter
   );

   const selectedAction = visibleActions.find(
  (action) => action.id === selectedActionId
   );
  
   const applicationActions = selectedAction
     ? orderedActions.filter(
        (action) =>
            action.applicationId === selectedAction.applicationId &&
            action.category === "needs-input"
     )
     : [];
  
const actionGroups = new Map<string, ApplicationAction[]>();

for (const action of visibleActions) {
  const group = actionGroups.get(action.applicationId);

  if (group) {
    group.push(action);
  } else {
    actionGroups.set(action.applicationId, [action]);
  }
}

function updateAnswer(actionId: string, value: string) {
  if (submittedIds.includes(actionId)) return;
  setAnswers((previous) => ({
    ...previous,
    [actionId]: value,
  }));

  setFeedback("");
}

function submitAnswer() {
  if (!selectedAction || selectedAction.category !== "needs-input") return;

  const answer = answers[selectedAction.id] ?? "";

  if (!answer.trim()) return;
  if (
    selectedAction.questionType === "single-choice" &&
    !selectedAction.options.includes(answer)
  ) return;
  if (submittedIds.includes(selectedAction.id)) return;

  setSubmittedIds((previous) =>
    previous.includes(selectedAction.id)
      ? previous
      : [...previous, selectedAction.id]
  );

  const nextQuestion = applicationActions.find(
    (action) =>
      action.id !== selectedAction.id &&
      !submittedIds.includes(action.id)
  );

  if (nextQuestion) {
    setSelectedActionId(nextQuestion.id);
  }

  setFeedback(
    nextQuestion
      ? "Demo: answer submitted locally. The next question is open."
      : "Demo: all questions for this application are complete. Nothing was sent to an employer."
  );
}

function withdrawApplication() {
  if (!selectedAction) return;

  const applicationId = selectedAction.applicationId;

  setWithdrawnApplicationIds((previous) =>
    previous.includes(applicationId)
      ? previous
      : [...previous, applicationId]
  );

  setSelectedActionId(null);

  setFeedback(
    "Demo: application withdrawn locally. Nothing was changed on an employer's website."
  );
}

function changeFilter(filter: ActionCategory) {
  setActiveFilter(filter);
  setSelectedActionId(null);
  setFeedback("");
}

function filterButtonClass() {
  return `cursor-pointer rounded-full border bg-black px-4 py-2 text-xs font-medium text-white focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-blue-600 ${
    isDarkMode ? "border-zinc-500" : "border-transparent"
  }`;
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
          <button type="button" aria-pressed={activeFilter === "needs-input"} onClick={() => changeFilter("needs-input")} className={filterButtonClass()}>
            Needs your input
          </button>

          <button type="button" aria-pressed={activeFilter === "manual"} onClick={() => changeFilter("manual")} className={filterButtonClass()}>
            Apply manually
          </button>
        </div>
         <div className="mt-6 space-y-4">
  {visibleActions.length === 0 && (
    <p className="text-sm text-zinc-500">No actions in this category.</p>
  )}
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
                {submittedIds.includes(action.id) && (
                  <span className="mt-1 block text-xs text-zinc-500">
                    Submitted in demo
                  </span>
                )}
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
        <p role="status" className="mb-3 text-xs text-zinc-500">
           {feedback}
       </p>
        {selectedAction ? (
          selectedAction.category === "manual" ? (
            <div className="space-y-4">
              <h2 id="action-question-heading" className="text-base font-medium">Apply manually</h2>
              <p className="text-sm">{selectedAction.position} at {selectedAction.companyName}</p>
              <p className="text-sm text-zinc-500">{selectedAction.question}</p>
              {selectedAction.applicationUrl ? (
                <a href={selectedAction.applicationUrl} target="_blank" rel="noopener noreferrer" className={`inline-flex rounded-full border bg-black px-4 py-2 text-xs font-medium text-white transition-colors hover:bg-zinc-800 focus-visible:outline-2 focus-visible:outline-blue-600 ${isDarkMode ? "border-zinc-500" : "border-transparent"}`}>
                  Open application
                </a>
              ) : (
                <p className="text-xs text-zinc-500">No application link is available in this dummy record.</p>
              )}
            </div>
          ) : (
            <ActionDetails 
               key={selectedAction.id}
               actions={selectedAction}
               applicationActions={applicationActions}
               answer={answers[selectedAction.id] ?? ""}
               isSubmitted={submittedIds.includes(selectedAction.id)}
               submittedIds={submittedIds}
               onAnswerChange={(value) =>
               updateAnswer(selectedAction.id, value)
  }
              onSubmit={submitAnswer}
              onWithdraw={withdrawApplication}
               />
          )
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
