import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "Belge Analiz ve Soru-Cevap Sistemi",
  description: "FastAPI + LangChain + Qdrant + Next.js tabanlı belge analiz platformu",
};

export default function RootLayout({ children }: Readonly<{ children: React.ReactNode }>) {
  return (
    <html lang="tr">
      <body>{children}</body>
    </html>
  );
}
