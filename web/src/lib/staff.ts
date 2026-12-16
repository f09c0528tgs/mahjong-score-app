import "server-only";
import { cache } from "react";
import { cookies } from "next/headers";
import { io } from "next/cache";
import { redirect } from "next/navigation";
import { SESSION_COOKIE, verifySessionToken } from "./session";

// スタッフかどうかの確認。proxy でも確かめているが、書き込みの直前にも必ずこれを呼ぶ
// (Next.js の説明書でも、proxy だけに頼らないようにと書かれている)。
export const isStaff = cache(async () => {
  const token = (await cookies()).get(SESSION_COOKIE)?.value;
  await io(); // 有効期限を今の時刻で確かめるので、毎回その場で判断する
  return verifySessionToken(token);
});

export async function requireStaff(next = "/staff") {
  if (!(await isStaff())) redirect(`/login?next=${encodeURIComponent(next)}`);
}
