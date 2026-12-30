import type { Metadata } from "next";
import "./globals.css";
import AccountNav from "./AccountNav";

export const metadata: Metadata = {
  title: "ScamGuardian · 문맥 위험 신호 탐색",
  description: "텍스트 속 확인할 요소와 위험 신호, 신호별 근거와 검증 범위를 살펴보세요.",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html
      lang="ko"
      className="h-full antialiased"
    >
      <body className="min-h-full flex flex-col">
        <AccountNav />
        {children}
      </body>
    </html>
  );
}
