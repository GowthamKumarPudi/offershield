"use client";

import {
  AlertCircle,
  CheckCircle2,
  FileSearch,
  Globe,
  RotateCcw,
  Sparkles,
} from "lucide-react";
import { motion } from "motion/react";
import { buildHighlightSegments } from "@/lib/highlight";
import {
  formatCategoryLabel,
  formatCheckStatus,
  formatSourceLabel,
} from "@/lib/labels";
import type { AnalyzeResponse } from "@/lib/types";
import { RiskMeter } from "./RiskMeter";

interface ResultViewProps {
  result: AnalyzeResponse;
  sourceText: string;
  onReset: () => void;
}

export function ResultView({ result, sourceText, onReset }: ResultViewProps) {
  const displayText = result.extracted_text ?? sourceText;
  const segments = buildHighlightSegments(displayText, result.flags);

  return (
    <motion.div
      initial={{ opacity: 0, y: 12 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.3, ease: "easeOut" }}
      className="space-y-6"
    >
      <section className="space-y-4 rounded-2xl border border-slate-200 bg-white p-5 shadow-sm sm:p-6 dark:border-slate-800 dark:bg-slate-900">
        <RiskMeter level={result.risk_level} score={result.score} />

        <p className="text-sm leading-relaxed text-slate-700 sm:text-base dark:text-slate-200">
          {result.summary}
        </p>

        <div className="flex flex-wrap gap-2 pt-1">
          <span className="inline-flex items-center gap-1.5 rounded-lg border border-slate-200 bg-slate-50 px-2.5 py-1 text-xs font-medium text-slate-700 dark:border-slate-700 dark:bg-slate-800 dark:text-slate-300">
            <Sparkles className="h-3.5 w-3.5" aria-hidden="true" />
            AI check: {formatCheckStatus(result.checks.ai)}
          </span>
          <span className="inline-flex items-center gap-1.5 rounded-lg border border-slate-200 bg-slate-50 px-2.5 py-1 text-xs font-medium text-slate-700 dark:border-slate-700 dark:bg-slate-800 dark:text-slate-300">
            <Globe className="h-3.5 w-3.5" aria-hidden="true" />
            Domain check: {formatCheckStatus(result.checks.domain)}
          </span>
        </div>
      </section>

      <section className="space-y-3 rounded-2xl border border-slate-200 bg-white p-5 shadow-sm sm:p-6 dark:border-slate-800 dark:bg-slate-900">
        <h2 className="flex items-center gap-2 text-base font-semibold text-slate-900 dark:text-slate-100">
          <AlertCircle className="h-4 w-4 text-indigo-600 dark:text-indigo-400" aria-hidden="true" />
          Warning signs found ({result.flags.length})
        </h2>

        {result.flags.length === 0 ? (
          <p className="text-sm text-slate-600 dark:text-slate-300">
            No specific warning signs were triggered by our checks. Always verify job offers
            independently on the company&apos;s official website.
          </p>
        ) : (
          <ul className="space-y-3">
            {result.flags.map((flag, index) => (
              <li
                key={`${flag.category}-${index}`}
                className="space-y-1.5 rounded-xl border border-slate-200 bg-slate-50/80 p-4 dark:border-slate-800 dark:bg-slate-950/60"
              >
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <span className="text-sm font-semibold text-slate-900 dark:text-slate-100">
                    {formatCategoryLabel(flag.category)}
                  </span>
                  <span className="rounded-md border border-slate-200 bg-white px-2 py-0.5 text-xs font-medium text-slate-600 dark:border-slate-700 dark:bg-slate-900 dark:text-slate-300">
                    {formatSourceLabel(flag.source)}
                  </span>
                </div>
                <p className="text-sm text-slate-700 dark:text-slate-300">{flag.reason}</p>
                <p className="break-words rounded-md border border-amber-200 bg-amber-50/90 px-2.5 py-1.5 font-mono text-xs text-amber-950 dark:border-amber-800/80 dark:bg-amber-950/50 dark:text-amber-200">
                  &ldquo;{flag.evidence}&rdquo;
                </p>
              </li>
            ))}
          </ul>
        )}
      </section>

      {displayText.trim() && (
        <section className="space-y-3 rounded-2xl border border-slate-200 bg-white p-5 shadow-sm sm:p-6 dark:border-slate-800 dark:bg-slate-900">
          <h2 className="flex items-center gap-2 text-base font-semibold text-slate-900 dark:text-slate-100">
            <FileSearch className="h-4 w-4 text-indigo-600 dark:text-indigo-400" aria-hidden="true" />
            {result.extracted_text ? "Extracted text with highlights" : "Your message with highlights"}
          </h2>
          <div className="max-h-72 overflow-y-auto whitespace-pre-wrap break-words rounded-xl border border-slate-200 bg-slate-50 p-4 text-sm leading-relaxed text-slate-800 dark:border-slate-800 dark:bg-slate-950 dark:text-slate-200">
            {segments.map((segment, idx) =>
              segment.highlighted ? (
                <mark
                  key={idx}
                  className="rounded bg-amber-200 px-0.5 text-slate-950 dark:bg-amber-500/35 dark:text-amber-100"
                >
                  {segment.text}
                </mark>
              ) : (
                <span key={idx}>{segment.text}</span>
              ),
            )}
          </div>
        </section>
      )}

      <section className="space-y-3 rounded-2xl border border-slate-200 bg-white p-5 shadow-sm sm:p-6 dark:border-slate-800 dark:bg-slate-900">
        <h2 className="flex items-center gap-2 text-base font-semibold text-slate-900 dark:text-slate-100">
          <CheckCircle2 className="h-4 w-4 text-indigo-600 dark:text-indigo-400" aria-hidden="true" />
          Recommended next steps
        </h2>
        <ul className="list-disc space-y-2 pl-5 text-sm leading-relaxed text-slate-700 dark:text-slate-300">
          {result.next_steps.map((step, index) => (
            <li key={index}>{step}</li>
          ))}
        </ul>
      </section>

      <button
        type="button"
        onClick={onReset}
        className="inline-flex w-full items-center justify-center gap-2 rounded-xl bg-indigo-600 px-5 py-3 text-sm font-semibold text-white transition-colors hover:bg-indigo-700 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-indigo-600 sm:w-auto"
      >
        <RotateCcw className="h-4 w-4" aria-hidden="true" />
        Check another
      </button>
    </motion.div>
  );
}
