import type { JobDocument } from "@/types/document";

// Practice files, not documents uploaded by the user.
export const demoDocuments: JobDocument[] = [
  {
    id: "demo-resume", name: "Christopher_mtoi_resume", kind: "resume",
    source: "uploaded", extension: "pdf", createdAt: "2026-11-26T09:00:00Z",
    url: "/documents/demo-resume.pdf",
  },
  {
    id: "demo-cover-letter", name: "Sample_cover_letter", kind: "cover-letter",
    source: "generated", extension: "pdf", createdAt: "2026-12-01T09:00:00Z",
    url: "/documents/demo-cover-letter.pdf",
  },
];
