"use client";
import {useState} from "react";
import {BriefcaseBusiness} from "lucide-react";
import {useDashboardTheme} from "@/components/dashboard/dashboard-theme";
import type {ApplicationAction} from "@/types/application-action";


type ActionDetailsProps= {
    actions: ApplicationAction;
    applicationActions: ApplicationAction[];
}

export default function ActionDetails({actions,applicationActions,}: ActionDetailsProps){
    const isDarkMode = useDashboardTheme();
    const [answer, setAnswer]= useState("");

    const borderColor= isDarkMode
       ? "border-zinc-800"
       : "border-zinc-200";
    
    const questionIndex = applicationActions.findIndex(
        (action) => action.id === actions.id
    );
    
    const questionNumber = questionIndex + 1;
    const totalQuestions = applicationActions.length;

       return (
        <div className = "flex min-h-full flex-col gap-6">
            <div>
  <ol
    aria-label="Application questions"
    className="flex gap-2"
  >
    {applicationActions.map((question, index) => {
      const isCurrent = question.id === actions.id;

      return (
        <li
          key={question.id}
          aria-current={isCurrent ? "step" : undefined}
          className={`h-1.5 min-w-0 flex-1 rounded-full ${
            isCurrent
              ? "bg-[#28EC5C]"
              : isDarkMode
                ? "bg-zinc-800"
                : "bg-zinc-200"
          }`}
        >
          <span className="sr-only">
            Question {index + 1}
          </span>
        </li>
      );
    })}
  </ol>

  <p className="mt-3 text-xs text-zinc-500">
    Question {questionNumber} of {totalQuestions}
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
                    Practice preview: this answer is not saved or submitted.
                    </p>     
            </div>
            {actions.questionType === "written" ? (
        <div>
          <label
            htmlFor="action-answer"
            className="block text-sm font-medium"
          >
            Your answer
          </label>

          <textarea
            id="action-answer"
            value={answer}
            onChange={(event) => setAnswer(event.target.value)}
            placeholder="Enter your response"
            rows={4}
            className={`mt-2 w-full rounded-xl border bg-transparent p-3 text-sm leading-6 focus-visible:outline-2 focus-visible:outline-blue-600 ${borderColor}`}
          />
        </div>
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
                  onChange={() => setAnswer(option)}
                  className="accent-black"
                />

                <span>{option}</span>
              </label>
            ))}
          </div>
        </fieldset>
      )}

      <div
        className={`mt-auto flex items-center gap-3 rounded-xl border p-3 ${borderColor}`}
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
    </div>
  );
}
