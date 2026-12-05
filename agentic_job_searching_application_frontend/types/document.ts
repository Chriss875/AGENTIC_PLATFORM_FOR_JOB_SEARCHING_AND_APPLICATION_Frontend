export type DocumentKind = "resume" | "cover-letter" | "academic-transcript";
export type DocumentSource = "uploaded" | "generated";
export type DocumentExtension = "pdf" | "doc" | "docx";

export type JobDocument = {
  id: string;
  name: string;
  kind: DocumentKind;
  source: DocumentSource;
  extension: DocumentExtension;
  createdAt: string;
  url: string;
};

export type DocumentAction = "view" | "rename" | "delete";
