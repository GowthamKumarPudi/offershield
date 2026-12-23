# OfferShield — Fake Job Offer Checker

OfferShield helps students and freshers spot common job scam warning signs before paying money or sharing personal details. Paste a message/email or upload an offer letter (PNG, JPG, or PDF) to get a risk score, exact highlighted evidence, and safe next steps.

> **Safety note:** OfferShield flags common scam patterns only. It never labels an offer "genuine", "verified", or "100% safe". A Low risk result does not prove an offer is real — always confirm on the company's official website.

## Project structure

```text
offershield/
  AGENTS.md           # Project rules
  PROJECT_SPEC.md     # Full specification
  web/                # Next.js 16.5.3 (App Router, TypeScript strict, Tailwind v4, Motion)
  api/                # FastAPI backend (Python 3.12+, Pydantic v2)
    app/
      main.py         # Routes, CORS, rate limit (10/min/IP)
      schemas.py      # Pydantic request/response models
      rules.py        # Deterministic rule engine + negation handling
      domain.py       # Lookalike detection + RDAP domain age check
      redact.py       # PII masking (keeps email domains)
      llm.py          # Gemini API extraction + verified analysis + fallback
      files.py        # 5 MB limit + magic-byte validation
      scoring.py      # Deduplication, caps, bands, safe wording
    tests/            # pytest suite (39 tests)
  eval/
    dataset.csv       # 100 synthetic samples (50 scam, 50 genuine, no PII)
    run_eval.py       # Stratified 70/30 evaluation runner
```

## Quick start (local)

### 1. Backend (`api/`)

```bash
cd api
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
cp .env.example .env   # add your GEMINI_API_KEY (optional for rules-only text checks)
.venv/bin/uvicorn app.main:app --reload --port 8000
```

- Health check: `GET http://localhost:8000/health`
- Analyze endpoint: `POST http://localhost:8000/api/analyze` (multipart `text` or `file`)
- Without `GEMINI_API_KEY`, text analysis falls back cleanly to rules + domain checks and sets `checks.ai` to `"unavailable"`. Uploaded files require `GEMINI_API_KEY` for text extraction.

### 2. Frontend (`web/`)

```bash
cd web
npm install
cp .env.example .env.local
npm run dev
```

Open `http://localhost:3000`.

## Screenshots

| Home (desktop) | Result (high risk) | Mobile (360 px, dark) |
|---|---|---|
| ![OfferShield desktop home](docs/screenshots/home-desktop.png) | ![OfferShield high risk result](docs/screenshots/result-high-risk.png) | ![OfferShield 360px dark mode](docs/screenshots/home-dark-360.png) |

## Running tests and checks

```bash
# Backend unit & API tests
cd api && .venv/bin/pytest -v

# Frontend typecheck, lint, and production build
cd web && npx tsc --noEmit && npm run lint && npm run build

# End-to-end Playwright tests (with both servers running locally)
cd web && npm run test:e2e

# Evaluation (add --with-ai if GEMINI_API_KEY is set)
python3 eval/run_eval.py
```

## Evaluation results (measured)

Dataset: `eval/dataset.csv` — **100 synthetic templates** (50 scam, 50 genuine, no real PII), stratified **70% train / 30% holdout** (`seed=42`), classification threshold `score >= 30` (Medium or High risk). Rules were tuned only on the 70% train split (fixing `send feedback` matching `send fee` and `fixed pay Rs.` matching fee payment, plus train-evidenced regex gaps).

| Mode | Split | TP | FN | FP | TN | Recall | Precision | FPR |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Rules + offline lookalike | 70% train | 24 | 11 | 0 | 35 | 68.6% | 100.0% | 0.0% |
| Rules + offline lookalike | 30% holdout | 11 | 4 | 1 | 14 | 73.3% | 91.7% | 6.7% |
| Rules + Gemini AI | — | — | — | — | — | Not run | Not run | Not run |

*Notes:*
- Target goals in `PROJECT_SPEC.md` are 90%+ recall and under 10% FPR. Rules-only meets the FPR target (`6.7%` holdout) but misses single-signal messages (`free_email` = 25, `messaging_only` = 15, `unrealistic_pay` = 20, `urgency` = 10) that fall below `30` without a second signal, RDAP domain age, or AI analysis.
- Gemini AI evaluation was **not run** because no `GEMINI_API_KEY` is configured in this environment.
- Synthetic templates do not represent full real-world scam diversity; evaluate on a real, anonymized dataset before quoting production accuracy.

## Privacy & limits

- Messages and uploaded files are processed in memory and never stored or logged.
- For pasted text, phone numbers, email local-parts, Aadhaar, PAN, and bank numbers are masked before sending to Gemini (email domains remain visible).
- **Uploaded files reach Gemini unmasked.** Remove personal details first. On the Gemini API free tier, Google may use submitted content to improve its products; use paid API access before handling real users' documents.
- Links in user content are never opened. Domain age checks query `https://rdap.org/domain/{domain}` only; failed lookups add 0 points and show "Could not check".

## Deployment checklist (not deployed yet)

- **Backend (Render):** Use the included [render.yaml](render.yaml) blueprint (`rootDir: api`, `uvicorn app.main:app --host 0.0.0.0 --port $PORT`, health check `/health`). Set `FRONTEND_URL` to your Vercel URL, `GEMINI_MODEL=gemini-3.8-flash`, and a paid `GEMINI_API_KEY`.
- **Frontend (Vercel):** Deploy `web/` on Vercel with `NEXT_PUBLIC_API_URL` set to your Render backend URL.
