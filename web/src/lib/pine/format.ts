// 数を小数 d 桁の文字にする。Streamlit 版 (Python の f"{x:.1f}") と同じ丸め方にする:
// ちょうど真ん中 (19.25 → 小数1桁) は偶数の側 (19.2) に丸める。JavaScript の toFixed は 19.3 にするので使わない
export function fx(v: number, d: number): string {
  if (!Number.isFinite(v)) return String(v);
  const s = Math.abs(v).toFixed(Math.min(100, d + 30)); // 実際の値を十分な桁まで
  const [ip, fp] = s.split(".");
  let n = BigInt(ip + fp.slice(0, d));
  const rest = fp.slice(d);
  if (
    rest[0] > "5" ||
    (rest[0] === "5" && (/[1-9]/.test(rest.slice(1)) || n % BigInt(2) === BigInt(1)))
  )
    n += BigInt(1);
  const t = n.toString().padStart(d + 1, "0");
  const out = d ? `${t.slice(0, -d)}.${t.slice(-d)}` : t;
  return v < 0 ? `-${out}` : out;
}

/** Python の f"{x:+,.{d}f}" (符号付き・3桁区切り) */
export function fxSigned(v: number, d = 0): string {
  const [ip, fp] = fx(Math.abs(v), d).split(".");
  const body =
    ip.replace(/\B(?=(\d{3})+(?!\d))/g, ",") +
    (fp !== undefined ? `.${fp}` : "");
  return `${v < 0 ? "-" : "+"}${body}`;
}
