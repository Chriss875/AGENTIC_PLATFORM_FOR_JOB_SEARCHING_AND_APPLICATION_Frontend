"use client";

import Link from "next/link";
import { useEffect, useState, type ReactNode } from "react";
import { ArrowRight, BriefcaseBusiness, ChevronDown, CircleAlert, FileText, GraduationCap, Link as LinkIcon, MapPin, Pencil, Plus, UserRound } from "lucide-react";
import { useDashboardTheme } from "@/components/dashboard/dashboard-theme";
import { createEmptyProfile, loadProfile, profileCompletion, safeProfileUrl, saveProfile } from "@/lib/profile-storage";
import { extraProfileSections, type ExtraProfileSection, type UserProfile } from "@/types/profile";
import { ProfileCard, ProfileEntries, ProfileField, profilePrimaryButton } from "./profile-fields";

type ProfileTab = "profile" | "personal";
type Section = "personal" | "summary" | "bio" | "lookingFor" | "links" | "location" | "experience" | "skills" | "education" | ExtraProfileSection;

export default function ProfileWorkspace() {
  const dark = useDashboardTheme();
  const [profile, setProfile] = useState(createEmptyProfile);
  const [draft, setDraft] = useState(createEmptyProfile);
  const [tab, setTab] = useState<ProfileTab>("profile");
  const [editing, setEditing] = useState<Section | null>(null);
  const [ready, setReady] = useState(false);
  const [notice, setNotice] = useState("");
  const [error, setError] = useState("");
  useEffect(() => {
    let cancelled = false;
    loadProfile().then((saved) => {
      if (!cancelled) { setProfile(saved); setDraft(saved); setReady(true); }
    }).catch(() => {
      if (!cancelled) { setError("Your saved profile could not be loaded. You can enter your details and save again."); setReady(true); }
    });
    return () => { cancelled = true; };
  }, []);
  useEffect(() => {
    if (!editing) return;
    const section = document.getElementById(`profile-${editing}`);
    section?.scrollIntoView({ block: "start" });
    section?.querySelector<HTMLElement>("input, textarea, select")?.focus({ preventScroll: true });
  }, [editing]);

  const border = dark ? "border-zinc-800" : "border-zinc-200";
  const muted = dark ? "text-zinc-300" : "text-zinc-600";
  const completion = profileCompletion(profile);
  const initials = profile.fullName.trim().split(/\s+/).filter(Boolean).slice(0, 2).map((part) => part[0]).join("");
  const location = [profile.city, profile.country].filter(Boolean).join(", ");

  function begin(section: Section) {
    setDraft(structuredClone(profile)); setEditing(section); setNotice("");
  }
  function update<K extends keyof UserProfile>(key: K, value: UserProfile[K]) {
    setDraft((previous) => ({ ...previous, [key]: value }));
  }
  function commit() {
    const urls = [draft.linkedInUrl, draft.websiteUrl, draft.githubUrl, ...Object.values(draft.extras).flat().map((entry) => entry.url)];
    if (urls.some((url) => url.trim() && !safeProfileUrl(url))) {
      setError("Use a full http:// or https:// address for each link."); return;
    }
    try {
      const nameParts = draft.fullName.trim().split(/\s+/);
      const names = editing === "personal"
        ? { fullName: [draft.firstName.trim(), draft.lastName.trim()].filter(Boolean).join(" ") }
        : editing === "summary"
          ? { firstName: nameParts[0] ?? "", lastName: nameParts.slice(1).join(" ") }
          : {};
      const saved = { ...draft, ...names, skills: [...new Set(draft.skills.map((skill) => skill.trim()).filter(Boolean))] };
      saveProfile(saved); setProfile(saved); setEditing(null); setError("");
      setNotice("Your changes are saved in this browser.");
    } catch { setError("Your changes could not be saved. Check that browser storage is available and try again."); }
  }
  function switchTab(next: ProfileTab) { setTab(next); setEditing(null); setNotice(""); }
  function completeProfile() {
    let next: Section = "personal";
    if (!profile.fullName.trim() || !profile.email.trim() || !profile.city.trim() || !profile.country.trim()) next = "personal";
    else if (!profile.headline.trim()) next = "summary";
    else if (!profile.bio.trim()) next = "bio";
    else if (!profile.lookingFor.trim()) next = "lookingFor";
    else if (!profile.linkedInUrl.trim() && !profile.websiteUrl.trim() && !profile.githubUrl.trim()) next = "links";
    else if (!profile.skills.length) next = "skills";
    else if (!profile.experience.length) next = "experience";
    else if (!profile.education.length) next = "education";
    setTab(next === "personal" ? "personal" : "profile"); begin(next);
  }
  function card(section: Section, title: string, view: ReactNode, form: ReactNode) {
    return <div id={`profile-${section}`} className="scroll-mt-6"><ProfileCard title={title} editing={editing === section} onEdit={() => begin(section)} onSave={commit} onCancel={() => setEditing(null)}>
      {editing === section ? form : view}
    </ProfileCard></div>;
  }
  function empty(text: string) { return <p className={`text-sm leading-6 ${muted}`}>{text}</p>; }
  function text(value: string, fallback: string) { return <p className={`whitespace-pre-wrap break-words text-sm leading-7 ${muted}`}>{value || fallback}</p>; }
  function field(key: "fullName" | "firstName" | "lastName" | "birthday" | "address" | "address2" | "postalCode" | "headline" | "email" | "phone" | "city" | "country" | "bio" | "lookingFor" | "linkedInUrl" | "websiteUrl" | "githubUrl", label: string, options: { multiline?: boolean; type?: string; required?: boolean } = {}) {
    return <ProfileField label={label} value={draft[key]} onChange={(value) => update(key, value)} {...options} />;
  }
  const locationForm = <div className="grid gap-4 sm:grid-cols-2">{field("city", "City")}{field("country", "Country")}</div>;
  const statusField = <label className="block text-sm font-medium">Job search status
    <span className="relative mt-2 block">
    <select value={draft.jobSearchStatus} onChange={(event) => update("jobSearchStatus", event.target.value)}
      className={`w-full appearance-none rounded-xl border py-2.5 pr-10 pl-3 outline-none focus:ring-2 focus:ring-zinc-400 ${dark ? "border-zinc-600 bg-zinc-950" : "border-zinc-300 bg-white"}`}>
      {["Not specified", "Actively looking", "Open to opportunities", "Not looking"].map((status) => <option key={status}>{status}</option>)}
    </select>
    <ChevronDown size={16} aria-hidden="true" className="pointer-events-none absolute top-1/2 right-3 -translate-y-1/2" />
    </span>
  </label>;

  if (!ready) return <div role="status" className="p-6 text-sm">Loading profile…</div>;

  return <div className={`min-h-full p-4 sm:p-6 ${dark ? "bg-zinc-950" : "bg-zinc-50/60"}`}>
    <div className="mx-auto grid max-w-[1440px] items-start gap-5 lg:grid-cols-[260px_minmax(0,1fr)] xl:grid-cols-[300px_minmax(0,1fr)]">
      <aside className={`rounded-2xl border p-5 lg:sticky lg:top-6 lg:max-h-[calc(100dvh_-_120px)] lg:overflow-y-auto ${border} ${dark ? "bg-zinc-900" : "bg-white"}`} aria-label="Profile navigation">
        <div className="flex justify-end"><button type="button" aria-label="Edit profile summary" onClick={() => { setTab("profile"); begin("summary"); }}
          className={`flex size-8 items-center justify-center rounded-lg border ${border} focus-visible:outline-2 focus-visible:outline-blue-600`}><Pencil size={15} aria-hidden="true" /></button></div>
        <div className="mx-auto mt-1 flex size-20 items-center justify-center rounded-2xl bg-zinc-800 text-2xl font-semibold text-white">
          {initials || <UserRound size={34} aria-hidden="true" />}
        </div>
        <h2 className="mt-5 break-words text-center text-xl font-semibold">{profile.fullName || "Your name"}</h2>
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
            <p className={`mt-1 text-sm ${muted}`}>Keep your professional information and contact details up to date.</p>
          </div></div>
          {completion < 100 && <button type="button" className={profilePrimaryButton} onClick={completeProfile}>Complete profile</button>}
        </div>
        {error && <p role="alert" className={`rounded-xl border p-4 text-sm ${dark ? "border-red-800 text-red-300" : "border-red-200 text-red-700"}`}>{error}</p>}
        <p role="status" className={`text-sm ${muted}`}>{notice}</p>

        {tab === "personal" ? card("personal", "Personal Info", <dl className="grid gap-x-10 gap-y-6 sm:grid-cols-2 sm:gap-y-7">
          {[["First Name", profile.firstName], ["Last Name", profile.lastName], ["Email Address", profile.email], ["Phone Number", profile.phone], ["Birthday", profile.birthday], ["Location", location], ["Address 1", profile.address], ["Address 2", profile.address2], ["Postal Code", profile.postalCode]].map(([label, value]) => <div key={label} className="min-w-0"><dt className={`text-sm font-medium ${muted}`}>{label}{!["Address 2", "Postal Code"].includes(label) && <span aria-hidden="true" className={dark ? "text-red-400" : "text-red-600"}> *</span>}</dt><dd className="mt-2 break-words text-base font-medium">{value || "–"}</dd></div>)}
        </dl>, <div className="grid gap-x-6 gap-y-5 sm:grid-cols-2">
          {field("firstName", "First Name", { required: true })}{field("lastName", "Last Name", { required: true })}
          {field("email", "Email Address", { type: "email", required: true })}{field("phone", "Phone Number", { type: "tel", required: true })}
          {field("birthday", "Birthday", { type: "date", required: true })}
          <fieldset className="min-w-0"><legend className="text-sm font-medium">Location<span aria-hidden="true" className={dark ? "text-red-400" : "text-red-600"}> *</span></legend><div className="mt-2 grid gap-3">{field("city", "City", { required: true })}{field("country", "Country", { required: true })}</div></fieldset>
          {field("address", "Address 1", { required: true })}{field("address2", "Address 2")}{field("postalCode", "Postal Code")}
        </div>) : <>
          {card("summary", "Profile", <div className="space-y-3"><p className="text-xl font-semibold">{profile.fullName || "Your name"}</p>{text(profile.headline, "Add a headline that describes your work.")}
            <div className={`flex flex-wrap items-center gap-3 text-sm ${muted}`}><span>{location || "Add your location"}</span><span className={`rounded-full px-2.5 py-1 text-xs ${dark ? "bg-zinc-800" : "bg-zinc-100"}`}>{profile.jobSearchStatus}</span></div>
          </div>, <>{field("fullName", "Full name")}{field("headline", "Professional headline")}{statusField}</>)}
          {card("bio", "Bio", text(profile.bio, "Introduce yourself, your background, and the work you enjoy."), field("bio", "Bio", { multiline: true }))}
          {profile.experience.length > 0 && <section className={`rounded-2xl border p-5 sm:p-6 ${border} ${dark ? "bg-zinc-900" : "bg-white"}`}>
            <h2 className="text-lg font-semibold">Where you have worked</h2><div className="mt-4 flex flex-wrap gap-3">{[...new Set(profile.experience.map((entry) => entry.company))].map((company) => <span key={company} className={`inline-flex items-center gap-2 rounded-xl border px-3 py-3 text-sm ${border}`}><BriefcaseBusiness size={18} aria-hidden="true" />{company}</span>)}</div>
          </section>}
          {card("lookingFor", "What you’re looking for", text(profile.lookingFor, "Describe the role, team, and work environment you’re looking for."), field("lookingFor", "What you’re looking for", { multiline: true }))}
          {card("links", "Links and docs", <div className="grid gap-3 sm:grid-cols-2">
            {[["LinkedIn profile", profile.linkedInUrl], ["Website", profile.websiteUrl], ["GitHub", profile.githubUrl]].map(([label, url]) => safeProfileUrl(url) ? <a key={label} href={safeProfileUrl(url)} target="_blank" rel="noopener noreferrer" className={`flex items-center gap-2 border-b py-3 text-sm underline-offset-4 hover:underline ${border}`}><LinkIcon size={16} aria-hidden="true" />{label}</a> : <p key={label} className={`border-b py-3 text-sm ${border} ${muted}`}>{label} · Not added</p>)}
            <Link href="/documents" className={`flex items-center gap-2 border-b py-3 text-sm underline-offset-4 hover:underline ${border}`}><FileText size={17} aria-hidden="true" />Manage documents<ArrowRight size={14} aria-hidden="true" /></Link>
          </div>, <>{field("linkedInUrl", "LinkedIn profile URL", { type: "url" })}{field("websiteUrl", "Website URL", { type: "url" })}{field("githubUrl", "GitHub URL", { type: "url" })}</>)}
          {card("location", "Location", text(location, "Add where you are based."), locationForm)}
          {card("experience", "Experience", profile.experience.length ? <div className="space-y-6">{profile.experience.map((entry) => <div key={entry.id} className="flex items-start gap-3"><BriefcaseBusiness size={22} className={`mt-1 shrink-0 ${muted}`} aria-hidden="true" /><div className="min-w-0"><h3 className="break-words text-sm font-semibold">{entry.role}</h3><p className={`mt-1 text-sm ${muted}`}>{entry.company}</p><p className={`mt-1 text-xs ${muted}`}>{[entry.employmentType, entry.startDate, entry.endDate || "Present"].filter(Boolean).join(" · ")}</p>{entry.description && <div className="mt-3">{text(entry.description, "")}</div>}</div></div>)}</div> : empty("Add your work experience."),
            <ProfileEntries title="Experience" entries={draft.experience} onAdd={() => update("experience", [...draft.experience, { id: crypto.randomUUID(), role: "", company: "", employmentType: "", startDate: "", endDate: "", description: "" }])} onRemove={(id) => update("experience", draft.experience.filter((entry) => entry.id !== id))}>
              {(entry) => <>{([ ["role", "Role"], ["company", "Company"], ["employmentType", "Employment type"], ["startDate", "Start date"], ["endDate", "End date (leave blank if current)"], ["description", "Description"] ] as const).map(([key, label]) => <ProfileField key={key} label={label} value={entry[key]} required={key === "role" || key === "company"} type={key.includes("Date") ? "month" : "text"} multiline={key === "description"} onChange={(value) => update("experience", draft.experience.map((item) => item.id === entry.id ? { ...item, [key]: value } : item))} />)}</>}
            </ProfileEntries>)}
          {card("skills", "Skills", profile.skills.length ? <div className="flex flex-wrap gap-2">{profile.skills.map((skill) => <span key={skill} className={`rounded-full border px-3 py-1.5 text-sm ${border}`}>{skill}</span>)}</div> : empty("Add the skills you bring to your work."), <ProfileField label="Skills (separate each with a comma)" value={draft.skills.join(",")} multiline onChange={(value) => update("skills", value.split(","))} />)}
          {card("education", "Education", profile.education.length ? <div className="space-y-6">{profile.education.map((entry) => <div key={entry.id} className="flex items-start gap-3"><GraduationCap size={23} className={`mt-1 shrink-0 ${muted}`} aria-hidden="true" /><div className="min-w-0"><h3 className="break-words text-sm font-semibold">{entry.school}</h3><p className={`mt-1 text-sm ${muted}`}>{entry.qualification}</p><p className={`mt-1 text-xs ${muted}`}>{[entry.startDate, entry.endDate || "Present"].filter(Boolean).join(" – ")}</p>{entry.description && <div className="mt-3">{text(entry.description, "")}</div>}</div></div>)}</div> : empty("Add your education and qualifications."),
            <ProfileEntries title="Education" entries={draft.education} onAdd={() => update("education", [...draft.education, { id: crypto.randomUUID(), school: "", qualification: "", startDate: "", endDate: "", description: "" }])} onRemove={(id) => update("education", draft.education.filter((entry) => entry.id !== id))}>
              {(entry) => <>{([["school", "School or university"], ["qualification", "Qualification or field of study"], ["startDate", "Start date"], ["endDate", "End date (leave blank if current)"], ["description", "Description"]] as const).map(([key, label]) => <ProfileField key={key} label={label} value={entry[key]} required={key === "school" || key === "qualification"} type={key.includes("Date") ? "month" : "text"} multiline={key === "description"} onChange={(value) => update("education", draft.education.map((item) => item.id === entry.id ? { ...item, [key]: value } : item))} />)}</>}
            </ProfileEntries>)}
          {extraProfileSections.filter((section) => profile.extras[section].length || editing === section).map((section) => <div key={section}>{card(section, section, <div className="space-y-4">{profile.extras[section].map((entry) => <div key={entry.id}><h3 className="text-sm font-semibold">{entry.title}</h3>{text(entry.description, "")}{safeProfileUrl(entry.url) && <a href={safeProfileUrl(entry.url)} target="_blank" rel="noopener noreferrer" className="mt-2 inline-flex items-center gap-2 text-sm underline"><LinkIcon size={14} aria-hidden="true" />Visit link</a>}</div>)}</div>,
            <ProfileEntries title={section === "Languages" ? "Language" : "Entry"} entries={draft.extras[section]} onAdd={() => update("extras", { ...draft.extras, [section]: [...draft.extras[section], { id: crypto.randomUUID(), title: "", description: "", url: "" }] })} onRemove={(id) => update("extras", { ...draft.extras, [section]: draft.extras[section].filter((entry) => entry.id !== id) })}>
              {(entry) => <>{([["title", section === "Languages" ? "Language" : "Title"], ["description", section === "Languages" ? "Proficiency" : "Description"], ["url", "Link (optional)"]] as const).map(([key, label]) => <ProfileField key={key} label={label} value={entry[key]} required={key === "title"} multiline={key === "description" && section !== "Languages"} type={key === "url" ? "url" : "text"} onChange={(value) => update("extras", { ...draft.extras, [section]: draft.extras[section].map((item) => item.id === entry.id ? { ...item, [key]: value } : item) })} />)}</>}
            </ProfileEntries>)}</div>)}
          <section className={`rounded-2xl border p-5 sm:p-6 ${border} ${dark ? "bg-zinc-900" : "bg-white"}`}><h2 className="text-lg font-semibold">Add more to your profile</h2><div className="mt-4 flex flex-wrap gap-2">{extraProfileSections.map((section) => <button key={section} type="button" onClick={() => { begin(section); if (!profile.extras[section].length) setDraft((previous) => ({ ...previous, extras: { ...previous.extras, [section]: [{ id: crypto.randomUUID(), title: "", description: "", url: "" }] } })); }}
            className={`inline-flex items-center gap-2 rounded-xl border border-dashed px-3 py-2 text-sm ${border} focus-visible:outline-2 focus-visible:outline-blue-600`}><Plus size={15} aria-hidden="true" />{section}</button>)}</div></section>
        </>}
        <p className={`pb-3 text-xs ${muted}`}>Profile changes are saved in this browser.</p>
      </div>
    </div>
  </div>;
}
