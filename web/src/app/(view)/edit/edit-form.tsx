"use client";

// データ修正・削除のフォーム (Streamlit 版 page_edit と同じ項目)。
// 書き込みは入力アプリと同じ fixGame / deleteGame を使う (変わったところだけ書き換え・消す前に控えを取る・ログに理由を残す)
import { useRouter } from "next/navigation";
import { useState, useTransition } from "react";
import { deleteGame, fixGame } from "@/app/input/actions";
import { NameSheet } from "@/app/input/name-sheet";
import {
  type Game,
  guessTypeFromName,
  MEMO_SEP,
  NOTE_DISCOUNTS,
  normalizeNote,
  normalizePlayType,
  noteTags,
  SEAT_LABELS,
  SEATS,
  type Seat,
  TYPE_BUTTON_ORDER,
} from "@/lib/pine/logic";
import type { NameInfo } from "../params";

const RANK_LABEL: Record<number, string> = { 1: "🥇 1着", 2: "🥈 2着", 3: "🥉 3着" };
type SeatState = { name: string; type: string; rank: number };

export function EditForm({ game, back, info }: { game: Game; back: string; info: NameInfo }) {
  const router = useRouter();
  const [seats, setSeats] = useState<Record<Seat, SeatState>>(() => {
    const o = {} as Record<Seat, SeatState>;
    for (const s of SEATS) {
      const r = game.seats[s];
      o[s] = { name: r.name, type: normalizePlayType(r.type) ?? "A客", rank: [1, 2, 3].includes(r.rank) ? r.rank : 1 };
    }
    return o;
  });
  const curTags = noteTags(game.note);
  // 選択肢以外の文字 (昔の手入力など) は消さずに残す
  let rest = normalizeNote(game.note);
  for (const t of curTags) rest = rest.replace(t, "");
  const other = rest.replace(/^[ 、,・/　]+|[ 、,・/　]+$/g, "");
  const [tags, setTags] = useState<string[]>(curTags);
  const [reason, setReason] = useState("");
  const [askDelete, setAskDelete] = useState(false);
  const [msg, setMsg] = useState<string | null>(null);
  const [pending, start] = useTransition();
  const note = [...Object.keys(NOTE_DISCOUNTS).filter((t) => tags.includes(t)), ...(other ? [other] : [])].join(MEMO_SEP);
  const setSeat = (s: Seat, p: Partial<SeatState>) => setSeats((x) => ({ ...x, [s]: { ...x[s], ...p } }));
  const done = () => {
    router.push(back);
    router.refresh();
  };

  const update = () => {
    const r = reason.trim();
    if (!r) return setMsg("修正・削除の理由を書いてください");
    if (SEATS.some((s) => !seats[s].name)) return setMsg("名前を選択してください");
    if ([...SEATS.map((s) => seats[s].rank)].sort().join() !== "1,2,3") return setMsg("着順が重複しています");
    const changes: Parameters<typeof fixGame>[1] = {};
    const diff: string[] = [];
    if (note !== game.note) {
      changes.memo = note;
      diff.push(`備考: ${game.note}→${note}`);
    }
    for (const s of SEATS) {
      const o = game.seats[s], n = seats[s];
      if (n.name !== o.name) {
        (changes.names ??= {})[s] = n.name;
        diff.push(`${s}名前: ${o.name}→${n.name}`);
      }
      if (n.rank !== o.rank) {
        (changes.ranks ??= {})[s] = n.rank;
        diff.push(`${s}着順: ${o.rank}→${n.rank}`);
      }
      if (n.type !== o.type) {
        (changes.types ??= {})[s] = n.type;
        diff.push(`${s}タイプ: ${o.type}→${n.type}`);
      }
    }
    const detail = `閲覧アプリ ${diff.length ? diff.join(", ") : "変更なし"} 理由: ${r}`;
    start(async () => {
      const res = await fixGame(game.id, changes, detail);
      if (!res.ok) return setMsg(res.error);
      done();
    });
  };

  const remove = () => {
    const r = reason.trim();
    if (!r) return setMsg("修正・削除の理由を書いてください");
    if (!askDelete) return setAskDelete(true);
    start(async () => {
      const res = await deleteGame(game.id, `閲覧アプリ ${game.at} ${game.table}卓 理由: ${r}`);
      if (!res.ok) return setMsg(res.error);
      done();
    });
  };

  return (
    <div className="stats-stack" style={{ opacity: pending ? 0.6 : 1 }}>
      {SEATS.map((s) => (
        <div key={s} className="box edit-seat">
          <div className="seat-header-row">
            <span className={`seat-badge ${s.toLowerCase()}`}>{s}</span>
            <span className="seat-card-label">{SEAT_LABELS[s]}</span>
          </div>
          <div className="cols2">
            <div className="stats-stack">
              <NameSheet
                label="プレイヤー"
                value={seats[s].name || null}
                names={info.names}
                types={info.types}
                recent={info.recent}
                month={info.month}
                taken={Object.fromEntries(SEATS.filter((x) => x !== s && seats[x].name).map((x) => [seats[x].name, SEAT_LABELS[x]]))}
                canClear={false}
                title={`${SEAT_LABELS[s]}の名前`}
                onPick={(n) => n && setSeat(s, { name: n, type: info.types[n] ?? guessTypeFromName(n) })}
              />
              <div>
                <div className="wlabel">タイプ</div>
                <div className="radio row" role="radiogroup" aria-label={`${SEAT_LABELS[s]}のタイプ`}>
                  {TYPE_BUTTON_ORDER.map((t) => (
                    <label key={t}>
                      <input type="radio" checked={seats[s].type === t} onChange={() => setSeat(s, { type: t })} />
                      {t}
                    </label>
                  ))}
                </div>
              </div>
            </div>
            <div>
              <div className="wlabel">着順</div>
              <div className="radio row" role="radiogroup" aria-label={`${SEAT_LABELS[s]}の着順`}>
                {[1, 2, 3].map((k) => (
                  <label key={k}>
                    <input type="radio" checked={seats[s].rank === k} onChange={() => setSeat(s, { rank: k })} />
                    {RANK_LABEL[k]}
                  </label>
                ))}
              </div>
            </div>
          </div>
        </div>
      ))}

      <div>
        <strong>📋 備考</strong>（複数選べます）
        <div className="wlabel">内容</div>
        <div className="chips">
          {Object.keys(NOTE_DISCOUNTS).map((t) => (
            <button
              type="button"
              key={t}
              aria-pressed={tags.includes(t)}
              onClick={() => setTags((x) => (x.includes(t) ? x.filter((y) => y !== t) : [...x, t]))}
            >
              {t}（−{NOTE_DISCOUNTS[t]}枚）
            </button>
          ))}
        </div>
        {other && <p className="caption">そのほかの備考（そのまま残します）: {other}</p>}
      </div>

      <label>
        <div className="wlabel">修正・削除の理由（必ず書いてください）</div>
        <input
          type="text"
          maxLength={100}
          value={reason}
          placeholder="例: 着順を逆に入れた、名前を取り違えた"
          onChange={(e) => {
            setReason(e.target.value);
            setMsg(null);
          }}
        />
      </label>

      <hr className="divider" />
      {msg && <div className="alert error">{msg}</div>}
      {askDelete && (
        <div className="alert warning">この回を消します。よければもう一度「削除する」を押してください（入力アプリの「消した回を元に戻す」で、今日のうちなら戻せます）。</div>
      )}
      <div className="cols3">
        <button type="button" className="btn primary" disabled={pending} onClick={update}>
          🔄 更新する
        </button>
        <button type="button" className="btn" disabled={pending} onClick={remove}>
          🗑 削除する
        </button>
        <button type="button" className="btn" disabled={pending} onClick={() => router.push(back)}>
          キャンセル
        </button>
      </div>
    </div>
  );
}
