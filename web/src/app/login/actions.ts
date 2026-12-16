"use server";

import { cookies } from "next/headers";
import { redirect } from "next/navigation";
import { createSessionToken, passwordMatches, SESSION_COOKIE } from "@/lib/session";

export type LoginState = { error?: string } | undefined;

// ログイン先は自分のサイトの中 (/ で始まる) だけにする
function safeNext(v: FormDataEntryValue | null) {
  const s = typeof v === "string" ? v : "";
  return s.startsWith("/") && !s.startsWith("//") ? s : "/staff";
}

export async function login(_prev: LoginState, form: FormData): Promise<LoginState> {
  if (!process.env.STAFF_PASSWORD) {
    return { error: "スタッフ用のパスワードがまだ決まっていません (web/.env.local の STAFF_PASSWORD)" };
  }
  const password = String(form.get("password") ?? "");
  if (!(await passwordMatches(password))) {
    await new Promise((r) => setTimeout(r, 800)); // 何度も試されにくくする
    return { error: "パスワードがちがいます" };
  }
  const { token, expires } = await createSessionToken();
  (await cookies()).set(SESSION_COOKIE, token, {
    httpOnly: true,
    secure: process.env.NODE_ENV === "production",
    sameSite: "lax",
    path: "/",
    expires,
  });
  redirect(safeNext(form.get("next")));
}

export async function logout() {
  (await cookies()).delete(SESSION_COOKIE);
  redirect("/");
}
