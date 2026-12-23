import { OfferChecker } from "@/components/OfferChecker";

export default function HomePage() {
  return (
    <div className="space-y-6">
      <header className="space-y-2">
        <h1 className="text-2xl font-bold tracking-tight text-slate-900 sm:text-3xl dark:text-slate-100">
          Spot fake job offers before you pay or reply
        </h1>
        <p className="text-sm leading-relaxed text-slate-600 sm:text-base dark:text-slate-300">
          Paste a WhatsApp message, email, or upload an offer letter to see common scam
          warning signs, exact highlighted phrases, and safe next steps.
        </p>
      </header>

      <OfferChecker />
    </div>
  );
}
