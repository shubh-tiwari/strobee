import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "Strobdash — The Pulse of Your Brand",
  description: "AI growth co-pilot for Indian D2C brands — powered by Strobee AI",
};

export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html lang="en" className="h-full">
      <body className="h-full">{children}</body>
    </html>
  );
}
