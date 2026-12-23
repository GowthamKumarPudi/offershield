"""Evaluation runner for OfferShield rules-only and optional rules + AI modes."""

import argparse
import csv
from dataclasses import dataclass
from pathlib import Path
import random
import sys

ROOT = Path(__file__).resolve().parent.parent
API_DIR = ROOT / "api"
sys.path.insert(0, str(API_DIR))

from app.domain import find_lookalike_match, extract_domains  # noqa: E402
from app.llm import analyze_with_gemini, get_gemini_api_key  # noqa: E402
from app.redact import redact_pii  # noqa: E402
from app.rules import run_rules  # noqa: E402
from app.schemas import ChecksStatus, RuleMatch  # noqa: E402
from app.scoring import score_findings  # noqa: E402

DATASET_PATH = Path(__file__).resolve().parent / "dataset.csv"
HOLDOUT_RATIO = 0.30
SPLIT_SEED = 42


@dataclass
class Sample:
    text: str
    label: str
    source: str


@dataclass
class Metrics:
    tp: int
    fp: int
    tn: int
    fn: int

    @property
    def recall(self) -> float:
        denom = self.tp + self.fn
        return self.tp / denom if denom else 0.0

    @property
    def precision(self) -> float:
        denom = self.tp + self.fp
        return self.tp / denom if denom else 0.0

    @property
    def fpr(self) -> float:
        denom = self.fp + self.tn
        return self.fp / denom if denom else 0.0


def load_dataset(path: Path) -> list[Sample]:
    samples: list[Sample] = []
    with path.open("r", encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle)
        for row in reader:
            samples.append(
                Sample(
                    text=row["text"],
                    label=row["label"].strip().lower(),
                    source=row["source"].strip(),
                )
            )
    return samples


def stratified_split(samples: list[Sample]) -> tuple[list[Sample], list[Sample]]:
    rng = random.Random(SPLIT_SEED)
    by_label: dict[str, list[Sample]] = {"scam": [], "genuine": []}
    for sample in samples:
        by_label.setdefault(sample.label, []).append(sample)

    train: list[Sample] = []
    holdout: list[Sample] = []
    for label in sorted(by_label):
        items = list(by_label[label])
        rng.shuffle(items)
        holdout_count = round(len(items) * HOLDOUT_RATIO)
        holdout.extend(items[:holdout_count])
        train.extend(items[holdout_count:])
    return train, holdout


def offline_lookalike_matches(text: str) -> list[RuleMatch]:
    matches: list[RuleMatch] = []
    for dom in extract_domains(text):
        official = find_lookalike_match(dom)
        if official is not None:
            matches.append(
                RuleMatch(
                    category="lookalike_domain",
                    points=30,
                    evidence=dom,
                    reason=f"Resembles official domain '{official}'.",
                    source="domain",
                )
            )
    return matches


def predict(sample: Sample, *, use_ai: bool, threshold: int) -> tuple[bool, int]:
    matches = run_rules(sample.text) + offline_lookalike_matches(sample.text)
    if use_ai:
        redacted = redact_pii(sample.text)
        ai_flags, ai_status = analyze_with_gemini(redacted, original_text=sample.text)
        checks = ChecksStatus(ai=ai_status, domain="unavailable")
    else:
        ai_flags = []
        checks = ChecksStatus(ai="unavailable", domain="unavailable")

    result = score_findings(rule_matches=matches, ai_flags=ai_flags, checks=checks)
    return result.score >= threshold, result.score


def evaluate(samples: list[Sample], *, use_ai: bool, threshold: int) -> tuple[Metrics, list[tuple[Sample, int]]]:
    tp = fp = tn = fn = 0
    errors: list[tuple[Sample, int]] = []
    for sample in samples:
        pred_scam, score = predict(sample, use_ai=use_ai, threshold=threshold)
        is_scam = sample.label == "scam"
        if is_scam and pred_scam:
            tp += 1
        elif is_scam and not pred_scam:
            fn += 1
            errors.append((sample, score))
        elif not is_scam and pred_scam:
            fp += 1
            errors.append((sample, score))
        else:
            tn += 1
    return Metrics(tp=tp, fp=fp, tn=tn, fn=fn), errors


def print_report(title: str, metrics: Metrics) -> None:
    print(f"\n=== {title} ===")
    print(f"Confusion matrix: TP={metrics.tp}  FN={metrics.fn}  FP={metrics.fp}  TN={metrics.tn}")
    print(f"Recall (scams caught):     {metrics.recall * 100:.1f}%")
    print(f"Precision:                 {metrics.precision * 100:.1f}%")
    print(f"False positive rate (FPR): {metrics.fpr * 100:.1f}%")


def main() -> None:
    parser = argparse.ArgumentParser(description="Evaluate OfferShield detection rules.")
    parser.add_argument("--with-ai", action="store_true", help="Also evaluate rules + Gemini AI.")
    parser.add_argument("--threshold", type=int, default=30, help="Score threshold to classify as scam.")
    parser.add_argument("--show-errors", action="store_true", help="Print misclassified train samples.")
    args = parser.parse_args()

    samples = load_dataset(DATASET_PATH)
    train, holdout = stratified_split(samples)
    print(
        f"Loaded {len(samples)} samples "
        f"(train={len(train)}, holdout={len(holdout)}, seed={SPLIT_SEED}, threshold={args.threshold})."
    )
    print("Dataset note: all rows in eval/dataset.csv are synthetic templates (no real PII).")

    train_metrics, train_errors = evaluate(train, use_ai=False, threshold=args.threshold)
    print_report("Rules + offline lookalike (70% train)", train_metrics)

    holdout_metrics, _ = evaluate(holdout, use_ai=False, threshold=args.threshold)
    print_report("Rules + offline lookalike (30% holdout)", holdout_metrics)

    if args.show_errors and train_errors:
        print("\n--- Train misclassifications ---")
        for sample, score in train_errors:
            print(f"[{sample.label} -> score {score}] {sample.text}")

    if args.with_ai:
        api_key = get_gemini_api_key()
        if not api_key or api_key == "your_gemini_api_key_here":
            print("\nAI evaluation skipped: GEMINI_API_KEY is not configured.")
        else:
            ai_train, _ = evaluate(train, use_ai=True, threshold=args.threshold)
            print_report("Rules + AI (70% train)", ai_train)
            ai_holdout, _ = evaluate(holdout, use_ai=True, threshold=args.threshold)
            print_report("Rules + AI (30% holdout)", ai_holdout)


if __name__ == "__main__":
    main()
