import "./view.css";

// 閲覧アプリ (Streamlit 版 main.py) の画面の枠
export default function ViewLayout({ children }: Readonly<{ children: React.ReactNode }>) {
  return (
    <div className="va">
      <main className="va-main">{children}</main>
    </div>
  );
}
