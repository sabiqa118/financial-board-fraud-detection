import type { Metadata } from "next";
import Link from "next/link";
import { Geist, Geist_Mono } from "next/font/google";
import "./globals.css";

const geistSans = Geist({ variable: "--font-geist-sans", subsets: ["latin"] });
const geistMono = Geist_Mono({ variable: "--font-geist-mono", subsets: ["latin"] });

export const metadata: Metadata = {
  title: "Fraud Guard | Personal finance with fraud detection",
  description: "Personal finance dashboard that flags unusual spending with an XGBoost model.",
};

export default function RootLayout({ children }: LayoutProps<"/">) {
  return (
    <html lang="en" className={`${geistSans.variable} ${geistMono.variable} h-full antialiased`}>
      <body className="min-h-full flex flex-col">
        <header className="border-b border-line">
          <nav className="mx-auto flex max-w-6xl items-center gap-6 px-6 py-4">
            <Link href="/" className="font-semibold tracking-tight">
              <span className="text-accent">◆</span> Fraud Guard
            </Link>
            <Link href="/" className="text-sm text-muted hover:text-foreground">
              Accounts
            </Link>
            <Link href="/model" className="text-sm text-muted hover:text-foreground">
              Model evaluation
            </Link>
          </nav>
        </header>
        <main className="mx-auto w-full max-w-6xl flex-1 px-6 py-8">{children}</main>
        <footer className="border-t border-line py-4 text-center text-xs text-muted">
          Demo on simulated data (Kaggle credit card transactions). Not real customers.
        </footer>
      </body>
    </html>
  );
}