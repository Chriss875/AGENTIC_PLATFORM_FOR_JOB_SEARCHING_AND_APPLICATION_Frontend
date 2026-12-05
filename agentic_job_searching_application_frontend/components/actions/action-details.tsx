"use client";
import {useRef} from "react";
import {BriefcaseBusiness} from "lucide-react";
import {useDashboardTheme} from "@/components/dashboard/dashboard-theme";
import type {ApplicationAction} from "@/types/application-action";
import AnswerEditor from "./answer-editor";

type ActionDetailsProps= {
    actions: ApplicationAction;
    applicationActions: ApplicationAction[];
    answer: string;
    isSubmitted: boolean;
    submittedIds: string[];
    onAnswerChange: (value: string) => void;
    onSubmit: () => void;
    onWithdraw: () => void;
}

export default function ActionDetails({
    actions,
    applicationActions,
    answer,
    isSubmitted,
    submittedIds,
    onAnswerChange,
    onSubmit,
    onWithdraw,
}: ActionDetailsProps){
    const isDarkMode = useDashboardTheme();
    
    const withdrawDialogRef = useRef<HTMLDialogElement>(null);

    const borderColor= isDarkMode
       ? "border-zinc-800"
       : "border-zinc-200";
    
    const questionIndex = applicationActions.findIndex(
        (action) => action.id === actions.id
    );
    
    const questionNumber = questionIndex + 1;
    const totalQuestions = applicationActions.length;

return (
        <div className = "flex min-h-full flex-col gap-4">
            <div>
  <ol
    aria-label="Application questions"
    className="flex gap-2"
  >
    {applicationActions.map((question, index) => {
      const isCurrent = question.id === actions.id;
      const isComplete = submittedIds.includes(question.id);

      return (
        <li
          key={question.id}
          aria-current={isCurrent ? "step" : undefined}
          className={`h-1.5 min-w-0 flex-1 rounded-full ${
            isCurrent || isComplete
              ? "bg-[#28EC5C]"
              : isDarkMode
                ? "bg-zinc-800"
                : "bg-zinc-200"
          }`}
        >
          <span className="sr-only">
            Question {index + 1}{isComplete ? ": completed" : isCurrent ? ": current" : ": unanswered"}
          </span>
        </li>
      );
    })}
  </ol>

  <p className="mt-3 text-xs text-zinc-500">
    Question {questionNumber} of {totalQuestions}
  </p>
  <p className="mt-1 text-xs text-zinc-500">
    {applicationActions.filter((question) => submittedIds.includes(question.id)).length}
    {" "}of {totalQuestions} completed in this demo
  </p>
</div>
            <div>
                <p className="text-xs text-zinc-500">
                    {actions.questionType === "written"
                        ? "Written response"
                        : "Choose one answer"}
                </p>

                <h2 
                   id="action-question-heading"
                   className="mt-3 text-base font-medium">
                   {actions.question}
                    </h2>    

                <p className="mt-2 text-xs text-zinc-500">
                    Demo only: answers stay in this session. Nothing is sent to an employer.
                    </p>     
            </div>
      {actions.questionType === "written" ? (
        <AnswerEditor
          answer={answer}
          isSubmitted={isSubmitted}
          onAnswerChange={onAnswerChange}
        />
      ) : (
        <fieldset>
          <legend className="sr-only">
            Choose your answer
          </legend>

          <div className="space-y-3">
            {actions.options.map((option) => (
              <label
                key={option}
                className={`flex cursor-pointer items-center gap-3 rounded-full border px-4 py-3 text-sm ${
                  answer === option
                    ? isDarkMode
                      ? "border-white"
                      : "border-black"
                    : borderColor
                }`}
              >
                <input
                  type="radio"
                  name={`answer-${actions.id}`}
                  value={option}
                  checked={answer === option}
                  disabled={isSubmitted}
                  onChange={() => onAnswerChange(option)}
                  className="accent-black"
                />

                <span>{option}</span>
              </label>
            ))}
          </div>
        </fieldset>
      )}

      <div className="mt-auto flex flex-wrap items-center gap-4 pt-6">
      <div
        className={`flex min-w-0 basis-64 grow items-center gap-3 rounded-xl border p-3 ${borderColor}`}
      >
        {actions.companyLogo ? (
          <img
            src={actions.companyLogo}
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

        <div className="min-w-0">
          <p className="text-sm font-medium">
            {actions.position}
          </p>

          <p className="mt-1 text-xs text-zinc-500">
            {actions.companyName}
          </p>
        </div>
      </div>
      <div className="ml-auto flex shrink-0 items-center gap-4">
        <button
          type="button"
          onClick={() => withdrawDialogRef.current?.showModal()}
          className={`rounded-xl border px-5 py-3 text-sm font-medium focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-blue-600 ${
            isDarkMode
              ? "border-zinc-500 bg-black text-white"
              : "border-transparent bg-black text-white"
          }`}
        >
          Withdraw
        </button>
        <button
          type="button"
          onClick={onSubmit}
          disabled={!answer.trim() || isSubmitted}
          className={`rounded-xl border px-5 py-3 text-sm font-medium focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-blue-600 disabled:cursor-not-allowed ${
            isDarkMode
              ? "border-zinc-500 bg-black text-white disabled:border-zinc-300 disabled:bg-zinc-200 disabled:text-zinc-600"
              : "border-transparent bg-black text-white disabled:border-zinc-200 disabled:bg-zinc-200 disabled:text-zinc-600"
          }`}
        >
          {isSubmitted ? "Submitted in demo" : "Submit"}
        </button>
      </div>
      </div>

      <dialog
        ref={withdrawDialogRef}
        aria-labelledby="withdraw-title"
        aria-describedby="withdraw-description"
        className="m-auto w-[calc(100%-2rem)] max-w-md rounded-3xl bg-white p-6 text-black shadow-xl backdrop:bg-black/40"
      >
        <h3 id="withdraw-title" className="text-base font-medium">
          Withdraw Application?
        </h3>
        <p id="withdraw-description" className="mt-2 text-sm leading-6 text-zinc-600">
          Are you sure you want to withdraw your application to{" "}
          {actions.companyName} for {actions.position}?
        </p>
        <p className="mt-2 text-xs text-zinc-500">
          Demo only: this removes the application from this session.
          Refreshing restores the dummy data.
        </p>
        <div className="mt-5 flex justify-end gap-2">
          <button
            type="button"
            autoFocus
            onClick={() => withdrawDialogRef.current?.close()}
            className="rounded-full bg-zinc-100 px-5 py-2 text-sm font-medium focus-visible:outline-2 focus-visible:outline-blue-600"
          >
            Cancel
          </button>
          <button
            type="button"
            onClick={() => {
              withdrawDialogRef.current?.close();
              onWithdraw();
            }}
            className="rounded-full bg-red-50 px-5 py-2 text-sm font-medium text-red-600 focus-visible:outline-2 focus-visible:outline-red-600"
          >
            Withdraw
          </button>
        </div>
      </dialog>
    </div>
  );
}
