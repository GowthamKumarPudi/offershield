import type {
  AnalyzeResponse,
  CheckStatus,
  FlagItem,
  FlagSource,
  HealthResponse,
  RiskLevel,
} from "./types";

const DEFAULT_API_URL = "http://localhost:8000";

export const MAX_TEXT_LENGTH = 10_000;
export const MAX_FILE_BYTES = 5 * 1024 * 1024;

export function getApiBaseUrl(): string {
  const configured = process.env.NEXT_PUBLIC_API_URL ?? DEFAULT_API_URL;
  return configured.replace(/\/+$/, "");
}

function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === "object" && value !== null;
}

function isRiskLevel(value: unknown): value is RiskLevel {
  return value === "low" || value === "medium" || value === "high";
}

function isFlagSource(value: unknown): value is FlagSource {
  return value === "rule" || value === "ai" || value === "domain";
}

function isCheckStatus(value: unknown): value is CheckStatus {
  return (
    value === "ok" ||
    value === "unavailable" ||
    value === "could_not_check" ||
    value === "error"
  );
}

function isFlagItem(value: unknown): value is FlagItem {
  if (!isRecord(value)) {
    return false;
  }
  return (
    typeof value.category === "string" &&
    typeof value.evidence === "string" &&
    typeof value.reason === "string" &&
    isFlagSource(value.source)
  );
}

function isHealthResponse(value: unknown): value is HealthResponse {
  if (!isRecord(value)) {
    return false;
  }
  return value.status === "ok" && typeof value.service === "string";
}

function isAnalyzeResponse(value: unknown): value is AnalyzeResponse {
  if (!isRecord(value)) {
    return false;
  }
  if (!isRiskLevel(value.risk_level) || typeof value.score !== "number") {
    return false;
  }
  if (typeof value.summary !== "string" || !Array.isArray(value.flags)) {
    return false;
  }
  if (!value.flags.every(isFlagItem) || !Array.isArray(value.next_steps)) {
    return false;
  }
  if (!value.next_steps.every((step): step is string => typeof step === "string")) {
    return false;
  }
  if (!isRecord(value.checks)) {
    return false;
  }
  if (!isCheckStatus(value.checks.ai) || !isCheckStatus(value.checks.domain)) {
    return false;
  }
  return (
    value.extracted_text === undefined ||
    value.extracted_text === null ||
    typeof value.extracted_text === "string"
  );
}

async function readErrorMessage(response: Response): Promise<string> {
  if (response.status === 429) {
    return "Too many checks right now. Please wait a minute and try again.";
  }

  try {
    const body: unknown = await response.json();
    if (isRecord(body) && typeof body.detail === "string" && body.detail.trim()) {
      return body.detail;
    }
  } catch {
    // Fall through to generic status message when response body is not JSON.
  }

  return `Request failed (status ${response.status}). Please try again.`;
}

export async function fetchHealth(signal?: AbortSignal): Promise<HealthResponse> {
  const response = await fetch(`${getApiBaseUrl()}/health`, {
    method: "GET",
    cache: "no-store",
    signal,
  });

  if (!response.ok) {
    throw new Error(`Health check failed with status ${response.status}`);
  }

  const data: unknown = await response.json();
  if (!isHealthResponse(data)) {
    throw new Error("Health check returned an unexpected response format.");
  }
  return data;
}

async function postAnalyze(formData: FormData): Promise<AnalyzeResponse> {
  const response = await fetch(`${getApiBaseUrl()}/api/analyze`, {
    method: "POST",
    body: formData,
  });

  if (!response.ok) {
    throw new Error(await readErrorMessage(response));
  }

  const data: unknown = await response.json();
  if (!isAnalyzeResponse(data)) {
    throw new Error("The server returned an unexpected response format.");
  }
  return data;
}

export function analyzeText(text: string): Promise<AnalyzeResponse> {
  const formData = new FormData();
  formData.append("text", text);
  return postAnalyze(formData);
}

export function analyzeFile(file: File): Promise<AnalyzeResponse> {
  const formData = new FormData();
  formData.append("file", file);
  return postAnalyze(formData);
}
