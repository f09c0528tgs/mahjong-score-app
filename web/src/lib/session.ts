// スタッフ用ログインの「通行証」(cookie) を作る・確かめる。
// 中身は「有効期限」だけ。改ざんできないように SESSION_SECRET で署名 (HMAC) する。
// Web Crypto だけを使うので、proxy (Cloudflare のエッジ) でも動く。
export const SESSION_COOKIE = "pine_staff";
export const SESSION_DAYS = 180; // 一度ログインすれば、その端末では約半年そのまま

const enc = new TextEncoder();

async function key() {
  const secret = process.env.SESSION_SECRET;
  if (!secret || secret.length < 32) throw new Error("SESSION_SECRET がありません (web/.env.local)");
  return crypto.subtle.importKey("raw", enc.encode(secret), { name: "HMAC", hash: "SHA-256" }, false, ["sign", "verify"]);
}

function b64url(buf: ArrayBuffer) {
  return btoa(String.fromCharCode(...new Uint8Array(buf))).replace(/\+/g, "-").replace(/\//g, "_").replace(/=+$/, "");
}

function fromB64url(s: string) {
  const bin = atob(s.replace(/-/g, "+").replace(/_/g, "/"));
  return Uint8Array.from(bin, (c) => c.charCodeAt(0));
}

export async function createSessionToken(now = Date.now()) {
  const exp = now + SESSION_DAYS * 24 * 60 * 60 * 1000;
  const body = `staff.${exp}`;
  const sig = await crypto.subtle.sign("HMAC", await key(), enc.encode(body));
  return { token: `${body}.${b64url(sig)}`, expires: new Date(exp) };
}

export async function verifySessionToken(token: string | undefined, now = Date.now()) {
  if (!token) return false;
  const parts = token.split(".");
  if (parts.length !== 3 || parts[0] !== "staff") return false;
  const exp = Number(parts[1]);
  if (!Number.isFinite(exp) || exp < now) return false;
  try {
    return await crypto.subtle.verify("HMAC", await key(), fromB64url(parts[2]), enc.encode(`${parts[0]}.${parts[1]}`));
  } catch {
    return false;
  }
}

/** パスワードを比べる (かかる時間で中身を推測されないよう、両方を署名してから比べる) */
export async function passwordMatches(input: string) {
  const expected = process.env.STAFF_PASSWORD;
  if (!expected) return false;
  const k = await key();
  const [a, b] = await Promise.all([
    crypto.subtle.sign("HMAC", k, enc.encode(input)),
    crypto.subtle.sign("HMAC", k, enc.encode(expected)),
  ]);
  const x = new Uint8Array(a), y = new Uint8Array(b);
  let diff = 0;
  for (let i = 0; i < x.length; i++) diff |= x[i] ^ y[i];
  return diff === 0;
}
