import type { Metadata } from "next";

export const metadata: Metadata = {
  title: "KnapResume",
  description: "One-page, ATS-safe, job-tailored resume from stored facts",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  );
}
