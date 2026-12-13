// Hand-written "wild" test set: components that do NOT follow the generator's template.
// A line ending in /*!Rn*/ breaks rule Rn (first occurrence). Components are separated by // ---
// scripts/build_wild.py strips the markers and computes line numbers.

import { useState } from 'react';
import { useTranslation } from '../i18n';

export function SearchBox({ onSearch }: { onSearch: (q: string) => void }) {
  const { t } = useTranslation();
  const [q, setQ] = useState('');
  return (
    <form onSubmit={(e) => { e.preventDefault(); onSearch(q); }}>
      <input value={q} onChange={(e) => setQ(e.target.value)} placeholder="Search everything" /> /*!R6*/
      <button type="submit">{t('search.go')}</button>
    </form>
  );
}
// ---
import { useEffect, useState } from 'react';

export function useClock(intervalMs: number) {
  const [now, setNow] = useState(Date.now());
  useEffect(() => {
    const id = setInterval(() => setNow(Date.now()), intervalMs); /*!R3*/
    return () => clearInterval(id);
  }, []);
  return now;
}
// ---
import { useApi } from '../hooks/useApi';
import { useTranslation } from '../i18n';
import { theme } from '../theme';

export function Tags({ postId }: { postId: string }) {
  const { t } = useTranslation();
  const { data: tags = [] } = useApi<string[]>(`/api/posts/${postId}/tags`);
  return (
    <div className="tags">
      {tags.map((tag) => (
        <span key={tag} style={{ background: theme.colors.surface }}>{tag}</span>
      ))}
      {tags.length === 0 && <em>{t('tags.none')}</em>}
    </div>
  );
}
// ---
import { useEffect, useState } from 'react';

export function Weather({ city }: { city: string }) {
  const [temp, setTemp] = useState<number | null>(null);
  useEffect(async () => { /*!R8*/
    const res = await fetch(`https://api.weather.dev/${city}`); /*!R5*/
    setTemp((await res.json()).temp);
  }, [city]);
  return <span style={{ color: '#ff9800' }}>{temp}</span>; /*!R7*/
}
// ---
import { useState } from 'react';
import { useTranslation } from '../i18n';

export function Cart() {
  const { t } = useTranslation();
  const [items, setItems] = useState<{ sku: string; qty: number }[]>([]);
  const bump = (sku: string) => {
    const found = items.find((i) => i.sku === sku);
    if (found) found.qty += 1; /*!R4*/
    setItems(items);
  };
  return (
    <ul>
      {items.map((it, idx) => <li key={idx} onClick={() => bump(it.sku)}>{it.sku} {it.qty}</li>)} /*!R2*/
      <li>{t('cart.total', { n: items.length })}</li>
    </ul>
  );
}
// ---
import { useTranslation } from '../i18n';

export function Footer() {
  const { t } = useTranslation();
  return (
    <footer className="site-footer" data-testid="footer">
      <a href="/privacy">{t('footer.privacy')}</a>
      <a href="/terms">{t('footer.terms')}</a>
    </footer>
  );
}
// ---
import { useEffect, useState } from 'react';
import { useApi } from '../hooks/useApi';

export function Notifications({ userId }: { userId: string }) {
  const { data = [] } = useApi<{ id: string; text: string }[]>(`/api/users/${userId}/notifications`);
  const [unread, setUnread] = useState(0);
  useEffect(() => {
    setUnread(data.length);
  }, [data.length]);
  return (
    <div>
      <h3>Notifications ({unread})</h3> /*!R6*/
      {data.map((n) => <p>{n.text}</p>)} /*!R1*/
    </div>
  );
}
// ---
import { theme } from '../theme';

export function Badge({ level }: { level: 'low' | 'high' }) {
  const color = level === 'high' ? theme.colors.danger : theme.colors.muted;
  return <span className={`badge badge-${level}`} style={{ borderColor: color }} />;
}
// ---
import { useEffect, useState } from 'react';
import { useTranslation } from '../i18n';

export function Countdown({ target }: { target: number }) {
  const { t } = useTranslation();
  const [left, setLeft] = useState(target - Date.now());
  useEffect(() => {
    const id = setTimeout(() => setLeft(target - Date.now()), 1000);
    return () => clearTimeout(id);
  }, [left, target]);
  return <time title={t('countdown.hint')}>{Math.max(0, Math.round(left / 1000))}</time>;
}
// ---
import { useState } from 'react';
import { useTranslation } from '../i18n';
import { theme } from '../theme';

export function Stepper({ steps }: { steps: string[] }) {
  const { t } = useTranslation();
  const [done, setDone] = useState<boolean[]>(steps.map(() => false));
  const toggle = (i: number) => {
    done[i] = !done[i]; /*!R4*/
    setDone(done);
  };
  return (
    <ol>
      {steps.map((s, i) => (
        <li key={s} onClick={() => toggle(i)} style={{ color: done[i] ? theme.colors.muted : theme.colors.text }}>
          {t(s)}
        </li>
      ))}
    </ol>
  );
}
// ---
import { useEffect } from 'react';

export function PageTitle({ title, suffix }: { title: string; suffix: string }) {
  useEffect(() => {
    document.title = `${title} | ${suffix}`; /*!R3*/
  }, [title]);
  return null;
}
// ---
import { useTranslation } from '../i18n';

export function ErrorBanner({ message, onRetry }: { message: string; onRetry: () => void }) {
  const { t } = useTranslation();
  return (
    <div role="alert" style={{ background: '#fdecea', padding: 12 }}> /*!R7*/
      <strong>{t('errors.title')}</strong> {message}
      <button onClick={onRetry}>Try again</button> /*!R6*/
    </div>
  );
}
// ---
import { useEffect, useState } from 'react';
import { useApi } from '../hooks/useApi';
import { useTranslation } from '../i18n';

export function Followers({ handle }: { handle: string }) {
  const { t } = useTranslation();
  const { data: followers = [], refetch } = useApi<{ id: string; name: string }[]>(`/api/u/${handle}/followers`);
  useEffect(() => {
    const id = setInterval(refetch, 30000);
    return () => clearInterval(id);
  }, [refetch]);
  return (
    <section>
      <h4>{t('followers.title', { n: followers.length })}</h4>
      {followers.map((f) => <a key={f.id} href={`/u/${f.id}`}>{f.name}</a>)}
    </section>
  );
}
// ---
import { useState } from 'react';

export function UploadButton({ endpoint }: { endpoint: string }) {
  const [busy, setBusy] = useState(false);
  const upload = async (file: File) => {
    setBusy(true);
    await fetch(endpoint, { method: 'POST', body: file }); /*!R5*/
    setBusy(false);
  };
  return (
    <label className="upload">
      <input type="file" hidden onChange={(e) => e.target.files && upload(e.target.files[0])} />
      {busy ? 'Uploading...' : 'Upload file'} /*!R6*/
    </label>
  );
}
// ---
import { useEffect, useState } from 'react';
import { useApi } from '../hooks/useApi';
import { theme } from '../theme';

export function Leaderboard({ season }: { season: number }) {
  const { data: rows = [] } = useApi<{ id: string; score: number }[]>(`/api/seasons/${season}/top`);
  const [top, setTop] = useState(rows);
  useEffect(async () => { /*!R8*/
    const sorted = await Promise.resolve([...rows].sort((a, b) => b.score - a.score));
    setTop(sorted);
  }, [rows]);
  return (
    <table style={{ borderColor: theme.colors.surface }}>
      <tbody>
        {top.map((r, i) => (
          <tr key={r.id}><td>{i + 1}</td><td>{r.score}</td></tr>
        ))}
      </tbody>
    </table>
  );
}
// ---
import { useTranslation } from '../i18n';
import { theme } from '../theme';

export function Avatar({ name, url }: { name: string; url?: string }) {
  const { t } = useTranslation();
  return url
    ? <img src={url} alt={name} className="avatar" />
    : <div className="avatar" title={t('avatar.fallback')} style={{ background: theme.colors.accent }}>{name[0]}</div>;
}
// ---
import { useState } from 'react';
import { useTranslation } from '../i18n';

export function TodoInput({ onAdd }: { onAdd: (text: string) => void }) {
  const { t } = useTranslation();
  const [text, setText] = useState('');
  const [history, setHistory] = useState<string[]>([]);
  const submit = () => {
    history.unshift(text); /*!R4*/
    setHistory(history);
    onAdd(text);
    setText('');
  };
  return (
    <div>
      <input value={text} onChange={(e) => setText(e.target.value)} placeholder={t('todo.placeholder')} />
      <button onClick={submit}>{t('todo.add')}</button>
      {history.map((h) => <small key={h}>{h}</small>)}
    </div>
  );
}
// ---
import { useEffect, useState } from 'react';

export function Presence({ roomId, socket }: { roomId: string; socket: WebSocket }) {
  const [count, setCount] = useState(0);
  useEffect(() => {
    socket.send(JSON.stringify({ join: roomId }));
    socket.onmessage = (e) => setCount(JSON.parse(e.data).count);
  }, [roomId, socket]);
  return <span className="presence">{count}</span>;
}
// ---
import { useApi } from '../hooks/useApi';
import { useTranslation } from '../i18n';

export function Invoices({ clientId }: { clientId: string }) {
  const { t } = useTranslation();
  const { data = [] } = useApi<{ id: string; amount: number }[]>(`/api/clients/${clientId}/invoices`);
  return (
    <dl>
      {data.map((inv, index) => (
        <div key={index}> /*!R2*/
          <dt>{inv.id}</dt>
          <dd style={{ color: inv.amount < 0 ? '#d32f2f' : '#2e7d32' }}>{inv.amount}</dd> /*!R7*/
        </div>
      ))}
      <dt>{t('invoices.total')}</dt>
    </dl>
  );
}
// ---
import { useEffect, useState } from 'react';
import { useTranslation } from '../i18n';

export function Health({ service }: { service: string }) {
  const { t } = useTranslation();
  const [ok, setOk] = useState<boolean | null>(null);
  useEffect(() => {
    const check = async () => {
      const res = await fetch(`/health/${service}`); /*!R5*/
      setOk(res.ok);
    };
    check();
  }, [service]);
  return <span>{ok === null ? t('health.checking') : ok ? t('health.up') : t('health.down')}</span>;
}
// ---
import { useState } from 'react';
import { theme } from '../theme';

export function Tabs({ tabs }: { tabs: { id: string; label: string }[] }) {
  const [active, setActive] = useState(tabs[0]?.id);
  return (
    <nav>
      {tabs.map((tab) => (
        <button key={tab.id} onClick={() => setActive(tab.id)}
          style={{ borderBottomColor: active === tab.id ? theme.colors.primary : 'transparent' }}>
          {tab.label}
        </button>
      ))}
    </nav>
  );
}
// ---
import { useEffect, useState } from 'react';

export function Draft({ docId, autosave }: { docId: string; autosave: boolean }) {
  const [text, setText] = useState('');
  useEffect(() => {
    if (!autosave) return; /*!R3*/
    localStorage.setItem(`draft-${docId}`, text);
  }, [docId]);
  return (
    <textarea value={text} onChange={(e) => setText(e.target.value)}
      placeholder="Start writing..." /> /*!R6*/
  );
}
// ---
import { useTranslation } from '../i18n';
import { theme } from '../theme';

export function Pricing({ plans }: { plans: { id: string; name: string; price: number }[] }) {
  const { t } = useTranslation();
  return (
    <div className="pricing">
      {plans.map((p) => (
        <article key={p.id} style={{ borderColor: theme.colors.primary }}>
          <h3>{p.name}</h3>
          <p>{t('pricing.perMonth', { price: p.price })}</p>
        </article>
      ))}
    </div>
  );
}
// ---
import { useEffect, useState } from 'react';
import { useApi } from '../hooks/useApi';
import { useTranslation } from '../i18n';

export function Gallery({ albumId }: { albumId: string }) {
  const { data: photos = [] } = useApi<{ url: string }[]>(`/api/albums/${albumId}`);
  const { t } = useTranslation();
  const [idx, setIdx] = useState(0);
  useEffect(() => {
    setIdx(0);
  }, [albumId]);
  return (
    <div>
      {photos.map((ph) => <img src={ph.url} alt="" />)} /*!R1*/
      <button onClick={() => setIdx(idx + 1)} style={{ color: '#fff' }}>{t('gallery.next')}</button> /*!R7*/
    </div>
  );
}
