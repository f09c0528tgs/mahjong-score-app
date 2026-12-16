import { type NextRequest, NextResponse } from "next/server";
import { INPUT_COOKIE, inputAllowed, inputToken } from "@/lib/pine/input-key";

// 入力アプリ (/input) の入口。合言葉つきのリンクで開いた端末にだけ目印を置き、目印の無い端末には「ページがありません」を返す。
// (書き込みの関数の中でも、同じ目印を確かめている: app/input/actions.ts の requireInput)
export async function proxy(request: NextRequest) {
  const key = process.env.INPUT_KEY;
  if (!key) return NextResponse.next();
  const k = request.nextUrl.searchParams.get("k");
  if (k !== null) {
    const url = request.nextUrl.clone();
    url.searchParams.delete("k"); // 合言葉はアドレス欄に残さない
    if (k !== key) return new NextResponse("ページが見つかりません", { status: 404 });
    const res = NextResponse.redirect(url);
    res.cookies.set(INPUT_COOKIE, await inputToken(key), {
      httpOnly: true,
      secure: request.nextUrl.protocol === "https:",
      sameSite: "lax",
      path: "/",
      maxAge: 60 * 60 * 24 * 400, // 約1年 (ブラウザが覚えていられる一番長い期間)
    });
    return res;
  }
  if (await inputAllowed(request.cookies.get(INPUT_COOKIE)?.value)) return NextResponse.next();
  return new NextResponse("ページが見つかりません", { status: 404 });
}

export const config = {
  matcher: ["/input", "/input/:path*"],
};
