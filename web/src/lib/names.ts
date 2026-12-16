// 画面に出す名前は、かっこの中 (読みがな) を出さない。例: 「錦織（にしきおり）s」→「錦織s」
// Streamlit 版の display_name() と同じ決まり。データ (表の名前) は元の名前のまま。
export function displayName(name: string | null | undefined): string {
  const s = String(name ?? "").trim();
  const out = s.replace(/[（(][^）)]*[）)]/g, "").trim();
  return out || s;
}
