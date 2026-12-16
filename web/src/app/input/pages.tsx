"use client";

// 「今日の着順表」「過去の着順表」「新規登録」(Streamlit 版の page_today / page_past / page_register と同じ)
import { useEffect, useState } from "react";
import {
  type Closing,
  type Fee,
  type Game,
  guessTypeFromName,
  hhmm,
  jpDate,
  nameKey,
  normalizePlayType,
  tableColor,
  tableMark,
  TYPE_LABELS,
  weekday,
} from "@/lib/pine/logic";
import { fetchDay, registerMember } from "./actions";
import { ClosingSection } from "./closing";
import { errText, must, useApp } from "./ctx";
import { tableStatus } from "./page-input";
import { ActBtn, TypeSeg } from "./parts";
import { DaySummary, PaperSheet, StepLabel } from "./sheet";

export function PageToday() {
  const { snap, toast, refresh } = useApp();
  const games = snap.games;
  const tstat = tableStatus(games, snap.fees);
  return (
    <>
      <h1>今日の着順表</h1>
      <p className="caption">
        論理日付: <b>{jpDate(snap.today)}</b> (朝9時に切り替え。1日締めをするとすぐ次の日に。締める前なら正午までは前日のまま)
      </p>
      {!games.length ? (
        <>
          <div className="alert info">今日の対局データはまだありません。</div>
          <button type="button" className="btn" onClick={refresh}>
            再読み込み
          </button>
        </>
      ) : (
        <>
          <DaySummary games={games} />
          <ClosingSection games={games} closings={snap.closings} fees={snap.fees} date={snap.today} editable toast={toast} refresh={refresh} />
          {tstat.size >= 2 && (
            <>
              <StepLabel left="卓ごとの状況" right={`${tstat.size}卓`} />
              <div className="tbl-cards">
                {[...tstat].map(([t, v]) => (
                  <div className="tbl-card" key={t} style={{ borderTop: `4px solid ${tableColor(t)}` }}>
                    <div className="tbl-card-name">
                      {tableMark(t)} {t}卓
                    </div>
                    <div className="tbl-card-num">{v.games}回</div>
                    <div className="tbl-card-sub">
                      {v.openFee ? `未集金 ${v.openFee}枚` : "未集金なし"} ・最後 {hhmm(v.lastTime)}
                    </div>
                  </div>
                ))}
              </div>
            </>
          )}
          <PaperSheet games={games} fees={snap.fees} closings={snap.closings} />
          <button type="button" className="btn" onClick={refresh}>
            データを再読み込み
          </button>
        </>
      )}
    </>
  );
}

type Day = { games: Game[]; fees: Fee[]; closings: Closing[] };

export function PagePast({ active }: { active: boolean }) {
  const { snap, toast } = useApp();
  const dates = snap.dates;
  const [sel, setSel] = useState<string | null>(null);
  const [day, setDay] = useState<Day | null>(null);
  const [err, setErr] = useState("");
  const [ver, setVer] = useState(0);
  // 選んだ日付を覚えておく。日付が切り替わって一覧から消えたら、一番新しい日に戻す
  const date = sel && dates.includes(sel) ? sel : (dates[0] ?? null);

  useEffect(() => {
    if (!active || !date) return;
    let alive = true;
    fetchDay(date)
      .then((d) => {
        if (!alive) return;
        setErr("");
        setDay({ ...d, date } as Day & { date: string });
      })
      .catch((e) => alive && setErr(`読み込めませんでした: ${errText(e)}`));
    return () => {
      alive = false;
    };
  }, [active, date, ver]);

  if (!dates.length)
    return (
      <>
        <h1>過去の着順表</h1>
        <div className="alert info">過去の対局データがありません。</div>
      </>
    );
  const shown = day && (day as Day & { date?: string }).date === date ? day : null;
  return (
    <>
      <h1>過去の着順表</h1>
      <p className="caption">過去の日付を選ぶと、その日の着順表が見られます。</p>
      <div>
        <div className="wlabel">日付を選択</div>
        <select value={date ?? ""} onChange={(e) => setSel(e.target.value)}>
          {dates.map((d) => (
            <option key={d} value={d}>
              {jpDate(d)} ({weekday(d)})
            </option>
          ))}
        </select>
      </div>
      {date && <StepLabel left={`${jpDate(date)} (${weekday(date)}) の着順表`} />}
      {err && <div className="alert error">{err}</div>}
      {!shown ? (
        !err && <p className="caption">データ読込中...</p>
      ) : (
        <>
          <DaySummary games={shown.games} />
          <ClosingSection games={shown.games} closings={shown.closings} fees={shown.fees} date={date!} editable={false} toast={toast} refresh={() => setVer((v) => v + 1)} />
          <PaperSheet games={shown.games} fees={shown.fees} closings={shown.closings} />
        </>
      )}
    </>
  );
}

export function PageRegister() {
  const { snap, toast, refresh } = useApp();
  const [name, setName] = useState("");
  const [ptype, setPtype] = useState<string | null>(null);
  const [similarOk, setSimilarOk] = useState(false);
  const [err, setErr] = useState("");
  const names = snap.members.map((m) => m.name);
  const nm = name.trim();
  const exact = names.includes(nm);
  const similar = nm ? names.filter((n) => n !== nm && nameKey(n) === nameKey(nm)) : [];
  const can = !!nm && ptype !== null && !exact && (!similar.length || similarOk);
  const recent = snap.members.slice(-8).reverse();

  return (
    <>
      <h1>新規登録</h1>
      <p className="caption">初めて来たお客さん・新しいスタッフを登録します。登録すると「成績を付ける」の名前の一覧に出ます。</p>
      <StepLabel left="名前" right="スタッフは名前の最後に S（例: 山田S）" />
      <input type="text" aria-label="名前" placeholder="例: 田中" maxLength={30} value={name} onChange={(e) => setName(e.target.value)} />
      <StepLabel left="タイプ" />
      <TypeSeg value={ptype ?? ""} onChange={(t) => setPtype(ptype === t ? null : t)} />
      {nm && ptype === null && <p className="caption">名前から考えると「{TYPE_LABELS[guessTypeFromName(nm)]}」かもしれません</p>}
      {exact && <div className="alert error">「{nm}」さんはもう登録されています</div>}
      {!exact && similar.length > 0 && (
        <>
          <div className="alert warning">
            似た名前の人がもう登録されています：{similar.map((n) => `「${n}」`).join("、")}　同じ人なら登録しないでください。
          </div>
          <label className="check">
            <input type="checkbox" checked={similarOk} onChange={(e) => setSimilarOk(e.target.checked)} />
            別の人なので登録する
          </label>
        </>
      )}
      <ActBtn
        primary
        disabled={!can}
        onClick={async () => {
          setErr("");
          try {
            must(await registerMember(nm, ptype!));
            toast(`「${nm}」さんを ${TYPE_LABELS[ptype!]} で登録しました`);
            setName("");
            setPtype(null);
            setSimilarOk(false);
            refresh();
          } catch (e) {
            setErr(`登録できませんでした: ${errText(e)}`);
          }
        }}
      >
        {nm && ptype ? `「${nm}」さんを ${TYPE_LABELS[ptype]} で登録する` : "登録する"}
      </ActBtn>
      {err && <div className="alert error">{err}</div>}
      {recent.length > 0 && (
        <>
          <StepLabel left="最近登録した人" right={`全 ${names.length}人`} />
          <div className="reg-list">
            {recent.map((m) => {
              const tp = normalizePlayType(m.type);
              return (
                <div className="reg-item" key={m.name}>
                  <span className="reg-name">{m.name}</span>
                  <span className="reg-type">{tp ? TYPE_LABELS[tp] : "タイプ未設定"}</span>
                  <span className="reg-date">{m.registered}</span>
                </div>
              );
            })}
          </div>
        </>
      )}
    </>
  );
}
