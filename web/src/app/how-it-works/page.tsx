import { Globe, Lock, ShieldCheck, Sparkles } from "lucide-react";
import Link from "next/link";

const RULES = [
  { signal: "Asks for any fee or deposit", points: 60 },
  { signal: "Asks for OTP, PIN, password, or card details", points: 60 },
  { signal: "Asks to install a remote access app or unknown APK", points: 60 },
  { signal: "Lookalike of a known company domain", points: 30 },
  { signal: "Company recruiter using a free email address", points: 25 },
  { signal: "Domain registered less than 90 days ago", points: 25 },
  { signal: "Job offered with no interview", points: 20 },
  { signal: "Unrealistic pay for simple tasks", points: 20 },
  { signal: "Contact only through Telegram or WhatsApp", points: 15 },
  { signal: "Pressure to act urgently", points: 10 },
];

export default function HowItWorksPage() {
  return (
    <div className="space-y-6">
      <header className="space-y-2">
        <h1 className="text-2xl font-bold tracking-tight text-slate-900 sm:text-3xl dark:text-slate-100">
          How OfferShield works
        </h1>
        <p className="text-sm leading-relaxed text-slate-600 sm:text-base dark:text-slate-300">
          Every check runs in memory — we do not store your messages or uploaded files.
        </p>
      </header>

      <section className="grid gap-4 sm:grid-cols-2">
        <div className="space-y-2 rounded-2xl border border-slate-200 bg-white p-5 dark:border-slate-800 dark:bg-slate-900">
          <ShieldCheck className="h-5 w-5 text-indigo-600 dark:text-indigo-400" aria-hidden="true" />
          <h2 className="text-base font-semibold text-slate-900 dark:text-slate-100">
            1. Rule checks
          </h2>
          <p className="text-sm leading-relaxed text-slate-600 dark:text-slate-300">
            Deterministic patterns check for fees, OTP requests, remote-access apps, free
            emails, no-interview hiring, unrealistic pay, messaging-only contact, and urgency.
            Common negations like &ldquo;no registration fee required&rdquo; are skipped.
          </p>
        </div>

        <div className="space-y-2 rounded-2xl border border-slate-200 bg-white p-5 dark:border-slate-800 dark:bg-slate-900">
          <Globe className="h-5 w-5 text-indigo-600 dark:text-indigo-400" aria-hidden="true" />
          <h2 className="text-base font-semibold text-slate-900 dark:text-slate-100">
            2. Domain checks
          </h2>
          <p className="text-sm leading-relaxed text-slate-600 dark:text-slate-300">
            Sender and link domains are checked for lookalikes and registration age via RDAP.
            We never open links found in your message. Failed lookups add 0 points.
          </p>
        </div>

        <div className="space-y-2 rounded-2xl border border-slate-200 bg-white p-5 dark:border-slate-800 dark:bg-slate-900">
          <Lock className="h-5 w-5 text-indigo-600 dark:text-indigo-400" aria-hidden="true" />
          <h2 className="text-base font-semibold text-slate-900 dark:text-slate-100">
            3. Privacy masking
          </h2>
          <p className="text-sm leading-relaxed text-slate-600 dark:text-slate-300">
            For pasted text, phone numbers, email usernames, Aadhaar, PAN, and bank numbers
            are masked before calling Gemini. Email domains stay visible. Uploaded files reach
            Gemini unmasked, so remove personal details first.
          </p>
        </div>

        <div className="space-y-2 rounded-2xl border border-slate-200 bg-white p-5 dark:border-slate-800 dark:bg-slate-900">
          <Sparkles className="h-5 w-5 text-indigo-600 dark:text-indigo-400" aria-hidden="true" />
          <h2 className="text-base font-semibold text-slate-900 dark:text-slate-100">
            4. Verified AI review
          </h2>
          <p className="text-sm leading-relaxed text-slate-600 dark:text-slate-300">
            Gemini returns structured warning signs with exact quotes. Any AI flag whose quote
            is not found in the text is dropped. AI points are capped at 40 and can never lower
            the rule score.
          </p>
        </div>
      </section>

      <section className="space-y-3 rounded-2xl border border-slate-200 bg-white p-5 dark:border-slate-800 dark:bg-slate-900">
        <h2 className="text-base font-semibold text-slate-900 dark:text-slate-100">
          Starting scoring weights
        </h2>
        <div className="overflow-x-auto">
          <table className="w-full text-left text-sm">
            <thead>
              <tr className="border-b border-slate-200 text-xs uppercase tracking-wide text-slate-500 dark:border-slate-800 dark:text-slate-400">
                <th className="py-2 pr-4 font-medium">Signal</th>
                <th className="py-2 text-right font-medium">Points</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100 dark:divide-slate-800/80">
              {RULES.map((rule) => (
                <tr key={rule.signal}>
                  <td className="py-2 pr-4 text-slate-700 dark:text-slate-300">{rule.signal}</td>
                  <td className="py-2 text-right font-semibold tabular-nums text-slate-900 dark:text-slate-100">
                    {rule.points}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        <p className="text-xs text-slate-500 dark:text-slate-400">
          Bands: 0–29 Low risk, 30–59 Medium risk, 60–100 High risk. Each issue is counted once,
          capped at 100.
        </p>
      </section>

      <section className="space-y-2 rounded-2xl border border-amber-200 bg-amber-50 p-5 text-sm leading-relaxed text-amber-950 dark:border-amber-900 dark:bg-amber-950/40 dark:text-amber-200">
        <h2 className="font-semibold">Important limits</h2>
        <ul className="list-disc space-y-1 pl-5">
          <li>A Low risk result does not prove an offer is real. Scammers constantly change wording.</li>
          <li>Rule checks may occasionally flag unusual but real offers (for example, startups using Gmail).</li>
          <li>If AI or RDAP lookups fail, the app shows that those checks did not run.</li>
          <li>If you have already paid a scammer or shared banking details, call 1930 or report at cybercrime.gov.in.</li>
        </ul>
      </section>

      <div>
        <Link
          href="/"
          className="inline-flex items-center justify-center rounded-xl bg-indigo-600 px-5 py-2.5 text-sm font-semibold text-white transition-colors hover:bg-indigo-700 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-indigo-600"
        >
          Check an offer
        </Link>
      </div>
    </div>
  );
}
