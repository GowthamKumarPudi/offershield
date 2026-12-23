import type { CheckStatus, FlagSource } from "./types";

const CATEGORY_LABELS: Record<string, string> = {
  payment: "Fee or deposit request",
  credentials: "OTP, PIN, or card request",
  remote_access: "Remote access app or APK",
  free_email: "Free email recruiter address",
  new_domain: "Newly registered domain",
  lookalike_domain: "Lookalike company domain",
  no_interview: "No interview / direct selection",
  unrealistic_pay: "Unrealistic pay promise",
  messaging_only: "WhatsApp / Telegram only",
  urgency: "Pressure to act urgently",
};

export function formatCategoryLabel(category: string): string {
  const mapped = CATEGORY_LABELS[category];
  if (mapped) {
    return mapped;
  }
  const spaced = category.replace(/[_-]+/g, " ").trim();
  if (!spaced) {
    return "Warning sign";
  }
  return spaced.charAt(0).toUpperCase() + spaced.slice(1);
}

export function formatSourceLabel(source: FlagSource): string {
  if (source === "domain") {
    return "Domain check";
  }
  if (source === "ai") {
    return "AI check";
  }
  return "Rule check";
}

export function formatCheckStatus(status: CheckStatus): string {
  if (status === "ok") {
    return "Checked";
  }
  if (status === "could_not_check") {
    return "Could not check";
  }
  if (status === "error") {
    return "Unavailable (error)";
  }
  return "Not run";
}

export const EXAMPLE_OFFER_TEXT = `Congratulations! You have been selected for a Work From Home Data Entry role at TCS with direct selection and no interview required.

Earn Rs. 5,000 per day doing simple tasks (2 hours daily).
Only 3 slots left — respond within 2 hours or your offer will expire today!

To confirm your onboarding, pay a refundable registration fee of Rs. 999 via UPI and contact HR only on Telegram (t.me/fast_tcs_jobs).
Email: tcs.hr.careers@gmail.com`;
