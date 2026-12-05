import DocumentsWorkspace from "@/components/documents/documents-workspace";
import { demoDocuments } from "@/lib/demo-documents";

export default function DocumentsPage() {
  return <DocumentsWorkspace initialDocuments={demoDocuments} />;
}
