import * as THREE from 'three';
import { LINKS, snapPose } from './snap';
import { boxSegments, type Circle, type Colliders, type Segment } from './colliders';
import { libraryAsset } from './props';
import { BASE } from './world';
import { lampLight, type IslandLamps } from './daynight';
import type { Ground } from './player';
import { applyOp, emptyEdits, inverse, type Edits, type Op, type Pose } from './edits';
import { esc, type Carry, type Sync } from './sync';
import { Catalog, labelOf, type AssetInfo } from './catalog';

/** One movable thing: a library asset (Object3D) or an island street lamp (instance of the lamp InstancedMesh). */
/** the posts ([u, w]) and walls ([u0, w0, u1, w1]) of open structures, in the model's frame */
const STRUCTURES: Record<string, { posts: [number, number][]; walls: [number, number, number, number][] }> = {
  // Bar Cipollina: posts at 0, 6, 9.2, 12.4 m, on the wall and at the front; glass on the two narrow bays and the end
  canopy_cipollina: {
    posts: [0, 6, 9.2, 12.4].flatMap((u) => [[u, 0.12], [u, 4.3]] as [number, number][]),
    walls: [[6, 4.3, 12.4, 4.3], [12.4, 0.2, 12.4, 4.3]],
  },
};

/** where a player sits on a bench or chair (emote): the seat's place, the way they face, where they stand up */
export interface SeatAnchor { x: number; y: number; z: number; heading: number; exitX: number; exitZ: number }
/** library seats: which way the sitter faces in the model's frame (+1: +z, -1: -z) and the places along it (u, metres) */
const SEAT_ASSETS: Record<string, { facing: 1 | -1; slots: number[] }> = {
  chair_resin_black: { facing: 1, slots: [0] },
  chair_resin_beige: { facing: 1, slots: [0] },
  bench_black_metal: { facing: 1, slots: [-0.45, 0.45] },
  cafe_chair: { facing: -1, slots: [0] },
  cafe_chair_rattan: { facing: -1, slots: [0] },
  cafe_chair_wood: { facing: -1, slots: [0] },
  bench_lungomare: { facing: -1, slots: [-0.5, 0, 0.5] },
};

interface Item {
  key: string;
  asset: string;
  obj?: THREE.Object3D;
  lamp?: number;                       // instance index in IslandLamps
  local?: THREE.Box3;                  // the object's bounds in its own frame (for its collider)
  orig: { x: number; y: number; z: number; yaw: number };
  added?: boolean;
}
const STORE = 'sanpietro-edits-v1';
const NAME = 'sanpietro-name';
const DEV = 'sanpietro-device';
const empty = emptyEdits;

/**
 * Object editor: in edit mode (E, or ✎ on phones) the nearest object in front of the player is highlighted; it can be picked up
 * and put down elsewhere (click / ✋), turned (Q R / ⟲ ⟳), deleted (X / 🗑), and new objects of every library asset
 * can be placed (N or ＋ opens the catalogue by category; mouse wheel / ◀ ▶ the next of the same category). Ctrl+Z undoes. Edits are kept in the browser
 * (localStorage) and can be exported as JSON. Objects are picked by walking up to them, carried in front of the player. Lamps keep working after being moved or added.
 */
export class Editor {
  group = new THREE.Group();          // added objects
  active = false;
  private items = new Map<string, Item>();
  private edits: Edits = empty();
  private undo: Op[][] = [];
  /** shared map: when set, every change goes to the server and the others' changes arrive here */
  private sync?: Sync;
  private status = '';
  private assets: string[] = [];
  private info = new Map<string, AssetInfo>();
  /** the objects to place, by category (N / ＋) */
  catalog = new Catalog();
  /** the catalogue opened or closed (main.ts: the pointer is freed to pick, taken back after) */
  onCatalog?: (open: boolean) => void;
  private target?: Item;
  private carried?: Item;
  private placing?: { asset: string; obj?: THREE.Object3D; loading?: boolean };
  private box = new THREE.Box3Helper(new THREE.Box3(), 0xffd34d);
  private ui: HTMLDivElement;

  private carryYaw = 0;                // yaw of the carried object relative to the character's heading
  /** where the player stands and faces (character heading in third person, camera yaw in first person) */
  anchor: () => { x: number; y: number; z: number; heading: number } = () => ({ x: 0, y: 0, z: 0, heading: 0 });

  constructor(private scene: THREE.Scene, private ground: Ground,
    private lampUniform: { value: number }, private lamps?: IslandLamps, private touch = false) {
    scene.add(this.group, this.box);
    this.box.visible = false;
    try { this.edits = { ...empty(), ...JSON.parse(localStorage.getItem(STORE) ?? '{}') }; } catch { this.edits = empty(); }
    this.ui = document.createElement('div');
    this.ui.id = 'editor';
    this.ui.hidden = true;
    document.body.appendChild(this.ui);
    fetch(`${BASE}library/index.json`).then((r) => r.json()).then((ix: AssetInfo[]) => {
      for (const a of ix) this.info.set(a.name, a);
      this.assets = ix.filter((a) => !a.hidden && !a.name.endsWith('_lo')).map((a) => a.name);
      this.catalog.setAssets(ix);
    }).catch(() => { /* no library */ });
    this.catalog.onPick = (name) => this.place(name);
    this.catalog.onClose = () => { this.onCatalog?.(false); this.render(); };
    if (lamps) {
      for (let i = 0; i < lamps.pos.length / 3; i++) {
        const x = lamps.pos[i * 3], z = lamps.pos[i * 3 + 1], y = lamps.pos[i * 3 + 2];
        const key = `lamp:${x.toFixed(1)},${z.toFixed(1)}`;
        this.items.set(key, { key, asset: 'lampione', lamp: i, orig: { x, y, z, yaw: lamps.yaw[i] } });
      }
    }
    this.applyAll();
    this.bindKeys();
    if (touch) this.touchButton();
    this.render();
  }

  // ------------------------------------------------------------------ registry and state
  /** objects of a hero area (userData.edit = { key, asset }) */
  register(root: THREE.Object3D) {
    root.traverse((o) => {
      const e = o.userData.edit as { key: string; asset: string } | undefined;
      if (!e || this.items.has(e.key)) return;
      const it: Item = { key: e.key, asset: e.asset, obj: o, orig: { x: o.position.x, y: o.position.y, z: o.position.z, yaw: o.rotation.y } };
      this.items.set(e.key, it);
      this.applyItem(it);
    });
  }

  private save() { if (!this.sync) localStorage.setItem(STORE, JSON.stringify(this.edits)); }

  /** one change: applied here at once, remembered for undo, sent to everybody */
  private commit(op: Op, undoable = true) {
    if (undoable) { this.undo.push(inverse(structuredClone(this.edits), op)); if (this.undo.length > 100) this.undo.shift(); }
    applyOp(this.edits, op);
    this.sync?.send(op);
    this.applyAll(); this.save(); this.render();
  }

  /** switch to the shared map (server state replaces the local edits) */
  connect(sync: Sync) {
    this.sync = sync;
    sync.onState = (e) => { this.edits = e; this.undo = []; this.applyAll(); this.render(); };
    sync.onOp = (op, by) => { applyOp(this.edits, op); this.applyAll(); this.status = `${by || 'qualcuno'} ${opLabel(op)}`; this.render(); };
    sync.onStatus = () => this.render();
    sync.onError = (m) => { this.status = `⚠ ${m}`; this.render(); };
  }
  /** the player's name (asked at the first start, main.ts) */
  static playerName = () => localStorage.getItem(NAME) || 'ospite';
  /** an anonymous random code per device: the owner can revert one device's edits */
  static deviceId = () => {
    let id = localStorage.getItem(DEV);
    if (!id) {
      const old = localStorage.getItem(NAME);                 // first version stored the code as the name
      id = old?.startsWith('anon-') ? old : `anon-${Math.random().toString(36).slice(2, 10)}`;
      if (old?.startsWith('anon-')) localStorage.removeItem(NAME);
      localStorage.setItem(DEV, id);
    }
    return id;
  };

  /** what the player is carrying or placing, for the others (sent with the pose) */
  carryInfo(): Carry | null {
    if (this.carried) return { key: this.carried.key, ...this.pose(this.carried) };
    const o = this.placing?.obj;
    if (o) return { asset: this.placing!.asset, x: o.position.x, y: o.position.y, z: o.position.z, yaw: o.rotation.y };
    return null;
  }
  /**
   * The nearest free seat of a bench or chair (library objects, hero props and ones players placed or moved:
   * the current pose is what counts) within reach of (x, z), not approached from behind the backrest and not
   * already sat on (occupied: where seated players are). Undefined: sit on the ground instead.
   */
  nearestSeat(x: number, z: number, occupied: { x: number; z: number }[] = []): SeatAnchor | undefined {
    let best: SeatAnchor | undefined, bd = 1.8;
    for (const it of this.items.values()) {
      const seat = SEAT_ASSETS[it.asset];
      if (!seat || it === this.carried || (this.edits.removed.includes(it.key) && !it.added)) continue;
      const p = this.pose(it);
      // the sitter's facing in the world: local +z is (sin yaw, cos yaw), a player's forward is (-sin h, -cos h)
      const fx = seat.facing * Math.sin(p.yaw), fz = seat.facing * Math.cos(p.yaw);
      const heading = Math.atan2(-fx, -fz);
      for (const u of seat.slots) {
        const w = -0.02 * seat.facing;
        const sx = p.x + u * Math.cos(p.yaw) + w * Math.sin(p.yaw);
        const sz = p.z - u * Math.sin(p.yaw) + w * Math.cos(p.yaw);
        const d = Math.hypot(sx - x, sz - z);
        if (d >= bd) continue;
        if ((x - sx) * fx + (z - sz) * fz < -0.25) continue;      // behind the backrest
        if (occupied.some((o) => Math.hypot(o.x - sx, o.z - sz) < 0.5)) continue;
        bd = d;
        best = { x: sx, y: p.y, z: sz, heading, exitX: sx + fx * 0.8, exitZ: sz + fz * 0.8 };
      }
    }
    return best;
  }
  private remote = new Map<string, { key?: string; ghost?: THREE.Object3D; asset?: string }>();
  /** show what another player is carrying (moved live) or placing (a ghost), until they put it down */
  remoteCarry(player: string, c: Carry | null | undefined) {
    const was = this.remote.get(player);
    if (was?.key && was.key !== c?.key) { const it = this.items.get(was.key); if (it && it !== this.carried) this.applyItem(it); }
    if (was?.ghost && (!c || c.asset !== was.asset)) { this.scene.remove(was.ghost); was.ghost = undefined; }
    if (!c) { this.remote.delete(player); return; }
    const r = { key: c.key, asset: c.asset, ghost: was?.asset === c.asset ? was?.ghost : undefined };
    this.remote.set(player, r);
    if (c.key) {
      const it = this.items.get(c.key);
      if (it && it !== this.carried) this.setPose(it, c, true);
    } else if (c.asset) {
      if (r.ghost) { r.ghost.position.set(c.x, c.y, c.z); r.ghost.rotation.y = c.yaw; }
      else libraryAsset(c.asset, this.lampUniform).then((o) => {
        const now = this.remote.get(player);
        if (now !== r || r.ghost) return;
        r.ghost = o; o.position.set(c.x, c.y, c.z); o.rotation.y = c.yaw; this.scene.add(o);
      });
    }
  }

  /** forget what other players were carrying (switching server before entering) */
  clearRemoteCarry() {
    for (const id of [...this.remote.keys()]) this.remoteCarry(id, null);
  }
  private pose(it: Item): Pose {
    if (it.obj) return { x: it.obj.position.x, y: it.obj.position.y, z: it.obj.position.z, yaw: it.obj.rotation.y };
    const l = this.lamps!, i = it.lamp!;
    return { x: l.pos[i * 3], y: l.pos[i * 3 + 2], z: l.pos[i * 3 + 1], yaw: l.yaw[i] };
  }
  private setPose(it: Item, p: Pose, visible = true) {
    this.shown.delete(it.key);                       // moved by hand: applyItem must redo it next time
    if (it.obj) { it.obj.position.set(p.x, p.y, p.z); it.obj.rotation.y = p.yaw; it.obj.visible = visible; }
    else this.lamps!.set(it.lamp!, p.x, p.y, p.z, p.yaw, visible);
    this.collide(it, p, visible);
  }

  /** every object is solid (not the one in hand): its bounds as a box, small ones as a post */
  colliders?: Colliders;
  setColliders(c: Colliders) { this.colliders = c; this.shown.clear(); this.applyAll(); }
  private collide(it: Item, p: Pose, visible: boolean) {
    const c = this.colliders;
    if (!c) return;
    const key = `o:${it.key}`;
    if (!visible || it === this.carried || (this.edits.removed.includes(it.key) && !it.added)) { c.remove(key); return; }
    if (!it.obj) {                                   // island street lamp: its pole (a lantern is up on a wall)
      if (this.lamps!.wall[it.lamp!]) c.remove(key); else c.set(key, [{ x: p.x, z: p.z, r: 0.2, top: p.y + 4 }]);
      return;
    }
    if (!it.local) {
      const o = it.obj, pos = o.position.clone(), yaw = o.rotation.y;
      o.position.set(0, 0, 0); o.rotation.y = 0; o.updateMatrixWorld(true);
      it.local = new THREE.Box3().setFromObject(o);
      o.position.copy(pos); o.rotation.y = yaw; o.updateMatrixWorld(true);
      if (it.local.isEmpty()) return;
    }
    const b = it.local, top = p.y + b.max.y;
    if (p.y + b.min.y - this.ground.heightAt(p.x, p.z) > 1.5) { c.remove(key); return; }   // on a wall, on a cable
    const shapes: (Segment | Circle)[] = [];
    const local = (u: number, w: number) => ({ x: p.x + u * Math.cos(p.yaw) + w * Math.sin(p.yaw), z: p.z - u * Math.sin(p.yaw) + w * Math.cos(p.yaw) });
    const st = STRUCTURES[it.asset];
    if (st) {                                        // open structures: their posts and walls, the inside is free
      for (const [u, w] of st.posts) shapes.push({ ...local(u, w), r: 0.08, top });
      for (const [u0, w0, u1, w1] of st.walls) { const a = local(u0, w0), b = local(u1, w1); shapes.push({ x0: a.x, z0: a.z, x1: b.x, z1: b.z, top }); }
    } else if (it.asset.startsWith('pot_')) {
      shapes.push({ ...local(0, 0), r: 0.36, top });
    } else if (it.asset === 'crane_molo') {                  // the old crane: its round stone pedestal
      shapes.push({ ...local(0, 0), r: 1.45, top: p.y + 1.3 });
    } else if (it.asset === 'cabin_ormeggiatori') {          // the cabin's walls (the flag pole makes it tall)
      shapes.push(...boxSegments(p.x, p.z, p.yaw, [-3.2, -1.35], [3.2, 1.35], p.y + 2.8));
      shapes.push({ ...local(-3.45, -1.6), r: 0.06, top: p.y + 7.5 });
    } else if (it.asset === 'planter_round_palm') {          // the pot, not the fronds above it
      shapes.push({ ...local(0, 0), r: 0.5, top: p.y + 0.6 });
    } else if (it.asset === 'monument_carlo_emanuele') {    // the basin ring and the pedestal, not the statue
      shapes.push({ ...local(0, 0), r: 3.3, top: p.y + 0.47 });
      shapes.push(...boxSegments(p.x, p.z, p.yaw, [-1.4, -1.4], [1.4, 1.4], p.y + 3.7));
    } else if (it.asset === 'gazebo') {                     // only its four posts
      for (const [u, w] of [[b.min.x, b.min.z], [b.max.x, b.min.z], [b.max.x, b.max.z], [b.min.x, b.max.z]]) {
        const cu = u * 0.97, cw = w * 0.97;
        shapes.push({ x: p.x + cu * Math.cos(p.yaw) + cw * Math.sin(p.yaw), z: p.z - cu * Math.sin(p.yaw) + cw * Math.cos(p.yaw), r: 0.08, top });
      }
    } else if (b.max.y - b.min.y > 2.5) {          // lamps and poles: the arms are overhead, only the post at the base
      shapes.push({ x: p.x, z: p.z, r: 0.22, top });
    } else if (b.max.x - b.min.x < 0.7 && b.max.z - b.min.z < 0.7) {
      const cu = (b.min.x + b.max.x) / 2, cw = (b.min.z + b.max.z) / 2;
      shapes.push({ x: p.x + cu * Math.cos(p.yaw) + cw * Math.sin(p.yaw), z: p.z - cu * Math.sin(p.yaw) + cw * Math.cos(p.yaw),
        r: Math.max(0.08, Math.max(b.max.x - b.min.x, b.max.z - b.min.z) / 2), top });
    } else {
      shapes.push(...boxSegments(p.x, p.z, p.yaw, [b.min.x, b.min.z], [b.max.x, b.max.z], top));
    }
    c.set(key, shapes);
  }
  private shown = new Map<string, string>();          // what was last applied to each item: only changes are redone
  private applyItem(it: Item, removed?: Set<string>) {
    if (it.added) return;
    const p = this.edits.moved[it.key] ?? it.orig;
    const vis = removed ? !removed.has(it.key) : !this.edits.removed.includes(it.key);
    const sig = `${p.x},${p.y},${p.z},${p.yaw},${vis}`;
    if (this.shown.get(it.key) === sig) return;
    this.setPose(it, p, vis);
    this.shown.set(it.key, sig);
  }
  /** make the scene match `edits` (start, undo, reset) */
  private applyAll() {
    const removed = new Set(this.edits.removed);
    for (const it of this.items.values()) this.applyItem(it, removed);
    const want = new Set(this.edits.added.map((a) => a.id));
    for (const it of [...this.items.values()]) {
      if (it.added && !want.has(it.key)) { this.group.remove(it.obj!); this.items.delete(it.key); }
    }
    for (const a of this.edits.added) {
      const it = this.items.get(a.id);
      if (it) { this.setPose(it, a); continue; }
      const placeholder: Item = { key: a.id, asset: a.asset, added: true, orig: a };
      this.items.set(a.id, placeholder);
      libraryAsset(a.asset, this.lampUniform).then((o) => {
        if (this.items.get(a.id) !== placeholder) return;
        placeholder.obj = o; this.group.add(o);
        const now = this.edits.added.find((b) => b.id === a.id);
        if (now) this.setPose(placeholder, now); else { this.group.remove(o); this.items.delete(a.id); }
      });
    }
  }

  // ------------------------------------------------------------------ lights: every lamp, island or library
  /** world positions of the lit lamps near (x, z), nearest first */
  lampLights(x: number, z: number, maxDist: number, out: THREE.Vector3[], extra: THREE.Vector3[] = []): number {
    const cand: [number, THREE.Vector3][] = [];
    for (const v of extra) {                       // lamps of the community models (fixed)
      const d = Math.hypot(v.x - x, v.z - z);
      if (d <= maxDist) cand.push([d, v]);
    }
    for (const it of this.items.values()) {
      const p = this.pose(it);
      const d = Math.hypot(p.x - x, p.z - z);
      if (d > maxDist) continue;
      if (it.lamp !== undefined) {
        if (this.edits.removed.includes(it.key)) continue;
        cand.push([d, lampLight(this.lamps!, it.lamp, new THREE.Vector3())]);
      } else if (it.obj && it.obj.visible && lightHeights[it.asset] !== undefined) {
        cand.push([d, new THREE.Vector3(p.x, p.y + lightHeights[it.asset], p.z)]);
      }
    }
    cand.sort((a, b) => a[0] - b[0]);
    let n = 0;
    for (const [, v] of cand) { if (n >= out.length) break; out[n++].copy(v); }
    return n;
  }

  // ------------------------------------------------------------------ interaction
  toggle(on = !this.active) {
    this.active = on;
    this.ui.hidden = !on;
    if (!on) { this.catalog.close(); this.drop(); this.stopPlacing(); this.box.visible = false; }
    this.render();
  }

  /** point on the ground `d` metres in front of the player */
  private front(d: number): THREE.Vector3 {
    const a = this.anchor();
    const x = a.x - Math.sin(a.heading) * d, z = a.z - Math.cos(a.heading) * d;
    return new THREE.Vector3(x, this.ground.heightAt(x, z), z);
  }
  private boxOf(it: Item, b: THREE.Box3): THREE.Box3 {
    if (it.obj) b.setFromObject(it.obj);
    else { const p = this.pose(it); b.set(new THREE.Vector3(p.x - 0.35, p.y, p.z - 0.35), new THREE.Vector3(p.x + 0.35, p.y + 5.2, p.z + 0.35)); }
    return b.expandByScalar(0.15);
  }
  /** the nearest object within reach in front of the player (GTA-style: walk up to it) */
  private pick(): Item | undefined {
    const f = this.front(1.0), b = new THREE.Box3();
    let best: Item | undefined, bd = 2.2;
    for (const it of this.items.values()) {
      if (this.edits.removed.includes(it.key) || it === this.carried) continue;
      if (it.obj && !it.obj.visible) continue;
      const p = this.pose(it);
      if (Math.hypot(p.x - f.x, p.z - f.z) > 12) continue;
      this.boxOf(it, b);
      // horizontal distance from the point in front of the player to the object's footprint
      const dx = Math.max(b.min.x - f.x, 0, f.x - b.max.x), dz = Math.max(b.min.z - f.z, 0, f.z - b.max.z);
      const d = Math.hypot(dx, dz);
      if (d < bd) { bd = d; best = it; }
    }
    return best;
  }

  /** a railing carried or placed near another one joins it (end to end, lined up when almost straight) */
  private snap(asset: string, p: { x: number; y: number; z: number; yaw: number }, except?: Item) {
    if (!LINKS[asset]) return p;
    const others = [...this.items.values()]
      .filter((it) => it !== except && it.asset === asset && !this.edits.removed.includes(it.key))
      .map((it) => this.pose(it))
      .filter((o) => Math.hypot(o.x - p.x, o.z - p.z) < 8);
    const q = snapPose(asset, p, others);
    if (q === p) return p;
    return { x: q.x, z: q.z, yaw: q.yaw, y: this.ground.heightAt(q.x, q.z) + (p.y - this.ground.heightAt(p.x, p.z)) };
  }

  /** every frame */
  update() {
    if (!this.active) return;
    if (this.carried) {
      const g = this.front(1.6), p = this.pose(this.carried);
      const lift = this.carried.asset === 'lamp_wall_bracket' || this.carried.asset === 'lamp_hanging' ? p.y - this.ground.heightAt(p.x, p.z) : 0;
      this.setPose(this.carried, this.snap(this.carried.asset, { x: g.x, y: g.y + lift, z: g.z, yaw: this.anchor().heading + this.carryYaw }, this.carried));
      this.highlight(this.carried, 0x6fe36f);
      return;
    }
    if (this.placing?.obj) {
      const g = this.front(1.8);
      const q = this.snap(this.placing.asset, { x: g.x, y: g.y, z: g.z, yaw: this.anchor().heading + this.carryYaw });
      this.placing.obj.position.set(q.x, q.y, q.z);
      this.placing.obj.rotation.y = q.yaw;
      this.highlight(undefined, 0x6fe36f, this.placing.obj);
      return;
    }
    const t = this.pick();
    if (t !== this.target) { this.target = t; this.render(); }
    this.highlight(this.target, 0xffd34d);
  }
  private highlight(it: Item | undefined, color: number, obj?: THREE.Object3D) {
    if (!it && !obj) { this.box.visible = false; return; }
    const b = this.box.box;
    if (obj) b.setFromObject(obj); else this.boxOf(it!, b);
    (this.box.material as THREE.LineBasicMaterial).color.setHex(color);
    this.box.visible = true;
  }

  /** pick up the target, or put down what is carried / place a new object */
  primary() {
    if (!this.active) return;
    if (this.placing) { this.placeNew(); return; }
    if (this.carried) { this.drop(); return; }
    this.target = this.pick();
    if (this.target) { this.carried = this.target; this.carryYaw = this.pose(this.target).yaw - this.anchor().heading; }
    this.render();
  }
  private drop() {
    if (!this.carried) return;
    const it = this.carried;
    this.carried = undefined;
    const g = this.front(1.6), p = this.pose(it);
    const lift = it.asset === 'lamp_wall_bracket' || it.asset === 'lamp_hanging' ? p.y - this.ground.heightAt(p.x, p.z) : 0;
    this.commit({ k: 'move', key: it.key, p: this.snap(it.asset, { x: g.x, y: g.y + lift, z: g.z, yaw: this.anchor().heading + this.carryYaw }, it) });
  }
  remove() {
    if (this.placing) this.stopPlacing();
    const it = this.carried ?? this.pick();
    if (!this.active || !it) return;
    this.carried = undefined;
    this.commit({ k: 'remove', key: it.key });
  }
  rotate(dir: number) {
    const it = this.carried ?? this.target;
    if (this.placing || this.carried) { this.carryYaw += dir * Math.PI / 12; return; }
    if (!this.active || !it) return;
    const p = this.pose(it); p.yaw += dir * Math.PI / 12;
    this.commit({ k: 'move', key: it.key, p });
  }
  /** N / ＋: open the catalogue (or stop placing); step: while placing, the next or previous object of its category */
  add(step = 0) {
    if (!this.active || !this.assets.length) return;
    if (step === 0) {
      if (this.catalog.isOpen) { this.catalog.close(); return; }
      this.drop();
      if (this.placing) { this.stopPlacing(); this.render(); return; }
      this.catalog.open();
      this.onCatalog?.(true);
      return;
    }
    if (!this.placing) return;
    const f = this.catalog.find(this.placing.asset);
    const list = f ? f.cat.items.map((a) => a.name) : this.assets;
    const i = f ? f.i : Math.max(0, this.assets.indexOf(this.placing.asset));
    this.place(list[(i + step + list.length) % list.length]);
  }
  /** start placing a new object of this library asset */
  place(asset: string) {
    if (!this.active) return;
    this.drop();
    this.stopPlacing();
    const pl: { asset: string; obj?: THREE.Object3D } = { asset };
    this.placing = pl;
    libraryAsset(asset, this.lampUniform).then((o) => {
      if (this.placing !== pl) return;
      pl.obj = o; o.position.copy(this.front(1.8)); o.rotation.y = this.anchor().heading + this.carryYaw; this.scene.add(o);
    });
    this.render();
  }
  /** the catalogue on the category of what is being placed (C / ☰) */
  openCatalog() {
    if (!this.active) return;
    const f = this.placing && this.catalog.find(this.placing.asset);
    this.catalog.open(f ? f.cat.name : undefined);
    this.onCatalog?.(true);
  }
  private stopPlacing() {
    if (this.placing?.obj) this.scene.remove(this.placing.obj);
    this.placing = undefined;
  }
  private placeNew() {
    const o = this.placing?.obj;
    if (!o) return;
    const id = `new:${Date.now().toString(36)}${Math.random().toString(36).slice(2, 6)}`;
    const g = this.front(1.8);
    const q = this.snap(this.placing!.asset, { x: g.x, y: g.y, z: g.z, yaw: this.anchor().heading + this.carryYaw });
    this.commit({ k: 'add', a: { id, asset: this.placing!.asset, ...q } });
  }
  undoLast() {
    const ops = this.undo.pop();
    if (!ops) return;
    this.carried = undefined;
    for (const op of ops) this.commit(op, false);
  }
  /** local map only: forget every change (the shared map is reverted by the owner, server /admin/revert) */
  reset() {
    if (this.sync || !confirm('Annullare tutte le modifiche agli oggetti?')) return;
    this.undo = []; this.edits = empty(); this.applyAll(); this.save(); this.render();
  }
  exportJSON() {
    const blob = new Blob([JSON.stringify(this.edits, null, 1)], { type: 'application/json' });
    const a = document.createElement('a'); a.href = URL.createObjectURL(blob); a.download = 'sanpietro-oggetti.json'; a.click();
  }

  // ------------------------------------------------------------------ input and panel
  private bindKeys() {
    addEventListener('keydown', (e) => {
      if (e.target instanceof HTMLInputElement) return;
      if (e.code === 'KeyE') { this.toggle(); return; }
      if (!this.active) return;
      if (this.catalog.isOpen) { if (e.code === 'Escape' || e.code === 'KeyN') this.catalog.close(); return; }
      if (e.code === 'KeyX' || e.code === 'Delete' || e.code === 'Backspace') this.remove();
      else if (e.code === 'KeyQ') this.rotate(1);
      else if (e.code === 'KeyR') this.rotate(-1);
      // preventDefault: the catalogue focuses its search box at once, which would otherwise receive the letter
      else if (e.code === 'KeyN') { e.preventDefault(); this.add(); }
      else if (e.code === 'KeyC' && this.placing) { e.preventDefault(); this.openCatalog(); }
      else if (e.code === 'KeyZ' && (e.ctrlKey || e.metaKey)) this.undoLast();
      else if (e.code === 'KeyG') this.primary();
      else if (e.code === 'Escape') { this.drop(); this.stopPlacing(); this.render(); }
    });
    addEventListener('mousedown', (e) => { if (this.active && document.pointerLockElement && e.button === 0) this.primary(); });
    addEventListener('wheel', (e) => { if (this.active && this.placing && !this.catalog.isOpen) this.add(Math.sign(e.deltaY)); }, { passive: true });
  }
  private touchButton() {
    const b = document.createElement('button');
    b.id = 't-edit'; b.className = 'tb'; b.textContent = '✎';
    b.addEventListener('touchend', (e) => { e.preventDefault(); this.toggle(); b.classList.toggle('active', this.active); });
    document.body.appendChild(b);
  }
  private render() {
    if (!this.active) return;
    // asset names and the status (who changed what, server errors) come from the network: escaped
    const label = (n: string) => esc(labelOf(this.info.get(n) ?? { name: n }));
    const f = this.placing && this.catalog.find(this.placing.asset);
    const where = f ? ` <small>${esc(f.cat.name)} ${f.i + 1}/${f.cat.items.length}</small>` : '';
    const name = this.placing ? `Nuovo: <b>${label(this.placing.asset)}</b>${where}` : this.carried ? `In mano: <b>${label(this.carried.asset)}</b>`
      : this.target ? `Vicino: <b>${label(this.target.asset)}</b>` : 'Avvicinati a un oggetto';
    const n = this.edits.added.length, m = Object.keys(this.edits.moved).length, r = this.edits.removed.length;
    const net = this.sync ? (this.sync.connected ? `🟢 mappa condivisa · ${this.sync.online} online` : '🟠 riconnessione…') : '⚪ solo su questo dispositivo';
    const st = `<div class="net">${net}${this.status ? ' · ' + esc(this.status) : ''}</div>`;
    if (this.touch) {
      this.ui.innerHTML = `${st}<div class="state">${name}</div>
        <button data-a="primary">${this.placing ? '＋ Metti' : this.carried ? '✋ Posa' : '✋ Prendi'}</button>
        <button data-a="remove">🗑</button><button data-a="rl">⟲</button><button data-a="rr">⟳</button>
        <button data-a="add">${this.placing ? '✕ Fine' : '＋ Nuovo'}</button>${this.placing ? '<button data-a="cat">☰</button><button data-a="prev">◀</button><button data-a="next">▶</button>' : ''}
        <button data-a="undo">↶</button><button data-a="more">⋯</button>`;
      this.ui.querySelectorAll<HTMLButtonElement>('button').forEach((bt) => bt.addEventListener('touchend', (e) => {
        e.preventDefault();
        const a = bt.dataset.a;
        if (a === 'primary') this.primary(); else if (a === 'remove') this.remove(); else if (a === 'rl') this.rotate(1);
        else if (a === 'rr') this.rotate(-1); else if (a === 'add') this.add(); else if (a === 'prev') this.add(-1);
        else if (a === 'next') this.add(1); else if (a === 'cat') this.openCatalog(); else if (a === 'undo') this.undoLast();
        else if (a === 'more') { if (confirm('Esportare le modifiche in un file?')) this.exportJSON(); else if (!this.sync) this.reset(); }
      }));
    } else {
      this.ui.innerHTML = `${st}<div class="state">${name} · sulla mappa: ${n} aggiunti, ${m} spostati, ${r} eliminati</div>
        <div class="keys">G o clic prendi / posa · X elimina · Q R ruota · N catalogo oggetti per categoria (rotella: altro della stessa categoria) · C categorie mentre posizioni · Ctrl+Z annulla · E esci
        · <a href="#" data-a="export">esporta</a>${this.sync ? '' : ' · <a href="#" data-a="reset">azzera</a>'}</div>`;
      this.ui.querySelector('[data-a="export"]')!.addEventListener('click', (e) => { e.preventDefault(); this.exportJSON(); });
      this.ui.querySelector('[data-a="reset"]')?.addEventListener('click', (e) => { e.preventDefault(); this.reset(); });
    }
  }
}

const opLabel = (op: Op) => ({ move: 'ha spostato un oggetto', unmove: 'ha rimesso a posto un oggetto', remove: 'ha eliminato un oggetto',
  restore: 'ha ripristinato un oggetto', add: 'ha aggiunto un oggetto' })[op.k];

/** height of the lamp glass above the object's origin, per library asset (for the light) */
const lightHeights: Record<string, number> = {
  lamp_lungomare_double: 4.6, lamp_lungomare_swan: 4.9, lamp_piazza_four: 4.0, lamp_quay_lantern: 3.6,
  lamp_wall_bracket: -0.3, lamp_hanging: -0.8,
};

/** A fixed pool of warm point lights placed on the nearest lit lamps (fixed count: no shader recompiles). */
export class LampLights {
  group = new THREE.Group();
  private lights: THREE.PointLight[] = [];
  private pts: THREE.Vector3[];
  private t = 0;
  constructor(count: number, private lamps: { value: number }) {
    for (let i = 0; i < count; i++) {
      const l = new THREE.PointLight(0xffb066, 0, 22, 1.6);
      this.lights.push(l); this.group.add(l);
    }
    this.pts = this.lights.map(() => new THREE.Vector3());
  }
  update(dt: number, editor: Editor, x: number, z: number, extra: THREE.Vector3[] = []) {
    const on = this.lamps.value;
    // hidden by day, not just dimmed: a visible point light is paid for by every fragment of
    // every standard material, even at intensity 0
    this.group.visible = on > 0.02;
    if (!this.group.visible) return;
    this.t -= dt;
    if (this.t <= 0) {
      this.t = 0.3;
      const n = editor.lampLights(x, z, 90, this.pts, extra);
      this.lights.forEach((l, i) => { l.visible = i < n; if (i < n) l.position.copy(this.pts[i]); });
    }
    for (const l of this.lights) l.intensity = 38 * on;
  }
}
