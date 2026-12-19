import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "GTA VI NativeDB",
  description:
    "Clean, searchable native database for GTA VI (Xbox Series 1.0.2.1), licensed under CC BY 4.0.",
};

export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  );
}
