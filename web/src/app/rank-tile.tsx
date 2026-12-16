// 着順を牌の形で見せる (Streamlit 版の rank_tile と同じ見た目)
export function RankTile({ rank, small = false }: { rank: number; small?: boolean }) {
  const r = [1, 2, 3].includes(rank) ? rank : 3;
  return <span className={`rk rk${r}${small ? " sm" : ""}`}>{rank || "-"}</span>;
}
