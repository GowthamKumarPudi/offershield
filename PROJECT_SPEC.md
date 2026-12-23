# OfferShield: Fake Job Offer Checker

(OfferShield is a working name. Check it is free before publishing.)

## 1. Goal
Freshers receive job scams that ask for money or personal details. A user pastes a message or uploads an offer letter and gets a risk level, the evidence and the next steps.

**Users:** students and freshers in India, mostly on phones.
**Not in scope (v1):** login, saved history, payments, browser extension, training a custom model.

## 2. Stack
| Layer | Choice |
|---|---|
| Frontend | Next.js 16 (App Router, latest patched 16.5.x), TypeScript, Tailwind CSS v4, shadcn/ui, Motion |
| Backend | Python 3.12+, FastAPI, Pydantic v2 |
| AI | Gemini API via `google-genai`, model `gemini-3.8-flash` (set by `GEMINI_MODEL`) |
| Files | Gemini reads PNG, JPG and PDF directly |
| Domain checks | `tldextract`, `httpx`, RDAP (`https://rdap.org/domain/{domain}`) |
| Limits | `slowapi` |
| Tests | pytest, Playwright |
| Hosting | Vercel (frontend), Render (backend) |

No database in v1.

## 3. Folders
```
offershield/
  AGENTS.md
  PROJECT_SPEC.md
  web/            # Next.js app
  api/
    app/
      main.py
      schemas.py
      rules.py    # rule engine
      domain.py   # sender and link checks
      redact.py   # mask personal data
      llm.py      # Gemini calls
      scoring.py
    tests/
  eval/
    dataset.csv   # text,label,source
    run_eval.py
```

## 4. Analysis pipeline
1. **Validate.** Text up to 10,000 characters, or one PNG/JPG/PDF up to 5 MB. Check the real file type, not just the extension.
2. **Extract.** For files, Gemini returns the plain text.
3. **Rules.** Run on the original text, in memory.
4. **Domain checks.** Sender email and link domains only.
5. **Redact.** Mask phone numbers, emails, Aadhaar, PAN and bank numbers before the AI analysis call. Keep email domains.
6. **AI analysis.** Structured JSON output matching a Pydantic schema. Each flag has `category`, `evidence` (exact quote), `reason`, `severity`.
7. **Verify.** Drop any AI flag whose evidence is not found in the text.
8. **Score** and respond.

If Gemini fails, return the rules-only result and say the AI check did not run. If file text cannot be read, show an error, never a Low result.

## 5. Rules and scoring (starting values, tune with evaluation)
| Signal | Points |
|---|---|
| Asks for any fee or deposit | 60 |
| Asks for OTP, PIN, password or card details | 60 |
| Asks to install a remote access app or unknown APK | 60 |
| Company recruiter using a free email address | 25 |
| Domain registered less than 90 days ago | 25 |
| Lookalike of a known company domain | 30 |
| Job offered with no interview | 20 |
| Unrealistic pay for simple tasks | 20 |
| Contact only through Telegram or WhatsApp | 15 |
| Pressure to act urgently | 10 |

- Score = sum of rule points + AI points (low 5, medium 10, high 20; AI total capped at 40), maximum 100.
- Count each issue once, even if both rules and AI find it.
- 0–29 Low, 30–59 Medium, 60+ High. AI can raise the score, never lower it.
- "No registration fee required" must not trigger the fee rule. Handle negation and test it.
- A failed or missing domain lookup adds 0 points and is shown as "could not check".

## 6. API
`POST /api/analyze` (multipart: `text` or `file`)

```json
{
  "risk_level": "high",
  "score": 85,
  "summary": "string",
  "flags": [{"category": "payment", "evidence": "string", "reason": "string", "source": "rule"}],
  "next_steps": ["string"],
  "checks": {"ai": "ok", "domain": "unavailable"}
}
```
`GET /health` returns status.

Allow CORS only from the frontend URL. Limit each IP to 10 requests a minute. Return clear errors for bad input and quota limits.

## 7. Screens and design
- **Home:** headline, one input box with tabs (Paste text / Upload file), a "Try an example" button, a privacy note.
- **Result:** risk meter, flag cards, highlighted phrases in the original text, next steps, "Check another".
- **How it works:** the checks and their limits.
- Mobile first, light and dark mode, clean cards, one accent colour, gentle motion that respects reduced-motion settings.
- Risk is shown with words and icons, not colour alone. Keyboard accessible.
- States for loading, error and empty input.

**Low risk wording:** "No major warning signs found. This does not prove the offer is real. Confirm it on the company's official website."

**High risk next steps:** do not pay or share OTPs; verify through the official company site; if money was lost, call 1930 or report at cybercrime.gov.in.

## 8. Privacy
Show before submission: "Your content is sent to Google's Gemini API. On the free tier Google may use it to improve its products. Remove personal details first." Uploaded files reach Gemini unmasked, so say this on the upload tab. Use paid API access before handling real users' documents.

## 9. Evaluation
- At least 100 samples, about half scam and half genuine, personal data removed, source noted.
- Keep 30% aside and never tune rules on it.
- Report recall (scams caught), precision, false positive rate and a confusion matrix, for rules only and rules + AI.
- Targets: recall 90%+, false positive rate under 10%. These are goals, not results.

## 10. Build phases
1. **Setup:** folders, both apps running, `.env.example`. Done when the frontend can call `/health`.
2. **Rules:** rule engine, scoring, tests. Done when positive and negation cases pass.
3. **AI:** redaction, Gemini call, evidence check, fallback. Done when it works with the key removed.
4. **UI:** all screens and states. Done when usable on a 360 px screen.
5. **Files and domains:** upload and domain checks, with size and type tests.
6. **Evaluate:** run the script, tune on the 70% only, record results.
7. **Ship:** deploy, README with screenshots, limits and measured results.
