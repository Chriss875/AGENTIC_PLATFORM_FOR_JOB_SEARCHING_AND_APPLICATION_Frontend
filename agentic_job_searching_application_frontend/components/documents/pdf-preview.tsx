"use client";

import { useEffect, useRef, useState } from "react";
import { ChevronLeft, ChevronRight } from "lucide-react";
import { useDashboardTheme } from "@/components/dashboard/dashboard-theme";

// Only the PDF.js methods used by this viewer. The runtime is served locally.
type Viewport = { width: number; height: number };
type RenderTask = { promise: Promise<void>; cancel: () => void };
type PdfPage = {
  getViewport: (options: { scale: number }) => Viewport;
  render: (options: {
    canvas: HTMLCanvasElement;
    canvasContext: CanvasRenderingContext2D;
    viewport: Viewport;
  }) => RenderTask;
};
type PdfDocument = { numPages: number; getPage: (page: number) => Promise<PdfPage> };
type LoadingTask = { promise: Promise<PdfDocument>; destroy: () => Promise<void> };
type PdfLibrary = {
  GlobalWorkerOptions: { workerSrc: string };
  getDocument: (options: {
    url: string; cMapUrl: string; cMapPacked: boolean;
    standardFontDataUrl: string; wasmUrl: string; isEvalSupported: boolean;
  }) => LoadingTask;
};

export default function PdfPreview({ url, name }: { url: string; name: string }) {
  const isDarkMode = useDashboardTheme();
  const canvasRef = useRef<HTMLCanvasElement>(null);
  const [pdf, setPdf] = useState<PdfDocument | null>(null);
  const [pageNumber, setPageNumber] = useState(1);
  const [renderedPage, setRenderedPage] = useState(0);
  const [error, setError] = useState("");
  const muted = isDarkMode ? "text-zinc-400" : "text-zinc-500";

  useEffect(() => {
    let cancelled = false;
    let task: LoadingTask | undefined;
    async function load() {
      try {
        const modulePath = "/vendor/pdfjs/pdf.min.mjs";
        const library = await import(
          /* webpackIgnore: true */
          /* turbopackIgnore: true */
          modulePath
        ) as PdfLibrary;
        if (cancelled) return;
        library.GlobalWorkerOptions.workerSrc = "/vendor/pdfjs/pdf.worker.min.mjs";
        task = library.getDocument({
          url,
          cMapUrl: "/vendor/pdfjs/cmaps/", cMapPacked: true,
          standardFontDataUrl: "/vendor/pdfjs/standard_fonts/",
          wasmUrl: "/vendor/pdfjs/wasm/", isEvalSupported: false,
        });
        const document = await task.promise;
        if (!cancelled) setPdf(document);
      } catch {
        if (!cancelled) setError("This PDF could not be previewed. You can still download it below.");
      }
    }
    void load();
    return () => {
      cancelled = true;
      if (task) void task.destroy().catch(() => {});
    };
  }, [url]);

  useEffect(() => {
    if (!pdf) return;
    let cancelled = false;
    let task: RenderTask | undefined;
    async function renderPage() {
      try {
        const page = await pdf!.getPage(pageNumber);
        const canvas = canvasRef.current;
        if (cancelled || !canvas) return;
        const context = canvas.getContext("2d");
        if (!context) throw new Error("Canvas unavailable");
        const viewport = page.getViewport({ scale: 1.5 });
        canvas.width = Math.ceil(viewport.width);
        canvas.height = Math.ceil(viewport.height);
        task = page.render({ canvas, canvasContext: context, viewport });
        await task.promise;
        if (!cancelled) setRenderedPage(pageNumber);
      } catch {
        if (!cancelled) setError("This page could not be rendered. Download the PDF to view it.");
      }
    }
    void renderPage();
    return () => { cancelled = true; task?.cancel(); };
  }, [pdf, pageNumber]);

  const busy = renderedPage !== pageNumber;
  const navigationClass = "flex size-8 items-center justify-center rounded-lg border border-zinc-400 focus-visible:outline-2 focus-visible:outline-blue-600 disabled:cursor-not-allowed disabled:opacity-30";

  return (
    <div>
      {error ? <p role="alert" className={`py-6 text-sm ${muted}`}>{error}</p> : (
        <>
          <div className="mb-3 flex items-center justify-center gap-3">
            <button type="button" aria-label="Previous PDF page" disabled={!pdf || busy || pageNumber <= 1}
              onClick={() => setPageNumber((page) => page - 1)} className={navigationClass}>
              <ChevronLeft size={16} aria-hidden="true" />
            </button>
            <p role="status" className={`text-sm ${muted}`}>
              {pdf ? `Page ${pageNumber} of ${pdf.numPages}` : "Loading PDF…"}
            </p>
            <button type="button" aria-label="Next PDF page" disabled={!pdf || busy || pageNumber >= pdf.numPages}
              onClick={() => setPageNumber((page) => page + 1)} className={navigationClass}>
              <ChevronRight size={16} aria-hidden="true" />
            </button>
          </div>
          {busy && <p role="status" className={`mb-2 text-center text-xs ${muted}`}>Rendering preview…</p>}
          <div aria-busy={busy} className="max-h-[60dvh] overflow-y-auto rounded-lg bg-zinc-200 p-3">
            <canvas ref={canvasRef} role="img" aria-label={`${name}, page ${pageNumber}`}
              className={`mx-auto h-auto w-full max-w-[595px] bg-white shadow-sm ${busy ? "invisible" : ""}`} />
          </div>
        </>
      )}
    </div>
  );
}
