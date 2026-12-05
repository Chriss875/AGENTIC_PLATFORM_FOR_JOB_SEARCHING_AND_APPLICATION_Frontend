# Profile page QA

final result: passed

## Target and evidence

User requested the two-column structure of `/Users/apple/Desktop/Screenshot 2026-12-05 at 07.24.38.png`, with only Profile and Personal Info navigation and the professional fields from the three `07.21.24`, `07.21.33`, and `07.21.41` screenshots on the same date. This is a combination of references, not a pixel clone of the fourth image's recruiter/referral/document panels.

- Full composition comparison: `.design-qa/profile-comparison.png`. Source and rendered implementation are each fitted into a 1148 × 655 white comparison cell. Source: 2878 × 1436 pixels. Implementation viewport: 1679 × 790 CSS pixels, density 1. Existing dashboard navigation is retained; proportions intentionally adapt to its available content area.
- Implementation: `.design-qa/profile-desktop.png`, `.design-qa/profile-dark.png`, `.design-qa/profile-narrow.png` (760 × 800).
- Edit states: `.design-qa/profile-personal-editor.png`, `.design-qa/profile-experience-editor.png`.
- Follow-up chevron reference: `/Users/apple/Desktop/Screenshot 2026-12-05 at 07.31.47.png`. `.design-qa/profile-chevron-comparison.png` shows the reference and corrected input region; `.design-qa/profile-chevron.png` is the full current screenshot at 1148 × 655. Regions are fitted into equal 850 × 200 comparison cells, with different source crop sizes explicitly acknowledged.

## Review and fixes

- Typography: existing dashboard font, 14px fields/body, 12px metadata, 18–20px card titles. Readable hierarchy replaces the reference export's tiny scale.
- Layout: summary/navigation card left, completion banner and editable cards right; only Profile and Personal Info in local navigation. Main dashboard sidebar remains. Narrow layouts stack without horizontal overflow (760px measured client and scroll width).
- Colors: existing black/white buttons and neutral cards retained in both themes. Completion uses existing green. Reference cyan brand styling is intentionally not imported into the existing app.
- Assets: initials follow reference four; empty avatar uses Lucide UserRound. Experience and education use Lucide icons, not invented company/university logos. No portrait or logo is fabricated.
- Copy/content: requested fields are present: summary/status, bio, work history, looking for, links/docs, location, experience, skills, education, and optional Languages/Projects/Volunteering/Awards/Publications/Patents. Personal Info contains name/email/phone/city/country; additional demographic fields were not specified. Documents links to the existing Documents page. New profiles start empty, and test-only preview entries were removed after checks.
- Fixed short-screen left-card clipping with bounded internal scrolling. Complete profile now opens the next incomplete section. Editing scrolls/focuses its section.
- Follow-up chevron was too close to the border. Native arrow is hidden; Lucide ChevronDown is pointer-events-none, measured exactly 12px inside the right edge and vertically centred (0px centre offset). Input has reserved right padding.

## Verification and limits

### Personal Info revision (07.33.37 reference)

- New reference: `/Users/apple/Desktop/Screenshot 2026-12-05 at 07.33.37.png`. Added all twelve displayed labels in their two-column row order: First Name/Last Name, Preferred Name/Suffix Name, Email Address/Phone Number, Birthday/Location, Address/Address 2, Address 3/Postal Code. Empty values use a dash. Location edits City and Country.
- `.design-qa/profile-personal-comparison.png` compares the reference fitted into an 831 × 554 cell with the actual 831 × 554 card crop from a 1439 × 1000 CSS viewport (density 1). Different card aspect ratios are intentionally retained: available dashboard width is narrower than the standalone reference, while type stays readable at 14/16px. Rounded border, edit icon, label hierarchy, and row pairing match the requested structure.
- Follow-up `/Users/apple/Desktop/Screenshot 2026-12-05 at 07.34.05.png`: softened avatar and selected Profile/Personal Info navigation background from pure black to zinc-800 (#27272a), retaining white text. Other dashboard buttons are outside this change.
- Browser checked edited first/last names updating the summary, address/postal saves surviving reload, dark contrast, and cleared temporary preview data after testing. Existing stored full names migrate into first/last fields; an isolated migration/round-trip assertion passes. TypeScript and targeted ESLint pass. No browser console errors. Viewport reset.
- This revision supersedes the earlier five-field Personal Info scope. No actionable P0/P1/P2 findings remain.

Browser verified sidebar navigation, Personal Info and Profile switching, save/reload persistence, summary/status edits, skills trimming/deduplication, add/save/remove experience and education, optional project/link, cancel discarding edits, completion updates, light/dark themes, and narrow layout. No browser console errors. Temporary viewport overrides reset. TypeScript and targeted ESLint pass.

Profile storage is local to this browser; no backend, external profile publishing, recruiter visibility, or real autofill integration is claimed. No actionable P0/P1/P2 findings remain. P3: source reference has a portrait and organization logos; users' real assets are not available, so the interface uses its initials and icon states.

---

# Previous Inbox and layout updates QA

final result: passed

Current scope: frontend Inbox and the requested New Jobs divider, inline Documents selector, and wider Mail list. Previous QA is preserved in `.design-qa/previous-dashboard-qa.md`.

## References and evidence

- Inbox: `/Users/apple/Desktop/Screenshot 2026-12-04 at 23.39.21.png`.
- Folder menu: `/Users/apple/Desktop/Screenshot 2026-12-04 at 23.46.07.png`.
- Reader/actions: `/Users/apple/Desktop/Screenshot 2026-12-04 at 23.53.44.png`.
- Divider: `/Users/apple/Desktop/Screenshot 2026-12-05 at 00.00.02.png`.
- Segmented selector: `/Users/apple/Desktop/Screenshot 2026-12-04 at 23.45.20.png`.
- Layout revisions: `/Users/apple/Desktop/Screenshot 2026-12-05 at 00.05.45.png` and `/Users/apple/Desktop/Screenshot 2026-12-05 at 00.08.41.png`.
- `.design-qa/inbox-comparison.png`: reference app cropped at (47,82), 1416 × 915, beside implementation at the same size.
- `.design-qa/inbox-menu-comparison.png`: normalized menu regions. Implementation contains only Starred, Archived, Sent.
- Final states: `.design-qa/inbox-empty.png`, `.design-qa/inbox-reader.png`, `.design-qa/inbox-menu.png`.
- Layout captures: `.design-qa/documents-inline-switch.png`, `.design-qa/job-details-divider.png`.

## Fidelity and revised layout

Existing dashboard typography and shell are preserved: 14px body/controls, 12px metadata. White/light neutral surfaces have corresponding dark theme styles. Black buttons retain white text and visible dark-mode borders. Existing NMB artwork and Lucide fallback icons are reused.

The Mail list is now 440px maximum width instead of 390px, with no adjacent Inbox label beside Mail. Category pills wrap responsively. Reader body and bottom Reply/Star/Archive actions follow the supplied reference; there is no bottom dots menu. The existing sidebar/header proportions and readable typography intentionally follow the established app.

Documents categories and search/upload/filter share a desktop row (both measured y=96, height=40). The white category pill slides on a gray track and respects reduced motion. All three categories switch content. Narrow layouts wrap.

The divider below employment/location chips has a measured 20px inset on both ends.

## Validation

- Browser checked selection/full body, read state, search, category filtering, Starred/Archived/Sent, star/unstar, archive/restore, previous/next, and demo replies.
- Saving a demo reply adds it to Sent; cancelling preserves its draft.
- Mobile list/reader navigation and feedback checked at 760 × 800; light/dark inspected; temporary viewport overrides reset.
- No browser console errors remained.
- Fixed archive feedback being cleared on selection, mobile feedback visibility, and reader scroll reset on switching messages.
- TypeScript passes. Targeted ESLint has no errors; existing Job Details image warning remains.
- Utility assertions cover folder/category/body search, archive transitions, and reply subject handling.
- No actionable P0/P1/P2 findings remain within this frontend scope.

## Limits

Inbox uses fictional demo messages and in-memory state. Gmail authentication, synchronization, and real sending remain for the backend phase. Refresh reports demo status. No real email was read or sent.
