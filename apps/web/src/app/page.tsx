import { Suspense } from "react";
import { cookies } from "next/headers";

import { auth } from "../auth";
import ContextHome from "./ContextHome";
import { contextCapabilities } from "./api/_lib/backend";
import EntryGate from "./EntryGate";
import HomeClient from "./HomeClient";
import { GUEST_COOKIE, GUEST_VALUE } from "./guest";

// 홈 진입점 — 로그인 세션도, 비회원 쿠키도 없으면 선택 게이트.
export default async function Home({ searchParams }: {
  searchParams: Promise<Record<string, string | string[] | undefined>>;
}) {
  const session = await auth();
  const store = await cookies();
  const isGuest = store.get(GUEST_COOKIE)?.value === GUEST_VALUE;

  if (!session?.user?.email && !isGuest) {
    return <EntryGate />;
  }

  const params = await searchParams;
  if (params.view !== "legacy" && params.demo !== "content") {
    return <ContextHome isGuest={!session?.user?.email} capabilities={await contextCapabilities()} />;
  }

  return (
    <Suspense fallback={null}>
      <HomeClient isGuest={!session?.user?.email} />
    </Suspense>
  );
}
