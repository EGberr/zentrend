import { useEffect, useId, useMemo, useRef, useState } from "react";
import { go, nameOf, stageName, useApi, useApp } from "../lib/core";
import type { Brand } from "../lib/types";
import { goodOf, Thumb } from "./Thumb";

const flat = (s: string) => s.normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase();

const starts = (t: { name: string; name_fr: string }, k: string) => !!k && [t.name, t.name_fr].some((n) => flat(n).startsWith(k));

/** One field for everything: a trend, a brand, or a question for the analyst. */
export function SearchField({ auto, onDone }: { auto?: boolean; onDone?: () => void }) {
  const { L, lang, data } = useApp();
  const { data: br } = useApi<{ brands: Brand[] }>("/api/brands");
  const [q, setQ] = useState(""), [i, setI] = useState(0), [focus, setFocus] = useState(false);
  const id = useId();
  const items = useMemo(() => {
    const k = flat(q.trim());
    const t = (data?.trends ?? []).filter((x) => !k || flat(`${x.name} ${x.name_fr}`).includes(k)).sort((a, b) => +starts(b, k) - +starts(a, k) || (b.velocity ?? 0) - (a.velocity ?? 0)).slice(0, k ? 6 : 5)
      .map((x) => ({ key: x.id, to: `/trend/${x.id}`, label: nameOf(x, lang), note: stageName(x.stage, lang), pic: goodOf(x.id, x.category) }));
    const c = (data?.categories ?? []).filter((x) => k && flat(`${x.en} ${x.fr}`).includes(k)).slice(0, 4).map((x) => ({ key: `c${x.id}`, to: `/c/${x.id}`, label: x[lang], note: L("Catégorie", "Category"), pic: x.id }));
    const b = k ? (br?.brands ?? []).filter((x) => flat(x.name).includes(k)).slice(0, 3).map((x) => ({ key: `b${x.id}`, to: `/brands?b=${x.id}`, label: x.name, note: L("Marque", "Brand") })) : [];
    const ask = k.length > 3 ? [{ key: "ask", to: `/ask?q=${encodeURIComponent(q.trim())}`, label: q.trim(), note: L("Demander à l'analyste", "Ask the analyst") }] : [];
    return [...c, ...t, ...b, ...ask] as { key: string; to: string; label: string; note: string; pic?: string | null }[];
  }, [q, data, br, lang, L]);
  const open = (to: string) => { onDone?.(); setFocus(false); go(to); };
  const shown = focus && items.length > 0;
  return (
    <div className={`search ${shown ? "open" : ""}`} onFocus={() => setFocus(true)} onBlur={(e) => !e.currentTarget.contains(e.relatedTarget) && setFocus(false)}>
      <svg viewBox="0 0 20 20" width="20" height="20" fill="none" stroke="currentColor" strokeWidth="1.6" strokeLinecap="round" aria-hidden><circle cx="8.8" cy="8.8" r="5.8" /><path d="m13.2 13.2 4.3 4.3" /></svg>
      <input autoFocus={auto} value={q} role="combobox" aria-expanded={shown} aria-controls={id} aria-activedescendant={shown ? `${id}-${i}` : undefined} autoComplete="off"
        placeholder={L("Catégorie, tendance, marque ou question", "Category, trend, brand or question")} aria-label={L("Rechercher", "Search")}
        onChange={(e) => { setQ(e.target.value); setI(0); setFocus(true); }}
        onKeyDown={(e) => {
          if (e.key === "ArrowDown") { e.preventDefault(); setI(Math.min(i + 1, items.length - 1)); }
          if (e.key === "ArrowUp") { e.preventDefault(); setI(Math.max(i - 1, 0)); }
          if (e.key === "Enter" && items[i]) open(items[i].to);
          if (e.key === "Escape" && !auto) e.currentTarget.blur();
        }} />
      {shown && (
        <ul id={id} role="listbox" data-lenis-prevent>
          {items.map((x, n) => (
            <li key={x.key} id={`${id}-${n}`} role="option" aria-selected={n === i} onPointerEnter={() => setI(n)} onPointerDown={(e) => e.preventDefault()} onClick={() => open(x.to)}>{x.pic ? <Thumb id={x.pic} size={40} /> : <i />}<span>{x.label}</span><small>{x.note}</small></li>
          ))}
        </ul>
      )}
    </div>
  );
}

export function SearchDialog({ close }: { close: () => void }) {
  const { L } = useApp();
  const dlg = useRef<HTMLDialogElement>(null);
  useEffect(() => dlg.current?.showModal(), []);
  return <dialog ref={dlg} className="finder" onClose={close} onClick={(e) => e.target === dlg.current && close()} aria-label={L("Recherche", "Search")}><SearchField auto onDone={close} /></dialog>;
}
