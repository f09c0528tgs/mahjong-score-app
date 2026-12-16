import Link from "next/link";

// ホーム (Streamlit 版 page_home と同じ)。よく使う「個人成績」だけを大きく、ほかは用途ごとの一覧
const GROUPS: [string, [string, string][]][] = [
  ["みんなの順位", [["ランキング", "/ranking"], ["月間ランキングPT", "/monthly"], ["2人の対戦データ", "/versus2"], ["3人の対戦データ", "/versus3"]]],
  ["お店の記録", [["過去の着順表", "/sheets"], ["データ参照", "/history"], ["収支管理", "/profitpt"]]],
];

// 1・3・2 の牌
function Tiles() {
  const tile = (x: number, n: string, color: string) => (
    <g key={n}>
      <rect x={x + 0.5} y="0.5" width="23" height="33" rx="4" fill="#fbfbf7" stroke="#c3cbc4" />
      <rect x={x + 0.5} y="33" width="23" height="5" rx="2" fill="#2f6b52" />
      <text x={x + 12} y="23" fill={color}>
        {n}
      </text>
    </g>
  );
  return (
    <svg viewBox="0 0 78 40" aria-hidden="true">
      <g fontFamily="sans-serif" fontWeight="900" fontSize="17" textAnchor="middle">
        {tile(0, "1", "#b3261e")}
        {tile(27, "3", "#1d2320")}
        {tile(54, "2", "#23507a")}
      </g>
    </svg>
  );
}

export default function Home() {
  return (
    <>
      <div className="home-band">
        {/* eslint-disable-next-line @next/next/no-img-element */}
        <img src="/logo.jpg" alt="" />
        <div>
          <b>ぱいん成績管理</b>
          <small>三人麻雀 ぱいんりばー</small>
        </div>
      </div>
      <div className="home-group">自分の成績</div>
      <Link className="hm-main" href="/personal">
        <Tiles />
        <span>
          <b>個人成績</b>
          <small>名前を選ぶと、着順・収支・レートが見られます</small>
        </span>
      </Link>
      {GROUPS.map(([title, items]) => (
        <div key={title} style={{ display: "contents" }}>
          <div className="home-group">{title}</div>
          <nav className="hm-list" aria-label={title}>
            {items.map(([label, href]) => (
              <Link key={href} href={href}>
                {label}
              </Link>
            ))}
          </nav>
        </div>
      ))}
    </>
  );
}
