"use client";

import { AlertTriangle, ShieldAlert, ShieldCheck } from "lucide-react";
import { motion } from "motion/react";
import type { RiskLevel } from "@/lib/types";

interface RiskMeterProps {
  level: RiskLevel;
  score: number;
}

const RISK_META: Record<
  RiskLevel,
  {
    label: string;
    bandText: string;
    badgeClass: string;
    barClass: string;
  }
> = {
  low: {
    label: "Low risk",
    bandText: "Score 0–29",
    badgeClass:
      "border-emerald-200 bg-emerald-50 text-emerald-800 dark:border-emerald-800 dark:bg-emerald-950/60 dark:text-emerald-300",
    barClass: "bg-emerald-600 dark:bg-emerald-500",
  },
  medium: {
    label: "Medium risk",
    bandText: "Score 30–59",
    badgeClass:
      "border-amber-200 bg-amber-50 text-amber-900 dark:border-amber-800 dark:bg-amber-950/60 dark:text-amber-300",
    barClass: "bg-amber-500 dark:bg-amber-400",
  },
  high: {
    label: "High risk",
    bandText: "Score 60–100",
    badgeClass:
      "border-red-200 bg-red-50 text-red-800 dark:border-red-800 dark:bg-red-950/60 dark:text-red-300",
    barClass: "bg-red-600 dark:bg-red-500",
  },
};

function RiskIcon({ level }: { level: RiskLevel }) {
  if (level === "high") {
    return <ShieldAlert className="h-5 w-5 shrink-0" aria-hidden="true" />;
  }
  if (level === "medium") {
    return <AlertTriangle className="h-5 w-5 shrink-0" aria-hidden="true" />;
  }
  return <ShieldCheck className="h-5 w-5 shrink-0" aria-hidden="true" />;
}

export function RiskMeter({ level, score }: RiskMeterProps) {
  const clamped = Math.max(0, Math.min(100, Math.round(score)));
  const meta = RISK_META[level];

  return (
    <div className="space-y-3">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <span
          className={`inline-flex items-center gap-2 rounded-full border px-3 py-1 text-sm font-semibold ${meta.badgeClass}`}
        >
          <RiskIcon level={level} />
          {meta.label}
        </span>

        <div className="text-right">
          <span className="text-2xl font-bold tabular-nums text-slate-900 dark:text-slate-100">
            {clamped}
          </span>
          <span className="text-sm text-slate-500 dark:text-slate-400"> / 100</span>
          <p className="text-xs text-slate-500 dark:text-slate-400">{meta.bandText}</p>
        </div>
      </div>

      <div
        role="progressbar"
        aria-label={`Risk score ${clamped} out of 100 (${meta.label})`}
        aria-valuemin={0}
        aria-valuemax={100}
        aria-valuenow={clamped}
        className="h-3 w-full overflow-hidden rounded-full bg-slate-200 dark:bg-slate-800"
      >
        <motion.div
          initial={{ width: 0 }}
          animate={{ width: `${clamped}%` }}
          transition={{ duration: 0.5, ease: "easeOut" }}
          className={`h-full rounded-full ${meta.barClass}`}
        />
      </div>

      <div className="flex justify-between text-xs text-slate-500 dark:text-slate-400">
        <span>0 Low</span>
        <span>30 Medium</span>
        <span>60 High</span>
        <span>100</span>
      </div>
    </div>
  );
}
