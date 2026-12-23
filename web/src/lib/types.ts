export type RiskLevel = "low" | "medium" | "high";
export type FlagSource = "rule" | "ai" | "domain";
export type CheckStatus = "ok" | "unavailable" | "could_not_check" | "error";

export interface HealthResponse {
  status: "ok";
  service: string;
}

export interface FlagItem {
  category: string;
  evidence: string;
  reason: string;
  source: FlagSource;
}

export interface ChecksStatus {
  ai: CheckStatus;
  domain: CheckStatus;
}

export interface AnalyzeResponse {
  risk_level: RiskLevel;
  score: number;
  summary: string;
  flags: FlagItem[];
  next_steps: string[];
  checks: ChecksStatus;
  extracted_text: string | null;
}
