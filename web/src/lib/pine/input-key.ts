// 入力アプリ (/input) を開ける端末の目印。
// 今の Streamlit 版は、入力アプリが閲覧アプリと別のアドレスで、そのアドレスはスタッフだけが知っている。
// 新しいアプリは同じアドレスの /input なので、代わりに「合言葉つきのリンク」(/input?k=合言葉) を一度開いた端末にだけ
// 目印 (cookie) を置き、目印のある端末でだけ入力アプリを開ける・書き込めるようにする。
// 合言葉は環境変数 INPUT_KEY (公開先の Render の画面で入れる)。INPUT_KEY が無ければ (手元で動かすとき) だれでも開ける。
export const INPUT_COOKIE = "pine_input";

/** 目印の中身 (合言葉そのものは置かず、合言葉から作った値を置く) */
export async function inputToken(key: string) {
  const data = new TextEncoder().encode(`pine-input:${key}`);
  const hash = await crypto.subtle.digest("SHA-256", data);
  return Array.from(new Uint8Array(hash), (b) => b.toString(16).padStart(2, "0")).join("");
}

/** この目印で入力アプリを使ってよいか */
export async function inputAllowed(cookieValue: string | undefined) {
  const key = process.env.INPUT_KEY;
  if (!key) return true;
  return !!cookieValue && cookieValue === (await inputToken(key));
}
