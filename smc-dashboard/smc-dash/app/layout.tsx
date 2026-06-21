import type { Metadata } from "next";
import { Inter, JetBrains_Mono, Space_Grotesk } from "next/font/google";
import "./globals.css";
import Header from "@/components/Header";
import Navigation from "@/components/Navigation";

const inter = Inter({ subsets: ["latin"], variable: "--font-sans" });
const jetbrains = JetBrains_Mono({ subsets: ["latin"], variable: "--font-mono" });
const spaceGrotesk = Space_Grotesk({ subsets: ["latin"], variable: "--font-display" });

export const metadata: Metadata = {
  title: "SMC Equity Trading System",
  description: "Smart Money Concepts · NSE Cash Segment",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en" suppressHydrationWarning>
      <body className={`${inter.variable} ${jetbrains.variable} ${spaceGrotesk.variable} antialiased`}>
        {/* Background layers */}
        <div className="grid-overlay" aria-hidden="true" />
        <div className="particles-container" aria-hidden="true">
          {[1, 2, 3, 4, 5, 6, 7, 8].map(i => (
            <span key={i} className={`particle particle-${i}`} />
          ))}
        </div>

        {/* App shell */}
        <div className="relative z-10 min-h-screen flex flex-col">
          <Header />
          <Navigation />
          <main className="flex-1 container mx-auto max-w-7xl px-4 py-8 lg:px-6 anim-stagger-3">
            {children}
          </main>
          <footer className="border-t border-white/10 py-6 bg-slate-950/80 transition-all duration-500">
            <div className="container mx-auto px-4 flex flex-col gap-3 md:flex-row md:justify-between md:items-center text-sm text-slate-400">
              <div>
                <div className="font-display font-semibold text-slate-100">SMC EQUITY</div>
                <div>Smart Money Concepts · Institutional Trading Framework</div>
              </div>
              <div className="text-right">
                <div>Version 2.4.0</div>
              </div>
            </div>
          </footer>
        </div>
      </body>
    </html>
  );
}
