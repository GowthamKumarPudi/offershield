"use client";

import {
  AlertCircle,
  ClipboardPaste,
  Info,
  Loader2,
  Sparkles,
  Upload,
} from "lucide-react";
import { motion } from "motion/react";
import { useRef, useState, type ChangeEvent, type FormEvent } from "react";
import {
  MAX_FILE_BYTES,
  MAX_TEXT_LENGTH,
  analyzeFile,
  analyzeText,
} from "@/lib/api";
import { EXAMPLE_OFFER_TEXT } from "@/lib/labels";
import type { AnalyzeResponse } from "@/lib/types";
import { ResultView } from "./ResultView";

type InputTab = "text" | "file";

const ALLOWED_EXTENSIONS = [".png", ".jpg", ".jpeg", ".pdf"];

function hasSupportedExtension(fileName: string): boolean {
  const lower = fileName.toLowerCase();
  return ALLOWED_EXTENSIONS.some((ext) => lower.endsWith(ext));
}

export function OfferChecker() {
  const [activeTab, setActiveTab] = useState<InputTab>("text");
  const [text, setText] = useState("");
  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [result, setResult] = useState<AnalyzeResponse | null>(null);
  const [submittedText, setSubmittedText] = useState("");
  const fileInputRef = useRef<HTMLInputElement>(null);

  function handleTabChange(tab: InputTab) {
    setActiveTab(tab);
    setError(null);
  }

  function handleTryExample() {
    setActiveTab("text");
    setText(EXAMPLE_OFFER_TEXT);
    setError(null);
  }

  function handleFileChange(event: ChangeEvent<HTMLInputElement>) {
    setError(null);
    const file = event.target.files?.[0] ?? null;
    if (!file) {
      setSelectedFile(null);
      return;
    }
    if (!hasSupportedExtension(file.name)) {
      setSelectedFile(null);
      setError("Unsupported file type. Please choose a PNG, JPG, or PDF file.");
      return;
    }
    if (file.size > MAX_FILE_BYTES) {
      setSelectedFile(null);
      setError("File is too large. Maximum allowed size is 5 MB.");
      return;
    }
    setSelectedFile(file);
  }

  function handleReset() {
    setResult(null);
    setError(null);
    setSubmittedText("");
    setSelectedFile(null);
    if (fileInputRef.current) {
      fileInputRef.current.value = "";
    }
  }

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError(null);

    if (activeTab === "text") {
      const trimmed = text.trim();
      if (!trimmed) {
        setError("Please paste a job offer message or email before checking.");
        return;
      }
      if (trimmed.length > MAX_TEXT_LENGTH) {
        setError(`Text is too long. Maximum length is ${MAX_TEXT_LENGTH.toLocaleString()} characters.`);
        return;
      }

      setIsLoading(true);
      try {
        const data = await analyzeText(trimmed);
        setSubmittedText(trimmed);
        setResult(data);
      } catch (err: unknown) {
        const message =
          err instanceof Error
            ? err.message
            : "Could not reach the OfferShield API. Please try again.";
        setError(message);
      } finally {
        setIsLoading(false);
      }
      return;
    }

    if (!selectedFile) {
      setError("Please choose a PNG, JPG, or PDF offer letter to upload.");
      return;
    }

    setIsLoading(true);
    try {
      const data = await analyzeFile(selectedFile);
      setSubmittedText("");
      setResult(data);
    } catch (err: unknown) {
      const message =
        err instanceof Error
          ? err.message
          : "Could not analyze the uploaded file. Please try again.";
      setError(message);
    } finally {
      setIsLoading(false);
    }
  }

  if (result) {
    return (
      <ResultView
        result={result}
        sourceText={submittedText}
        onReset={handleReset}
      />
    );
  }

  return (
    <motion.form
      onSubmit={handleSubmit}
      initial={{ opacity: 0, y: 10 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.25, ease: "easeOut" }}
      className="space-y-5 rounded-2xl border border-slate-200 bg-white p-5 shadow-sm sm:p-6 dark:border-slate-800 dark:bg-slate-900"
      noValidate
    >
      <div
        role="tablist"
        aria-label="Input method"
        className="grid grid-cols-2 gap-1 rounded-xl bg-slate-100 p-1 dark:bg-slate-800"
      >
        <button
          id="tab-text"
          type="button"
          role="tab"
          aria-selected={activeTab === "text"}
          aria-controls="panel-text"
          onClick={() => handleTabChange("text")}
          className={`flex items-center justify-center gap-2 rounded-lg px-3 py-2 text-sm font-medium transition-colors focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-indigo-600 ${
            activeTab === "text"
              ? "bg-white text-slate-900 shadow-xs dark:bg-slate-950 dark:text-slate-100"
              : "text-slate-600 hover:text-slate-900 dark:text-slate-300 dark:hover:text-slate-100"
          }`}
        >
          <ClipboardPaste className="h-4 w-4 shrink-0" aria-hidden="true" />
          <span>Paste text</span>
        </button>

        <button
          id="tab-file"
          type="button"
          role="tab"
          aria-selected={activeTab === "file"}
          aria-controls="panel-file"
          onClick={() => handleTabChange("file")}
          className={`flex items-center justify-center gap-2 rounded-lg px-3 py-2 text-sm font-medium transition-colors focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-indigo-600 ${
            activeTab === "file"
              ? "bg-white text-slate-900 shadow-xs dark:bg-slate-950 dark:text-slate-100"
              : "text-slate-600 hover:text-slate-900 dark:text-slate-300 dark:hover:text-slate-100"
          }`}
        >
          <Upload className="h-4 w-4 shrink-0" aria-hidden="true" />
          <span>Upload file</span>
        </button>
      </div>

      {activeTab === "text" ? (
        <div id="panel-text" role="tabpanel" aria-labelledby="tab-text" className="space-y-2">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <label
              htmlFor="offer-text"
              className="text-sm font-medium text-slate-800 dark:text-slate-200"
            >
              Job offer message or email
            </label>
            <button
              type="button"
              onClick={handleTryExample}
              className="inline-flex items-center gap-1.5 rounded-md text-xs font-semibold text-indigo-600 hover:text-indigo-700 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-indigo-600 dark:text-indigo-400 dark:hover:text-indigo-300"
            >
              <Sparkles className="h-3.5 w-3.5" aria-hidden="true" />
              Try an example
            </button>
          </div>
          <textarea
            id="offer-text"
            value={text}
            onChange={(event) => {
              setText(event.target.value);
              if (error) {
                setError(null);
              }
            }}
            rows={7}
            maxLength={MAX_TEXT_LENGTH}
            placeholder="Paste the WhatsApp message, Telegram note, or email offer letter here..."
            className="w-full resize-y rounded-xl border border-slate-300 bg-white px-3.5 py-3 text-sm leading-relaxed text-slate-900 placeholder:text-slate-400 focus:border-indigo-500 focus:outline-none focus:ring-2 focus:ring-indigo-500/20 dark:border-slate-700 dark:bg-slate-950 dark:text-slate-100 dark:placeholder:text-slate-500"
          />
          <p className="text-right text-xs text-slate-500 tabular-nums dark:text-slate-400">
            {text.length.toLocaleString()} / {MAX_TEXT_LENGTH.toLocaleString()}
          </p>
        </div>
      ) : (
        <div id="panel-file" role="tabpanel" aria-labelledby="tab-file" className="space-y-3">
          <label
            htmlFor="offer-file"
            className="block text-sm font-medium text-slate-800 dark:text-slate-200"
          >
            Upload offer letter (PNG, JPG, or PDF — max 5 MB)
          </label>
          <input
            ref={fileInputRef}
            id="offer-file"
            type="file"
            accept=".png,.jpg,.jpeg,.pdf,image/png,image/jpeg,application/pdf"
            onChange={handleFileChange}
            className="block w-full cursor-pointer rounded-xl border border-dashed border-slate-300 bg-slate-50 px-3 py-6 text-sm text-slate-700 file:mr-3 file:cursor-pointer file:rounded-lg file:border-0 file:bg-indigo-600 file:px-3.5 file:py-2 file:text-sm file:font-medium file:text-white hover:border-indigo-400 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-indigo-600 dark:border-slate-700 dark:bg-slate-950 dark:text-slate-300 dark:hover:border-indigo-500"
          />
          {selectedFile && (
            <p className="text-xs font-medium text-slate-700 dark:text-slate-300">
              Selected: {selectedFile.name} ({Math.max(1, Math.round(selectedFile.size / 1024))} KB)
            </p>
          )}
        </div>
      )}

      <div className="flex items-start gap-2.5 rounded-xl border border-slate-200 bg-slate-50 p-3 text-xs leading-relaxed text-slate-600 dark:border-slate-800 dark:bg-slate-950/70 dark:text-slate-300">
        <Info className="mt-0.5 h-4 w-4 shrink-0 text-indigo-600 dark:text-indigo-400" aria-hidden="true" />
        <p>
          {activeTab === "file" && (
            <strong className="font-semibold text-slate-900 dark:text-slate-100">
              Uploaded files reach Gemini unmasked.{" "}
            </strong>
          )}
          Your content is sent to Google&apos;s Gemini API. On the free tier Google may use it
          to improve its products. Remove personal details first.
        </p>
      </div>

      {error && (
        <div
          role="alert"
          className="flex items-start gap-2 rounded-xl border border-red-200 bg-red-50 p-3 text-sm text-red-800 dark:border-red-900 dark:bg-red-950/60 dark:text-red-300"
        >
          <AlertCircle className="mt-0.5 h-4 w-4 shrink-0" aria-hidden="true" />
          <span>{error}</span>
        </div>
      )}

      <button
        type="submit"
        disabled={isLoading}
        className="inline-flex w-full items-center justify-center gap-2 rounded-xl bg-indigo-600 px-5 py-3 text-sm font-semibold text-white transition-colors hover:bg-indigo-700 disabled:cursor-not-allowed disabled:opacity-60 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-indigo-600"
      >
        {isLoading ? (
          <>
            <Loader2 className="h-4 w-4 animate-spin" aria-hidden="true" />
            Checking offer...
          </>
        ) : (
          "Check offer"
        )}
      </button>
    </motion.form>
  );
}
