import type { Metadata } from "next";
import { Geist, Geist_Mono } from "next/font/google";
import { MotionProvider } from "@/components/MotionProvider";
import { Navbar } from "@/components/Navbar";
import "./globals.css";

const geistSans = Geist({
  variable: "--font-geist-sans",
  subsets: ["latin"],
});

const geistMono = Geist_Mono({
  variable: "--font-geist-mono",
  subsets: ["latin"],
});

export const metadata: Metadata = {
  title: "OfferShield — Fake Job Offer Checker",
  description:
    "Check job offer messages and offer letters for common scam warning signs before you pay or share personal details.",
};

export default function RootLayout({ children }: LayoutProps<"/">) {
  return (
    <html
      lang="en"
      className={`${geistSans.variable} ${geistMono.variable} h-full antialiased`}
      suppressHydrationWarning
    >
      <body className="flex min-h-full flex-col">
        <MotionProvider>
          <Navbar />
          <main className="mx-auto w-full max-w-3xl flex-1 px-4 py-8 sm:py-10">
            {children}
          </main>
          <footer className="border-t border-slate-200/80 py-6 text-center text-xs text-slate-500 dark:border-slate-800 dark:text-slate-400">
            <div className="mx-auto max-w-3xl px-4">
              OfferShield flags common scam patterns only. It never proves an offer is real —
              always confirm through the company&apos;s official website.
            </div>
          </footer>
        </MotionProvider>
      </body>
    </html>
  );
}
