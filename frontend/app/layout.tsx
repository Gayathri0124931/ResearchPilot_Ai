import type { Metadata } from "next";
import Link from "next/link";
import type { ReactNode } from "react";
import "@fontsource-variable/literata";
import "@fontsource-variable/schibsted-grotesk";
import "./globals.css";

export const metadata: Metadata = {
  title: "ResearchPilot AI",
  description: "Research reports in which every sentence has been checked against its source.",
  authors: [{ name: "Atmakuri Sai Gayathri", url: "https://github.com/Gayathri0124931" }],
};

export default function RootLayout({ children }: { children: ReactNode }) {
  return (
    <html lang="en">
      <body>
        <header className="top">
          <Link href="/" className="brand">
            ResearchPilot AI
          </Link>
          <nav aria-label="Main">
            <Link href="/">New report</Link>
            <Link href="/benchmark">Benchmark</Link>
          </nav>
        </header>
        {children}
      </body>
    </html>
  );
}
