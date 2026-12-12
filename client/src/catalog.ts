import { BASE } from './world';

/** an entry of library/index.json */
export interface AssetInfo { name: string; label?: string; category?: string; group?: string; hidden?: boolean }
export interface Category { name: string; icon: string; items: AssetInfo[] }

/** the symbol of each category (its tab, and the thumbnail of an asset that has none) */
export const CATEGORY_ICONS: Record<string, string> = {
  'Cartelli stradali': '🚸', 'Alberi e piante': '🌳', Sedie: '🪑', Tavolini: '🍽️', Panchine: '🛋️', Illuminazione: '💡',
  'Ombrelloni e coperture': '⛱️', 'Barriere e dissuasori': '🚧', 'Arredo urbano': '🗑️', Porto: '⚓', Monumenti: '🗿', Altro: '📦',
};

export const labelOf = (a: AssetInfo) => a.label || a.name.replace(/_/g, ' ');

/** the placeable assets by category, in the order of the index (light copies and hidden names left out) */
export function groupAssets(index: AssetInfo[]): Category[] {
  const out: Category[] = [];
  for (const a of index) {
    if (a.hidden || a.name.endsWith('_lo')) continue;
    const name = a.category || 'Altro';
    let c = out.find((x) => x.name === name);
    if (!c) { c = { name, icon: CATEGORY_ICONS[name] ?? '📦', items: [] }; out.push(c); }
    c.items.push(a);
  }
  return out;
}

/** the assets whose label, name, category or group contain every word of the query */
export function searchAssets(cats: Category[], query: string): AssetInfo[] {
  const words = query.toLowerCase().split(/\s+/).filter(Boolean);
  if (!words.length) return [];
  return cats.flatMap((c) => c.items).filter((a) => {
    const text = `${labelOf(a)} ${a.name} ${a.category ?? ''} ${a.group ?? ''}`.toLowerCase();
    return words.every((w) => text.includes(w));
  });
}

/**
 * The catalogue of the object editor: a tab per category, the objects as thumbnails with their name (grouped,
 * for the road signs, as pericolo, divieto, obbligo...), and a search over all of them. Picking one starts
 * placing it.
 */
export class Catalog {
  el = document.createElement('div');
  isOpen = false;
  onPick?: (name: string) => void;
  onClose?: () => void;
  private cats: Category[] = [];
  private tab = 0;
  private tabs = document.createElement('div');
  private body = document.createElement('div');
  private search = document.createElement('input');

  constructor() {
    this.el.id = 'catalog';
    this.el.hidden = true;
    const head = document.createElement('div');
    head.className = 'cat-head';
    const title = document.createElement('b');
    title.textContent = 'Oggetti da posizionare';
    this.search.placeholder = 'Cerca… (es. stop, palma, panchina)';
    this.search.autocomplete = 'off';
    this.search.addEventListener('input', () => this.draw());
    this.search.addEventListener('keydown', (e) => {
      e.stopPropagation();                       // typing is not walking
      if (e.key === 'Escape') this.close();
      if (e.key === 'Enter') { const first = this.body.querySelector<HTMLButtonElement>('button[data-n]'); first?.click(); }
    });
    const x = document.createElement('button');
    x.className = 'cat-x'; x.textContent = '✕'; x.title = 'Chiudi (Esc)';
    x.addEventListener('click', () => this.close());
    head.append(title, this.search, x);
    this.tabs.className = 'cat-tabs';
    this.body.className = 'cat-body';
    this.el.append(head, this.tabs, this.body);
    this.el.addEventListener('keydown', (e) => { if (e.key === 'Escape') this.close(); });
    document.body.appendChild(this.el);
  }

  setAssets(index: AssetInfo[]) {
    this.cats = groupAssets(index);
    this.tab = Math.min(this.tab, Math.max(0, this.cats.length - 1));
    if (this.isOpen) this.draw();
  }
  get categories() { return this.cats; }

  /** the category an asset is in, and its place there */
  find(name: string): { cat: Category; i: number } | undefined {
    for (const cat of this.cats) {
      const i = cat.items.findIndex((a) => a.name === name);
      if (i >= 0) return { cat, i };
    }
    return undefined;
  }

  open(category?: string) {
    if (category) { const i = this.cats.findIndex((c) => c.name === category); if (i >= 0) this.tab = i; }
    this.isOpen = true;
    this.el.hidden = false;
    this.draw();
    if (!document.body.classList.contains('touch')) this.search.focus();
  }
  close() {
    if (!this.isOpen) return;
    this.isOpen = false;
    this.el.hidden = true;
    this.search.blur();
    this.onClose?.();
  }

  private draw() {
    this.tabs.replaceChildren(...this.cats.map((c, i) => {
      const b = document.createElement('button');
      b.className = i === this.tab && !this.search.value.trim() ? 'on' : '';
      b.textContent = `${c.icon} ${c.name} `;
      const n = document.createElement('small'); n.textContent = String(c.items.length); b.appendChild(n);
      b.addEventListener('click', () => {
        this.tab = i; this.search.value = ''; this.draw();
        // keep typing in the search box: keys pressed elsewhere would reach the game
        if (!document.body.classList.contains('touch')) this.search.focus();
      });
      return b;
    }));
    const q = this.search.value.trim();
    const sections: { title?: string; items: AssetInfo[] }[] = [];
    if (q) {
      const found = searchAssets(this.cats, q);
      sections.push({ title: found.length ? `${found.length} risultati` : 'Nessun oggetto trovato', items: found });
    } else {
      const cat = this.cats[this.tab];
      for (const a of cat?.items ?? []) {
        const title = a.group;
        const last = sections[sections.length - 1];
        if (last && last.title === title) last.items.push(a); else sections.push({ title, items: [a] });
      }
    }
    this.body.replaceChildren(...sections.flatMap((s) => {
      const out: HTMLElement[] = [];
      if (s.title) { const h = document.createElement('h3'); h.textContent = s.title; out.push(h); }
      const grid = document.createElement('div');
      grid.className = 'cat-grid';
      for (const a of s.items) grid.appendChild(this.item(a));
      out.push(grid);
      return out;
    }));
    this.body.scrollTop = 0;
  }

  private item(a: AssetInfo): HTMLButtonElement {
    const b = document.createElement('button');
    b.dataset.n = a.name;
    b.title = labelOf(a);
    const img = document.createElement('img');
    img.loading = 'lazy';
    img.alt = '';
    img.src = `${BASE}library/icons/${a.name}.png`;
    img.addEventListener('error', () => {                // no thumbnail: the category's symbol
      const s = document.createElement('span');
      s.className = 'cat-sym';
      s.textContent = CATEGORY_ICONS[a.category ?? 'Altro'] ?? '📦';
      img.replaceWith(s);
    });
    const t = document.createElement('span');
    t.textContent = labelOf(a);
    b.append(img, t);
    b.addEventListener('click', () => { this.close(); this.onPick?.(a.name); });
    return b;
  }
}
