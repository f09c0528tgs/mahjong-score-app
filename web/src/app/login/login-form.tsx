"use client";

import { useActionState } from "react";
import { login } from "./actions";

export function LoginForm({ next }: { next: string }) {
  const [state, action, pending] = useActionState(login, undefined);
  return (
    <form action={action} className="card stack">
      <input type="hidden" name="next" value={next} />
      <div>
        <label htmlFor="password">お店のパスワード</label>
        <input id="password" name="password" type="password" autoComplete="current-password" required autoFocus />
        {state?.error && <p className="error" role="alert">{state.error}</p>}
      </div>
      <button className="btn primary block" disabled={pending}>
        {pending ? "確かめています…" : "ログイン"}
      </button>
      <p className="muted">一度ログインすると、この端末では約半年そのまま使えます。</p>
    </form>
  );
}
