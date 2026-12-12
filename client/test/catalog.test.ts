import { describe, expect, it } from 'vitest';
import { readFileSync } from 'fs';
import { groupAssets, labelOf, searchAssets, type AssetInfo } from '../src/catalog';

const index: AssetInfo[] = JSON.parse(readFileSync(new URL('../../assets/library/index.json', import.meta.url), 'utf8'));

describe('catalogue of the object editor', () => {
  it('groups the library by category, road signs first, without the hidden names', () => {
    const cats = groupAssets(index);
    expect(cats[0].name).toBe('Cartelli stradali');
    for (const c of ['Alberi e piante', 'Sedie', 'Tavolini', 'Panchine', 'Illuminazione']) expect(cats.map((x) => x.name)).toContain(c);
    const all = cats.flatMap((c) => c.items.map((a) => a.name));
    expect(all).not.toContain('sign_stop');                     // an alias of an older name
    expect(all).toContain('cartello_stop');
    expect(new Set(all).size).toBe(all.length);
    expect(cats.find((c) => c.name === 'Cartelli stradali')!.items.length).toBeGreaterThan(80);
    expect(cats.some((c) => c.name === 'Altro')).toBe(false);    // every asset has its category
  });

  it('keeps the groups of the signs together, in order', () => {
    const signs = groupAssets(index).find((c) => c.name === 'Cartelli stradali')!.items;
    const groups = signs.map((a) => a.group ?? '').filter((g, i, a) => g !== a[i - 1]);
    expect(new Set(groups).size).toBe(groups.length);
  });

  it('finds by any word of the label, name or group', () => {
    const cats = groupAssets(index);
    expect(searchAssets(cats, 'stop').map((a) => a.name)).toContain('cartello_stop');
    expect(searchAssets(cats, 'limite 30').map((a) => a.name)).toEqual(expect.arrayContaining(['cartello_limite_30']));
    expect(searchAssets(cats, 'palma').map((a) => a.name)).toContain('albero_palma');
    expect(searchAssets(cats, 'divieto').every((a) => labelOf(a).toLowerCase().includes('divieto') || a.group === 'Divieto')).toBe(true);
    expect(searchAssets(cats, '   ')).toEqual([]);
  });

  it('names an asset without a label by its name', () => {
    expect(labelOf({ name: 'cafe_table' })).toBe('cafe table');
    expect(groupAssets([{ name: 'x' }, { name: 'x_lo' }])).toEqual([{ name: 'Altro', icon: '📦', items: [{ name: 'x' }] }]);
  });
});
