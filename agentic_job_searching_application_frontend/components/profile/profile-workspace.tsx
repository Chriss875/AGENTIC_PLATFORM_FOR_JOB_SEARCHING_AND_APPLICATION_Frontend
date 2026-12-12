"use client";

import Link from "next/link";
import { useEffect, useState, type ReactNode } from "react";
import { ArrowRight, Award, BadgeCheck, BriefcaseBusiness, CircleAlert, FileText, FolderGit2, GraduationCap, Languages, Link as LinkIcon, MapPin, Pencil, Plus, UserRound } from "lucide-react";
import { useDashboardTheme } from "@/components/dashboard/dashboard-theme";
import { ComboField, SelectField, TagField, ToggleField } from "@/components/preferences/preference-fields";
import {
  createEmptyProfile, emptyProfileOptions, emptySummary, loadProfile, loadProfileOptions,
  moveBrowserProfileToServer, notifyProfileChanged, profileCompletion, safeProfileUrl, saveProfile,
} from "@/lib/profile-storage";
import {
  extraProfileSections, type ExtraProfileSection, type ProfileEducation, type ProfileExperience,
  type ProfileOptions, type ProfileSummary, type UserProfile,
} from "@/types/profile";
import { ProfileCard, ProfileEntries, ProfileField, profilePrimaryButton, profileSecondaryButton } from "./profile-fields";
import ProfileSkeleton from "./profile-skeleton";

type ProfileTab = "profile" | "personal";
type Section = "personal" | "summary" | "bio" | "lookingFor" | "links" | "location" | "experience" | "skills"
  | "education" | "registrations" | "languages" | "licence" | "projects" | ExtraProfileSection;
type TextKey = { [K in keyof UserProfile]: UserProfile[K] extends string ? K : never }[keyof UserProfile];

const THIS_YEAR = new Date().getFullYear();
const YEARS = Array.from({ length: THIS_YEAR + 7 - 1960 }, (_, index) => String(THIS_YEAR + 6 - index));
const MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
// Form IV and Form VI have no field of study.
const NO_FIELD_LEVELS = ["form4", "form6"];

function formatMonth(value: string) {
  const [year, month] = value.split("-");
  return year && month ? `${MONTHS[Number(month) - 1]} ${year}` : "";
}

function withBlank(options: string[], blank: string) {
  return [{ value: "", label: blank }, ...options.map((option) => ({ value: option, label: option }))];
}

function formatYears(summary: ProfileSummary) {
  if (!summary.experienceMonths) return "";
  if (summary.experienceMonths < 12) return `${summary.experienceMonths} month${summary.experienceMonths === 1 ? "" : "s"}`;
  return `${summary.experienceYears} year${summary.experienceYears === 1 ? "" : "s"}`;
}

export default function ProfileWorkspace() {
  const dark = useDashboardTheme();
  const [profile, setProfile] = useState(createEmptyProfile);
  const [summary, setSummary] = useState<ProfileSummary>(emptySummary);
  const [options, setOptions] = useState<ProfileOptions>(emptyProfileOptions);
  const [draft, setDraft] = useState(createEmptyProfile);
  const [tab, setTab] = useState<ProfileTab>("profile");
  const [editing, setEditing] = useState<Section | null>(null);
  const [loading, setLoading] = useState(true);
  const [loadFailed, setLoadFailed] = useState(false);
  const [loadAttempt, setLoadAttempt] = useState(0);
  const [saving, setSaving] = useState(false);
  const [notice, setNotice] = useState("");
  const [error, setError] = useState("");

  useEffect(() => {
    let cancelled = false;
    Promise.all([loadProfile(), loadProfileOptions()])
      .then(async ([state, profileOptions]) => {
        const moved = await moveBrowserProfileToServer(state, profileOptions).catch(() => null);
        if (cancelled) return;
        const current = moved ?? state;
        setProfile(current.profile); setDraft(current.profile); setSummary(current.summary); setOptions(profileOptions);
        if (moved) setNotice("We moved the profile saved in this browser to your account.");
        if (loadAttempt > 0) notifyProfileChanged();  // the sidebar may have failed to load too
      })
      .catch(() => { if (!cancelled) setLoadFailed(true); })
      .finally(() => { if (!cancelled) setLoading(false); });
    return () => { cancelled = true; };
  }, [loadAttempt]);

  useEffect(() => {
    if (!editing) return;
    const section = document.getElementById(`profile-${editing}`);
    section?.scrollIntoView({ block: "start" });
    section?.querySelector<HTMLElement>("input, textarea, select")?.focus({ preventScroll: true });
  }, [editing]);

  const border = dark ? "border-zinc-800" : "border-zinc-200";
  const muted = dark ? "text-zinc-300" : "text-zinc-600";
  const chip = `rounded-full px-3 py-1.5 text-sm ${dark ? "bg-zinc-800" : "bg-zinc-100"}`;
  const completion = profileCompletion(profile);
  const fullName = summary.fullName;
  const initials = fullName.split(/\s+/).filter(Boolean).slice(0, 2).map((part) => part[0]).join("");
  const location = [profile.town, profile.region].filter(Boolean).join(", ");
  const levelLabel = (value: string) => options.educationLevels.find((level) => level.value === value)?.label ?? "";
  const choiceLabel = (list: { value: string; label: string }[], value: string) => list.find((item) => item.value === value)?.label ?? value;

  function begin(section: Section) {
    setDraft(structuredClone(profile)); setEditing(section); setNotice(""); setError("");
  }
  function update<K extends keyof UserProfile>(key: K, value: UserProfile[K]) {
    setDraft((previous) => ({ ...previous, [key]: value }));
  }
  function updateEntry<K extends "experience" | "education" | "registrations" | "languages" | "projects">(
    key: K, id: string, changes: Partial<UserProfile[K][number]>,
  ) {
    setDraft((previous) => ({
      ...previous,
      [key]: (previous[key] as { id: string }[]).map((entry) => entry.id === id ? { ...entry, ...changes } : entry),
    }));
  }

  // Checks the browser can't do itself (dropdowns with typing have no "required").
  function missingInfo(): string {
    if (editing === "experience" && draft.experience.some((entry) => !entry.role || !entry.company)) return "Each job needs a role and a company.";
    if (editing === "experience" && draft.experience.some((entry) => !entry.current && !entry.endDate && entry.startDate)) return "Add an end date, or tick “I work here now”.";
    if (editing === "education" && draft.education.some((entry) => !entry.level)) return "Choose the level for each education entry.";
    if (editing === "registrations" && draft.registrations.some((entry) => !entry.body)) return "Choose the professional body for each registration.";
    if (editing === "languages" && draft.languages.some((entry) => !entry.language || !entry.level)) return "Choose a language and your level for each entry.";
    if (editing === "personal" && !draft.region) return "Choose the region you live in.";
    if (editing === "projects" && draft.projects.some((entry) => {
      const host = safeProfileUrl(entry.githubUrl) ? new URL(entry.githubUrl).hostname : "";
      return entry.githubUrl.trim() && host !== "github.com" && host !== "www.github.com";
    })) return "Use a github.com link in the GitHub field, or leave it empty.";
    return "";
  }

  async function commit() {
    const problem = missingInfo();
    if (problem) { setError(problem); return; }
    setSaving(true); setError("");
    try {
      const state = await saveProfile(draft);
      setProfile(state.profile); setDraft(state.profile); setSummary(state.summary);
      setEditing(null); setNotice("Your changes are saved.");
    } catch (failure) {
      setError(`Your changes could not be saved: ${failure instanceof Error ? failure.message : "unknown error"}. Your edits are still here; please try again.`);
    } finally { setSaving(false); }
  }
  function switchTab(next: ProfileTab) { setTab(next); setEditing(null); setNotice(""); setError(""); }
  function completeProfile() {
    let next: Section = "personal";
    if (!profile.firstName || !profile.lastName || !profile.email || !profile.whatsapp || !profile.region) next = "personal";
    else if (!profile.headline) next = "summary";
    else if (!profile.bio) next = "bio";
    else if (!profile.lookingFor) next = "lookingFor";
    else if (!profile.education.length) next = "education";
    else if (!profile.experience.length) next = "experience";
    else if (!profile.skills.length) next = "skills";
    else if (!profile.languages.length) next = "languages";
    setTab(next === "personal" ? "personal" : "profile"); begin(next);
  }

  function card(section: Section, title: string, view: ReactNode, form: ReactNode) {
    return <div id={`profile-${section}`} className="scroll-mt-6"><ProfileCard title={title} editing={editing === section} saving={saving}
      onEdit={() => begin(section)} onSave={commit} onCancel={() => { setEditing(null); setError(""); }}>
      {editing === section ? form : view}
    </ProfileCard></div>;
  }
  function empty(text: string) { return <p className={`text-sm leading-6 ${muted}`}>{text}</p>; }
  function text(value: string, fallback: string) { return <p className={`whitespace-pre-wrap break-words text-sm leading-7 ${muted}`}>{value || fallback}</p>; }
  function field(key: TextKey, label: string, extra: { multiline?: boolean; type?: string; required?: boolean; placeholder?: string } = {}) {
    return <ProfileField label={label} value={draft[key]} onChange={(value) => update(key, value)} {...extra} />;
  }
  const regionSelect = <SelectField label="Region *" options={withBlank(options.regions, "Select your region")} value={draft.region} onChange={(value) => update("region", value)} />;
  const statusField = <SelectField label="Job search status" options={withBlank(options.jobSearchStatus, "Not specified").slice(1)} value={draft.jobSearchStatus} onChange={(value) => update("jobSearchStatus", value)} />;

  if (loading) return <ProfileSkeleton />;

  // Never show editable cards when loading failed: saving them would overwrite the real profile.
  if (loadFailed) {
    return <div role="alert" className="max-w-3xl space-y-4 p-6">
      <p className={`text-sm ${dark ? "text-red-400" : "text-red-600"}`}>We couldn’t load your profile because the server isn’t reachable. Your saved profile is safe.</p>
      <button type="button" className={profileSecondaryButton} onClick={() => { setLoadFailed(false); setLoading(true); setLoadAttempt((attempt) => attempt + 1); }}>Try again</button>
    </div>;
  }

  const highlights = [
    { label: "Highest education", value: summary.highestEducation || "Not added" },
    { label: "Experience", value: formatYears(summary) || "Not added" },
    { label: "Registrations", value: profile.registrations.length ? profile.registrations.map((entry) => entry.body).join(", ") : "None" },
  ];

  return <div className={`min-h-full p-4 sm:p-6 ${dark ? "bg-zinc-950" : "bg-zinc-50/60"}`}>
    <div className="mx-auto grid max-w-[1440px] items-start gap-5 lg:grid-cols-[260px_minmax(0,1fr)] xl:grid-cols-[300px_minmax(0,1fr)]">
      <aside className={`rounded-2xl border p-5 lg:sticky lg:top-6 lg:max-h-[calc(100dvh_-_120px)] lg:overflow-y-auto ${border} ${dark ? "bg-zinc-900" : "bg-white"}`} aria-label="Profile navigation">
        <div className="flex justify-end"><button type="button" aria-label="Edit profile summary" onClick={() => { setTab("profile"); begin("summary"); }}
          className={`flex size-8 items-center justify-center rounded-lg border ${border} focus-visible:outline-2 focus-visible:outline-blue-600`}><Pencil size={15} aria-hidden="true" /></button></div>
        <div className="mx-auto mt-1 flex size-20 items-center justify-center rounded-2xl bg-zinc-800 text-2xl font-semibold text-white">
          {initials || <UserRound size={34} aria-hidden="true" />}
        </div>
        <h2 className="mt-5 break-words text-center text-xl font-semibold">{fullName || "Your name"}</h2>
        <p className={`mt-2 break-words text-center text-sm leading-6 ${muted}`}>{profile.headline || "Add your professional headline"}</p>
        {location && <p className={`mt-3 flex items-center justify-center gap-1.5 text-center text-xs ${muted}`}><MapPin size={14} className="shrink-0" aria-hidden="true" />{location}</p>}
        <p className={`mt-6 text-center text-xs font-medium ${muted}`}>Job search status</p>
        <div className="mt-2 text-center"><span className={`inline-block rounded-full px-3 py-1 text-xs font-medium ${dark ? "bg-zinc-800" : "bg-zinc-100"}`}>{profile.jobSearchStatus}</span></div>
        <hr className={`my-6 border-t ${border}`} />
        <nav aria-label="Profile sections" className="space-y-3">
          {([{ id: "profile", label: "Profile", description: "Your professional information", Icon: Pencil },
            { id: "personal", label: "Personal Info", description: "Your contact details", Icon: UserRound }] as const).map(({ id, label, description, Icon }) => (
            <button key={id} type="button" aria-pressed={tab === id} onClick={() => switchTab(id)}
              className={`flex w-full items-center gap-3 rounded-xl border p-4 text-left focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-blue-600 ${tab === id ? "border-zinc-500 bg-zinc-800 text-white" : border}`}>
              <Icon size={20} className="shrink-0" aria-hidden="true" /><span className="min-w-0 flex-1"><span className="block text-sm font-semibold">{label}</span><span className={`mt-1 block text-xs ${tab === id ? "text-zinc-200" : muted}`}>{description}</span></span><ArrowRight size={16} className="shrink-0" aria-hidden="true" />
            </button>
          ))}
        </nav>
        <div className="mt-6">
          <div className="flex justify-between text-xs font-medium"><span>Profile strength</span><span>{completion}%</span></div>
          <div role="progressbar" aria-label="Profile completeness" aria-valuemin={0} aria-valuemax={100} aria-valuenow={completion}
            className={`mt-2 h-1.5 overflow-hidden rounded-full ${dark ? "bg-zinc-700" : "bg-zinc-200"}`}><div className="h-full rounded-full bg-[#28EC5C] transition-[width] motion-reduce:transition-none" style={{ width: `${completion}%` }} /></div>
        </div>
      </aside>

      <div className="min-w-0 space-y-5">
        <div className={`flex flex-wrap items-center justify-between gap-4 rounded-2xl border p-5 ${border} ${dark ? "bg-zinc-900" : "bg-white"}`}>
          <div className="flex items-start gap-3"><CircleAlert size={22} className="mt-1 shrink-0 text-green-600" aria-hidden="true" /><div>
            <p className="text-lg font-semibold">Your profile is {completion}% complete</p>
            <p className={`mt-1 text-sm ${muted}`}>Your agent uses your education, experience and registrations to find jobs you qualify for.</p>
          </div></div>
          {completion < 100 && <button type="button" className={profilePrimaryButton} onClick={completeProfile}>Complete profile</button>}
        </div>
        {error && <p role="alert" className={`rounded-xl border p-4 text-sm ${dark ? "border-red-800 text-red-300" : "border-red-200 text-red-700"}`}>{error}</p>}
        <p role="status" className={`text-sm ${muted}`}>{notice}</p>

        {tab === "personal" ? card("personal", "Personal Info", <dl className="grid gap-x-10 gap-y-6 sm:grid-cols-2 sm:gap-y-7">
          {([["First Name", profile.firstName, true], ["Last Name", profile.lastName, true], ["Email Address", profile.email, true],
            ["WhatsApp Number", profile.whatsapp, true], ["Other Phone", profile.phone, false], ["Location", location, true],
            ["Birthday", profile.birthday, false], ["Address 1", profile.address, false], ["Address 2", profile.address2, false],
            ["Postal Code", profile.postalCode, false]] as const).map(([label, value, required]) => <div key={label} className="min-w-0"><dt className={`text-sm font-medium ${muted}`}>{label}{required && <span aria-hidden="true" className={dark ? "text-red-400" : "text-red-600"}> *</span>}</dt><dd className="mt-2 break-words text-base font-medium">{value || "–"}</dd></div>)}
        </dl>, <div className="grid gap-x-6 gap-y-5 sm:grid-cols-2">
          {field("firstName", "First Name", { required: true })}{field("lastName", "Last Name", { required: true })}
          {field("email", "Email Address", { type: "email", required: true })}
          <div>{field("whatsapp", "WhatsApp Number", { type: "tel", required: true, placeholder: "+255 7XX XXX XXX" })}<p className={`mt-2 text-xs ${muted}`}>Your agent sends jobs and the Apply button here.</p></div>
          {field("phone", "Other Phone (optional)", { type: "tel" })}
          {field("birthday", "Birthday (optional)", { type: "date" })}
          {regionSelect}{field("town", "Town or area", { placeholder: "e.g. Kinondoni" })}
          {field("address", "Address 1 (optional)")}{field("address2", "Address 2 (optional)")}{field("postalCode", "Postal Code (optional)")}
        </div>) : <>
          {card("summary", "Profile", <div className="space-y-4"><div className="space-y-3"><p className="text-xl font-semibold">{fullName || "Your name"}</p>{text(profile.headline, "Add a headline that describes your work.")}
            <div className={`flex flex-wrap items-center gap-3 text-sm ${muted}`}><span>{location || "Add your location"}</span><span className={`rounded-full px-2.5 py-1 text-xs ${dark ? "bg-zinc-800" : "bg-zinc-100"}`}>{profile.jobSearchStatus}</span></div></div>
            <dl className={`grid gap-4 border-t pt-4 sm:grid-cols-3 ${border}`}>{highlights.map(({ label, value }) => <div key={label} className="min-w-0"><dt className={`text-xs font-medium ${muted}`}>{label}</dt><dd className="mt-1 break-words text-sm font-semibold">{value}</dd></div>)}</dl>
          </div>, <>{field("headline", "Professional headline", { placeholder: "e.g. Accountant with 5 years in banking" })}{statusField}<p className={`text-xs ${muted}`}>Change your name under Personal Info.</p></>)}
          {card("bio", "Bio", text(profile.bio, "Introduce yourself, your background, and the work you enjoy."), field("bio", "Bio", { multiline: true }))}
          {profile.experience.length > 0 && <section className={`rounded-2xl border p-5 sm:p-6 ${border} ${dark ? "bg-zinc-900" : "bg-white"}`}>
            <h2 className="text-lg font-semibold">Where you have worked</h2><div className="mt-4 flex flex-wrap gap-3">{[...new Set(profile.experience.map((entry) => entry.company))].map((company) => <span key={company} className={`inline-flex items-center gap-2 rounded-xl border px-3 py-3 text-sm ${border}`}><BriefcaseBusiness size={18} aria-hidden="true" />{company}</span>)}</div>
          </section>}
          {card("lookingFor", "What you’re looking for", text(profile.lookingFor, "Describe the role, team, and work environment you’re looking for."), field("lookingFor", "What you’re looking for", { multiline: true }))}

          {card("education", "Education", profile.education.length ? <div className="space-y-6">{profile.education.map((entry) => <EducationView key={entry.id} entry={entry} level={levelLabel(entry.level)} muted={muted} text={text} />)}</div> : empty("Add your education, from Form IV to your highest qualification."),
            <ProfileEntries<ProfileEducation> title="Education" entries={draft.education}
              onAdd={() => update("education", [...draft.education, { id: crypto.randomUUID(), level: "", field: "", institution: "", result: "", status: "completed", startYear: "", endYear: "", description: "" }])}
              onRemove={(id) => update("education", draft.education.filter((entry) => entry.id !== id))}>
              {(entry) => {
                const group = options.educationLevels.find((level) => level.value === entry.level)?.group;
                const results = group ? options.resultsByGroup[group] ?? [] : [];
                return <>
                  <SelectField label="Level *" value={entry.level} options={[{ value: "", label: "Select level" }, ...options.educationLevels]}
                    onChange={(level) => updateEntry("education", entry.id, { level, result: "", ...(NO_FIELD_LEVELS.includes(level) ? { field: "" } : {}) })} />
                  {!NO_FIELD_LEVELS.includes(entry.level) && <ComboField label="Field of study" options={options.fieldsOfStudy} value={entry.field} placeholder="Select or type your field…" onChange={(value) => updateEntry("education", entry.id, { field: value })} />}
                  <ComboField label={NO_FIELD_LEVELS.includes(entry.level) ? "School" : "Institution"} options={NO_FIELD_LEVELS.includes(entry.level) ? [] : options.institutions} value={entry.institution} placeholder={NO_FIELD_LEVELS.includes(entry.level) ? "Type your school…" : "Select or type your institution…"} onChange={(value) => updateEntry("education", entry.id, { institution: value })} />
                  <div className="grid gap-4 sm:grid-cols-2">
                    <SelectField label="Status" value={entry.status} options={options.educationStatus} onChange={(status) => updateEntry("education", entry.id, { status: status as ProfileEducation["status"] })} />
                    <SelectField label="Result" value={entry.result} options={withBlank(results, entry.level ? "Not graded / prefer not to say" : "Choose a level first")} onChange={(result) => updateEntry("education", entry.id, { result })} />
                    <SelectField label="Start year" value={entry.startYear} options={withBlank(YEARS, "Select year")} onChange={(startYear) => updateEntry("education", entry.id, { startYear })} />
                    <SelectField label={entry.status === "studying" ? "Expected graduation year" : "Graduation year"} value={entry.endYear} options={withBlank(YEARS, "Select year")} onChange={(endYear) => updateEntry("education", entry.id, { endYear })} />
                  </div>
                  <ProfileField label="Description (optional)" multiline value={entry.description} onChange={(description) => updateEntry("education", entry.id, { description })} />
                </>;
              }}
            </ProfileEntries>)}

          {card("experience", "Experience", profile.experience.length ? <div className="space-y-6">
            {summary.experienceMonths > 0 && <p className={`text-sm ${muted}`}>Total experience: <span className="font-semibold">{formatYears(summary)}</span> (overlapping jobs counted once)</p>}
            {profile.experience.map((entry) => <ExperienceView key={entry.id} entry={entry} muted={muted} text={text} />)}</div> : empty("Add your work experience, including internships and field attachments."),
            <ProfileEntries<ProfileExperience> title="Experience" entries={draft.experience}
              onAdd={() => update("experience", [...draft.experience, { id: crypto.randomUUID(), role: "", company: "", area: "", employmentType: "", region: "", startDate: "", endDate: "", current: false, description: "" }])}
              onRemove={(id) => update("experience", draft.experience.filter((entry) => entry.id !== id))}>
              {(entry) => <>
                <ComboField label="Role *" options={options.roleTitles} value={entry.role} placeholder="Select or type your role…" onChange={(role) => updateEntry("experience", entry.id, { role })} />
                <ComboField label="Company *" options={options.companies} value={entry.company} placeholder="Select or type the company…" onChange={(company) => updateEntry("experience", entry.id, { company })} />
                <div className="grid gap-4 sm:grid-cols-2">
                  <SelectField label="Job function" value={entry.area} options={withBlank(options.areas, "Select function")} onChange={(area) => updateEntry("experience", entry.id, { area })} />
                  <SelectField label="Employment type" value={entry.employmentType} options={withBlank(options.employmentTypes, "Select type")} onChange={(employmentType) => updateEntry("experience", entry.id, { employmentType })} />
                  <ProfileField label="Start month" type="month" value={entry.startDate} onChange={(startDate) => updateEntry("experience", entry.id, { startDate })} />
                  {!entry.current && <ProfileField label="End month" type="month" value={entry.endDate} onChange={(endDate) => updateEntry("experience", entry.id, { endDate })} />}
                </div>
                <ToggleField label="I work here now" checked={entry.current} onChange={(current) => updateEntry("experience", entry.id, { current, endDate: current ? "" : entry.endDate })} />
                <SelectField label="Region" value={entry.region} options={withBlank(options.regions, "Select region")} onChange={(region) => updateEntry("experience", entry.id, { region })} />
                <ProfileField label="What you did (optional)" multiline value={entry.description} onChange={(description) => updateEntry("experience", entry.id, { description })} />
              </>}
            </ProfileEntries>)}

          {card("registrations", "Professional registrations", profile.registrations.length ? <div className="space-y-5">{profile.registrations.map((entry) => <div key={entry.id} className="flex items-start gap-3"><BadgeCheck size={22} className={`mt-0.5 shrink-0 ${muted}`} aria-hidden="true" /><div className="min-w-0"><h3 className="text-sm font-semibold">{entry.body}</h3><p className={`mt-1 text-sm ${muted}`}>{[choiceLabel(options.registrationStatus, entry.status), entry.number && `No. ${entry.number}`, entry.expiry && `Valid until ${formatMonth(entry.expiry)}`].filter(Boolean).join(" · ")}</p></div></div>)}</div>
            : empty("Add registrations such as CPA (NBAA), nursing (TNMC), medical (MCT), engineering (ERB) or advocate (TLS). Many jobs require them."),
            <ProfileEntries title="Registration" entries={draft.registrations}
              onAdd={() => update("registrations", [...draft.registrations, { id: crypto.randomUUID(), body: "", status: "registered", number: "", expiry: "" }])}
              onRemove={(id) => update("registrations", draft.registrations.filter((entry) => entry.id !== id))}>
              {(entry) => <>
                <ComboField label="Professional body *" options={options.registrationBodies} value={entry.body} placeholder="Select or type the body…" onChange={(body) => updateEntry("registrations", entry.id, { body })} />
                <SelectField label="Status" value={entry.status} options={options.registrationStatus} onChange={(status) => updateEntry("registrations", entry.id, { status })} />
                <div className="grid gap-4 sm:grid-cols-2">
                  <ProfileField label="Registration number (optional)" value={entry.number} onChange={(number) => updateEntry("registrations", entry.id, { number })} />
                  <ProfileField label="Valid until (optional)" type="month" value={entry.expiry} onChange={(expiry) => updateEntry("registrations", entry.id, { expiry })} />
                </div>
              </>}
            </ProfileEntries>)}

          {card("skills", "Skills", profile.skills.length ? <div className="flex flex-wrap gap-2">{profile.skills.map((skill) => <span key={skill} className={`rounded-full border px-3 py-1.5 text-sm ${border}`}>{skill}</span>)}</div> : empty("Add the skills you bring to your work."),
            <TagField label="Skills" options={options.skills} values={draft.skills} placeholder="Select or type a skill…" onChange={(skills) => update("skills", skills.slice(0, 30))} />)}

          {card("languages", "Languages", profile.languages.length ? <div className="flex flex-wrap gap-2">{profile.languages.map((entry) => <span key={entry.id} className={`inline-flex items-center gap-2 ${chip}`}><Languages size={15} aria-hidden="true" />{entry.language}<span className={muted}>· {choiceLabel(options.languageLevels, entry.level)}</span></span>)}</div> : empty("Add the languages you speak, such as Kiswahili and English."),
            <ProfileEntries title="Language" entries={draft.languages}
              onAdd={() => update("languages", [...draft.languages, { id: crypto.randomUUID(), language: "", level: "" }])}
              onRemove={(id) => update("languages", draft.languages.filter((entry) => entry.id !== id))}>
              {(entry) => <div className="grid gap-4 sm:grid-cols-2">
                <ComboField label="Language *" options={options.languages} value={entry.language} placeholder="Select or type…" onChange={(language) => updateEntry("languages", entry.id, { language })} />
                <SelectField label="Level *" value={entry.level} options={[{ value: "", label: "Select level" }, ...options.languageLevels]} onChange={(level) => updateEntry("languages", entry.id, { level })} />
              </div>}
            </ProfileEntries>)}

          {card("licence", "Driving licence", profile.licenceClasses.length ? <div className="flex flex-wrap gap-2">{profile.licenceClasses.map((value) => <span key={value} className={chip}>Class {choiceLabel(options.licenceClasses, value)}</span>)}</div> : empty("No driving licence added. Some driver, sales and field jobs need one."),
            <fieldset><legend className="text-sm font-medium">Classes you hold</legend><div className="mt-3 space-y-3">{options.licenceClasses.map((option) => <label key={option.value} className="flex cursor-pointer items-center gap-3 text-sm">
              <input type="checkbox" checked={draft.licenceClasses.includes(option.value)} className="size-4 accent-[#28EC5C]"
                onChange={() => update("licenceClasses", draft.licenceClasses.includes(option.value) ? draft.licenceClasses.filter((value) => value !== option.value) : [...draft.licenceClasses, option.value])} />
              <span>Class {option.label}</span></label>)}</div></fieldset>)}

          {card("projects", "Projects", profile.projects.length ? <div className="space-y-5">{profile.projects.map((entry) => <div key={entry.id} className="flex items-start gap-3"><FolderGit2 size={20} className={`mt-0.5 shrink-0 ${muted}`} aria-hidden="true" /><div className="min-w-0"><h3 className="text-sm font-semibold">{entry.name}</h3>{entry.description && text(entry.description, "")}
            <div className="mt-1 flex flex-wrap gap-4">{([["Website", entry.websiteUrl], ["GitHub", entry.githubUrl]] as const).map(([label, url]) => safeProfileUrl(url) && <a key={label} href={safeProfileUrl(url)} target="_blank" rel="noopener noreferrer" className="inline-flex items-center gap-1.5 text-sm underline"><LinkIcon size={14} aria-hidden="true" />{label}</a>)}</div></div></div>)}</div>
            : empty("Share work you are proud of. All project fields are optional except the name."),
            <ProfileEntries title="Project" entries={draft.projects}
              onAdd={() => update("projects", [...draft.projects, { id: crypto.randomUUID(), name: "", description: "", websiteUrl: "", githubUrl: "" }])}
              onRemove={(id) => update("projects", draft.projects.filter((entry) => entry.id !== id))}>
              {(entry) => <>
                <ProfileField label="Project name" required value={entry.name} onChange={(name) => updateEntry("projects", entry.id, { name })} />
                <ProfileField label="Website link" type="url" placeholder="https://" value={entry.websiteUrl} onChange={(websiteUrl) => updateEntry("projects", entry.id, { websiteUrl })} />
                <ProfileField label="GitHub link" type="url" placeholder="https://github.com/…" value={entry.githubUrl} onChange={(githubUrl) => updateEntry("projects", entry.id, { githubUrl })} />
                <ProfileField label="Description" multiline value={entry.description} onChange={(description) => updateEntry("projects", entry.id, { description })} />
              </>}
            </ProfileEntries>)}

          {card("links", "Links and docs", <div className="grid gap-3 sm:grid-cols-2">
            {[["LinkedIn profile", profile.linkedInUrl], ["Website", profile.websiteUrl], ["GitHub", profile.githubUrl]].map(([label, url]) => safeProfileUrl(url) ? <a key={label} href={safeProfileUrl(url)} target="_blank" rel="noopener noreferrer" className={`flex items-center gap-2 border-b py-3 text-sm underline-offset-4 hover:underline ${border}`}><LinkIcon size={16} aria-hidden="true" />{label}</a> : <p key={label} className={`border-b py-3 text-sm ${border} ${muted}`}>{label} · Not added</p>)}
            <Link href="/documents" className={`flex items-center gap-2 border-b py-3 text-sm underline-offset-4 hover:underline ${border}`}><FileText size={17} aria-hidden="true" />Manage documents (CV, certificates)<ArrowRight size={14} aria-hidden="true" /></Link>
          </div>, <>{field("linkedInUrl", "LinkedIn profile URL", { type: "url" })}{field("websiteUrl", "Website URL", { type: "url" })}{field("githubUrl", "GitHub URL", { type: "url" })}</>)}
          {card("location", "Location", text(location, "Add where you are based."), <div className="grid gap-4 sm:grid-cols-2">{regionSelect}{field("town", "Town or area")}</div>)}

          {extraProfileSections.filter((section) => profile.extras[section].length || editing === section).map((section) => <div key={section}>{card(section, section, <div className="space-y-4">{profile.extras[section].map((entry) => <div key={entry.id} className="flex items-start gap-3"><Award size={18} className={`mt-0.5 shrink-0 ${muted}`} aria-hidden="true" /><div className="min-w-0"><h3 className="text-sm font-semibold">{entry.title}</h3>{text(entry.description, "")}{safeProfileUrl(entry.url) && <a href={safeProfileUrl(entry.url)} target="_blank" rel="noopener noreferrer" className="mt-2 inline-flex items-center gap-2 text-sm underline"><LinkIcon size={14} aria-hidden="true" />Visit link</a>}</div></div>)}</div>,
            <ProfileEntries title="Entry" entries={draft.extras[section]} onAdd={() => update("extras", { ...draft.extras, [section]: [...draft.extras[section], { id: crypto.randomUUID(), title: "", description: "", url: "" }] })} onRemove={(id) => update("extras", { ...draft.extras, [section]: draft.extras[section].filter((entry) => entry.id !== id) })}>
              {(entry) => <>{([["title", "Title"], ["description", "Description"], ["url", "Link (optional)"]] as const).map(([key, label]) => <ProfileField key={key} label={label} value={entry[key]} required={key === "title"} multiline={key === "description"} type={key === "url" ? "url" : "text"} onChange={(value) => update("extras", { ...draft.extras, [section]: draft.extras[section].map((item) => item.id === entry.id ? { ...item, [key]: value } : item) })} />)}</>}
            </ProfileEntries>)}</div>)}
          <section className={`rounded-2xl border p-5 sm:p-6 ${border} ${dark ? "bg-zinc-900" : "bg-white"}`}><h2 className="text-lg font-semibold">Add more to your profile</h2><div className="mt-4 flex flex-wrap gap-2">{extraProfileSections.map((section) => <button key={section} type="button" onClick={() => { begin(section); if (!profile.extras[section].length) setDraft((previous) => ({ ...previous, extras: { ...previous.extras, [section]: [{ id: crypto.randomUUID(), title: "", description: "", url: "" }] } })); }}
            className={`inline-flex items-center gap-2 rounded-xl border border-dashed px-3 py-2 text-sm ${border} focus-visible:outline-2 focus-visible:outline-blue-600`}><Plus size={15} aria-hidden="true" />{section}</button>)}</div></section>
        </>}
        <p className={`pb-3 text-xs ${muted}`}>Your profile is saved to your account.</p>
      </div>
    </div>
  </div>;
}

function EducationView({ entry, level, muted, text }: { entry: ProfileEducation; level: string; muted: string; text: (value: string, fallback: string) => ReactNode }) {
  const years = entry.status === "studying"
    ? (entry.endYear ? `Studying · expected ${entry.endYear}` : "Studying now")
    : [entry.startYear, entry.endYear].filter(Boolean).join(" – ");
  return <div className="flex items-start gap-3"><GraduationCap size={23} className={`mt-1 shrink-0 ${muted}`} aria-hidden="true" /><div className="min-w-0">
    <h3 className="break-words text-sm font-semibold">{[level, entry.field].filter(Boolean).join(" · ") || "Education"}</h3>
    {entry.institution && <p className={`mt-1 text-sm ${muted}`}>{entry.institution}</p>}
    <p className={`mt-1 text-xs ${muted}`}>{[entry.result, years].filter(Boolean).join(" · ")}</p>
    {entry.description && <div className="mt-3">{text(entry.description, "")}</div>}
  </div></div>;
}

function ExperienceView({ entry, muted, text }: { entry: ProfileExperience; muted: string; text: (value: string, fallback: string) => ReactNode }) {
  const period = [formatMonth(entry.startDate), entry.current ? "Present" : formatMonth(entry.endDate)].filter(Boolean).join(" – ");
  return <div className="flex items-start gap-3"><BriefcaseBusiness size={22} className={`mt-1 shrink-0 ${muted}`} aria-hidden="true" /><div className="min-w-0">
    <h3 className="break-words text-sm font-semibold">{entry.role}</h3>
    <p className={`mt-1 text-sm ${muted}`}>{entry.company}</p>
    <p className={`mt-1 text-xs ${muted}`}>{[entry.employmentType, period, entry.region, entry.area].filter(Boolean).join(" · ")}</p>
    {entry.description && <div className="mt-3">{text(entry.description, "")}</div>}
  </div></div>;
}
