import { propInstances } from './instances';
import { pumpUploads } from './texload';
import * as THREE from 'three';
import { useRenderer } from './gltf';
import { Sky } from 'three/addons/objects/Sky.js';
import { buildingMaterial, Buildings } from './buildings';
import { Boats, Trees, Walls, setDeckCuts, setWallCuts, wallMaterial, type DetailsIndex } from './details';
import { DayNight, loadLamps } from './daynight';
import { Heroes } from './hero';
import type { Circle, Segment } from './colliders';
import { Models, modelGroundCuts, modelHideBoxes, modelShapes } from './models';
import { setPavingCuts } from './props';
import { CapreraInterior } from './interior';
import { enterLandscape, isTouch, setupTouch, toSettings } from './touch';
import { Character } from './character';
import { characterById, characterThumb, characterUrl, loadTemplate } from './characters';
import { Account } from './account';
import { askStartScreen, goStraightIn, httpBase, takeStartRequest } from './profile';
import { StartScreen } from './start';
import { formatDistance, initials, Minimap, OrthoTiles, playerColor } from './minimap';
import { inviteUrl, newRoomCode, roomFromSearch, ServerBar, showRoomCode, syncUrlForRoom, cleanRoomCode } from './rooms';
import { EMOTE_DURATIONS, EMOTES, type EmoteId } from './anims';
import { BigMap } from './bigmap';
import { Editor, LampLights } from './editor';
import { peerPose, storeAdminKey, Sync } from './sync';
import { RemotePlayers } from './players';
import { Npcs } from './npc';
import { RaceMission } from './mission';
import { bugPanel } from './bugreport';
import { Chat } from './chat';
import { Gunplay } from './gunplay';
import { GunAudio, ShotFx } from './weapon';
import { pickSpawn, SPAWNS } from './combat';
import { Voice } from './voice';
import { loadingScreen } from './loading';
import { previewAsset } from './preview';
import { Mode, Player } from './player';
import { Gamepads, mountPadSettings, type PadAction } from './gamepad';
import { DynamicResolution } from './perf';
import { detectTier, gpuName, storeChoice, storedChoice, TIER_NAMES, TierGuard, TIERS, tierSpec, type Choice, type Tier } from './quality';
import { Post } from './post';
import { SkyEnvironment } from './skyenv';
import { Cascades } from './cascades';
import { relief } from './relief';
import { FpsCounter } from './fps';
import { blendHours, loadTimePreference, nextTimePreference, preferenceHours, storeTimePreference, TIME_MODES, type TimePreference } from './time-mode';
import { cycleAt, sunMarks } from './cycle';
import { Terrain } from './terrain';
import { createWater } from './water';
import { Ferry } from './ferry';
import { Gozzo, GozzoDrive, ExternalBoat, quayWall, quayBasin, pierQuay, type DrivableBoat } from './boat';
import { MOORINGS, QUAY_EDGES, cutEdges, type BoatType } from './moorings';
import { onSurface, surfaceY } from './decks';
import { Fleet } from './car/fleet';
import { Driving } from './car/drive';
import { Navigator } from './navigator';
import { shipMesh } from './ferry/model';
import { loadJSON, toUTM, type BuildingIndex, type Place, type World } from './world';
import { watchForNewVersion } from './version';

const $ = <T extends HTMLElement>(id: string) => document.getElementById(id) as T;
const params = new URLSearchParams(location.search);

// the full character model on desktop, the light one (scripts/optimize_glb.py) on phones; ?lite forces it
const lite = matchMedia('(pointer: coarse)').matches || params.has('touch') || params.has('lite');
const modelOf = (id: string) => { const c = characterById(id); return characterUrl(lite ? c.lite : c.hd); };

async function main() {
  const loading = loadingScreen();
  loading.step('Preparo il motore grafico');
  const canvas = $<HTMLCanvasElement>('view');
  if (params.has('asset')) { await previewAsset(canvas, params.get('asset')!, params); return; }
  // the start screen first: name and character are chosen (and confirmed) while the island loads behind it.
  // Signing in with Google needs the game server (VITE_SYNC_URL or ?sync=) and VITE_GOOGLE_CLIENT_ID
  const officialSync = (import.meta.env as Record<string, string | undefined>).VITE_SYNC_URL;
  const syncUrl = params.get('sync') ?? officialSync;
  const googleId = (import.meta.env as Record<string, string | undefined>).VITE_GOOGLE_CLIENT_ID;
  const account = new Account(syncUrl && syncUrl !== 'off' ? httpBase(syncUrl) : undefined, googleId || undefined);
  if (isTouch()) document.body.classList.add('touch');
  const startScreen = new StartScreen(account);
  // which server: the global one, unless the link invites into a private one (?room=). The bar at the top of
  // the loading screen (rooms.ts) offers Nuovo server / Join; choosing before the connection exists just
  // changes where it will connect, choosing later reloads into that server (a clean island, edits and all)
  let roomChoice = roomFromSearch(location.search);
  let syncCreated = false;
  let enteredGame = params.has('nointro');
  // a newer deploy goes live while this page sits in the browser cache: reload onto it before
  // entering, offer it with a banner during play (version.ts)
  watchForNewVersion(() => enteredGame);
  let editorRef: Editor | undefined;
  let chat: Chat | undefined;
  const serverSay = (msg: string) => { startScreen.status(msg); chat?.add(msg); };
  const chooseRoom = (room: string | null) => {
    if (room === roomChoice) return;
    if (enteredGame) { location.href = inviteUrl(location.href, room); return; }
    roomChoice = room;
    if (syncCreated && syncUrl) { sync?.reconnect(syncUrlForRoom(syncUrl, room)); editorRef?.clearRemoteCarry(); }
    history.replaceState(null, '', inviteUrl(location.href, room));
    serverBar.refresh();
    serverSay(room ? `Server privato ${showRoomCode(room)}: dai il codice agli amici, o copia l'invito` : 'Server globale');
  };
  const serverBar = new ServerBar({ room: () => roomChoice, onChoose: chooseRoom, say: serverSay });
  if (!syncUrl || syncUrl === 'off' || params.has('nointro')) serverBar.hide();
  // a returning player (name and character already confirmed on this device) skips the start screen: the loading
  // screen, then straight into the game. "Esci dalla partita" brings the start screen back once, to change them there
  const straightIn = goStraightIn(startScreen.profile, takeStartRequest(), params.has('nointro'));
  if (straightIn) startScreen.hide();
  // keys move the player and open menus only in the game, not while the start screen is up
  addEventListener('keydown', (e) => { if (startScreen.visible && !startScreen.contains(e.target)) e.stopImmediatePropagation(); }, true);
  // the character picked is loaded at once (models are cached), before the island is ready; the one confirmed is
  // worn as soon as the player's character exists (`wear` below). Entra waits for the island and that model
  startScreen.onPick = (id) => { void loadTemplate(modelOf(id)).catch(() => undefined); };
  let wanted = startScreen.profile?.character ?? (params.has('nointro') ? characterById(null).id : undefined);
  if (wanted) startScreen.onPick(wanted);
  let wear = () => {};
  let islandReady = false, wearing: Promise<unknown> | undefined, worn = false;
  // (autoEnter: set once the game below is ready to be entered without Entra)
  let autoEnter = () => {};
  const readyToEnter = () => {
    startScreen.setLoading(!islandReady ? 'Caricamento dell’isola…' : wearing && !worn ? 'Carico il personaggio…' : null);
    if (islandReady && (!wearing || worn)) autoEnter();
  };
  readyToEnter();
  startScreen.onProfile = (p) => { wanted = p.character; startScreen.onPick?.(p.character); wear(); };
  // Reversed depth (EXT_clip_control where the browser offers it) keeps the whole island's depth
  // range precise without the logarithmic buffer, whose gl_FragDepth disables early-z and made
  // every overlapping fragment shade: the single biggest frame cost. Without the extension the
  // ordinary buffer is used, with a near plane and far plane tight enough for the island.
  // ?logdepth forces the old logarithmic buffer back, for comparison.
  const renderer = new THREE.WebGLRenderer({ canvas, antialias: true, powerPreference: 'high-performance',
    reversedDepthBuffer: !params.has('logdepth'), logarithmicDepthBuffer: params.has('logdepth') });
  useRenderer(renderer);   // the KTX2 textures of the published models are transcoded for this GPU (gltf.ts)
  const coarse = matchMedia('(pointer: coarse)').matches || params.has('touch');
  // graphics quality (quality.ts): the player's choice, or what this device affords
  const device = globalThis.navigator as globalThis.Navigator & { deviceMemory?: number };
  const detected = detectTier({ gpu: gpuName(renderer.getContext()), coarse, memory: device.deviceMemory, cores: device.hardwareConcurrency });
  let quality: Choice = storedChoice(params.get('quality'));
  let tier: Tier = quality === 'auto' ? detected.tier : quality;
  let basePixelRatio = Math.min(devicePixelRatio, tierSpec(tier, coarse).pixelCap);
  renderer.setPixelRatio(basePixelRatio);
  renderer.setSize(innerWidth, innerHeight, false);   // the canvas is sized by CSS (always the whole screen)
  renderer.toneMapping = THREE.ACESFilmicToneMapping;
  renderer.toneMappingExposure = 1.0;
  renderer.shadowMap.enabled = params.get('shadows') !== '0';
  renderer.shadowMap.type = THREE.PCFShadowMap;
  // the shadow map is refreshed every second frame (frame loop): moving shadows lag 16 ms,
  // which nobody sees, and the shadow pass is a second render of everything near the player
  renderer.shadowMap.autoUpdate = false;
  renderer.shadowMap.needsUpdate = true;

  const scene = new THREE.Scene();
  const camera = new THREE.PerspectiveCamera(62, innerWidth / innerHeight, 0.3, 16000);
  // bloom and colour grading on the high tier (post.ts)
  let post: Post | undefined = tierSpec(tier, coarse).post ? new Post(renderer, scene, camera) : undefined;

  // sky; sun position, light colours and fog are driven by DayNight below
  const sky = new Sky();
  sky.scale.setScalar(8000);
  sky.renderOrder = 10;   // after the opaque scene: depth rejects the covered sky instead of shading it all
  // Sky pins its depth to the far plane with gl_Position.z = gl_Position.w, which is the near
  // plane under reversed depth (far is 0 there): pin it to 0 instead, or the sky covers the world
  if (renderer.capabilities.reversedDepthBuffer) {
    sky.material.vertexShader = sky.material.vertexShader.replace('gl_Position.z = gl_Position.w;', 'gl_Position.z = 0.0;');
  }
  const su = sky.material.uniforms;
  su.mieCoefficient.value = 0.004;
  su.mieDirectionalG.value = 0.82;
  scene.add(sky);
  const fog = new THREE.FogExp2(0xb7cad8, 0.000085);
  scene.fog = fog;

  const hemi = new THREE.HemisphereLight(0xcfe3f5, 0x9a8a6f, 2.1);
  scene.add(hemi);
  const sun = new THREE.DirectionalLight(0xfff1dc, 2.4);
  sun.castShadow = true;
  sun.shadow.mapSize.setScalar(tierSpec(tier, coarse).shadowMap);
  const S = 120;
  Object.assign(sun.shadow.camera, { left: -S, right: S, top: S, bottom: -S, near: 1, far: 1200 });
  sun.shadow.bias = -0.0004;
  sun.shadow.normalBias = 0.6;
  scene.add(sun, sun.target);

  // time of day: the game's cycle (cycle.ts: an hour of day, ten minutes of sunset, an hour of night, ten of dawn)
  // unless ?time=HH.H
  const clockStart: Partial<{ year: number; month: number; day: number; hours: number }> = {};
  // everybody shares the cycle; ?dev unlocks ?time= and the time keys for testing
  const devMode = params.has('dev');
  // shared map: server from the build (VITE_SYNC_URL) or ?sync=wss://…; ?sync=off keeps the edits on this device
  // the admin opens the game once with ?admin=<key>: the key stays in this browser, for that server only, and the
  // address is cleaned
  if (params.get('admin')) {
    if (syncUrl && syncUrl !== 'off') storeAdminKey(syncUrl, params.get('admin')!, officialSync);
    params.delete('admin');
    history.replaceState(null, '', location.pathname + (params.toString() ? `?${params}` : ''));
  }
  if (devMode && params.has('time')) clockStart.hours = Number(params.get('time'));
  const daynight = new DayNight(scene, sky, sun, hemi, renderer, fog, clockStart);
  // the sky's reflections in glass and metal on the high tier (skyenv.ts)
  let skyEnv: SkyEnvironment | undefined;
  const useSkyLight = (on: boolean) => {
    if (on && !skyEnv) skyEnv = new SkyEnvironment(renderer, sky, scene);
    else if (!on && skyEnv) { skyEnv.dispose(); skyEnv = undefined; }
  };
  useSkyLight(tierSpec(tier, coarse).ibl);
  // cascaded shadows on the high tier (cascades.ts): they replace the sun's single shadow map
  let cascades: Cascades | undefined;
  const useCascades = (on: boolean) => {
    if (on && !cascades && renderer.shadowMap.enabled) cascades = new Cascades(scene, camera, tierSpec(tier, coarse).shadowMap);
    else if (!on && cascades) { cascades.dispose(sun); cascades = undefined; }
    cascades?.resize(tierSpec(tier, coarse).shadowMap);
    renderer.shadowMap.needsUpdate = true;
  };
  useCascades(tierSpec(tier, coarse).cascades);
  relief.value = tierSpec(tier, coarse).relief ? 1 : 0;
  if (params.has('speed')) { daynight.cycle = false; daynight.speed = Number(params.get('speed')); }

  const world = await loadJSON<World>('world.json');
  const places = await loadJSON<Place[]>('places.json');
  const bindex = await loadJSON<BuildingIndex>('buildings.json');
  $('credits').textContent = world.attribution.join(' · ');

  loading.step('Terreno, ortofoto e mare');
  const terrain = new Terrain(world, renderer);
  terrain.night = daynight.night;
  await terrain.init();
  scene.add(terrain.group);

  const water = createWater(daynight.sunDir, daynight.horizon, (x, z) => terrain.heightAt(x, z));
  scene.add(water.mesh);

  const buildingStream = new Buildings(bindex, buildingMaterial(daynight.night));
  const buildings = buildingStream.group;
  scene.add(buildings);

  loading.step('Muri a secco, alberi e barche');
  const details = await loadJSON<DetailsIndex>('details.json');
  const wallMat = wallMaterial();
  const walls = new Walls(details, wallMat);
  const trees = new Trees(details);
  // the ferry GB Conte at its berth by Piazza Carlo Emanuele III: decks and stairs to walk, its berth dredged, and
  // no small boats moored where it lies
  const ferry = new Ferry();
  const ferryMesh = ferry.mesh(shipMesh);
  scene.add(ferryMesh);
  terrain.decks.set('ferry', ferry.floors);
  terrain.colliders.set('ferry', [...ferry.walls, ...ferry.circles]);
  terrain.addBasin(ferry.basin(), -5.5, 10);
  // the drivable boats at their berths round the port (moorings.ts: where the survey's boats lie, stern to the quay),
  // each with a passerella to the quay; the quays' edges are walls, open where the passerellas and the ferry's ramp land
  let boatDrive: GozzoDrive | undefined;
  scene.add(quayWall());
  terrain.addBasin(quayBasin(), -5.5, 2, 1.4);
  const pier = pierQuay();
  terrain.decks.set('quay-pier', pier);
  // the quays' edges over the sea, open under the passerellas lying on them (GozzoDrive: openings)
  const quayEdges = (open: Parameters<typeof cutEdges>[1]) =>
    terrain.colliders.set('quay-edges', cutEdges(QUAY_EDGES, open).map(([x0, z0, x1, z1]) => ({ x0, z0, x1, z1, top: 2.6 })));
  quayEdges([]);
  const boats = new Boats([]);
  // trawler, sailboat and speedboat by vinish.dev (CC BY 4.0), centre-console CC0: url, length, beam, deck, waterline
  const EXT: Record<Exclude<BoatType, 'gozzo'>, [string, number, number, number, number]> = {
    peschereccio: ['boats/fishing-boat.glb.b64', 11.9, 4.55, 1.5, 1.3],
    vela: ['boats/sailboat.glb.b64', 8.45, 2.8, 1.1, 1.85],
    motoscafo: ['boats/speedboat.glb.b64', 6.44, 2.3, 0.8, 0.55],
    console: ['boats/centre-console.glb.b64', 7.99, 2.57, 0.9, 0.5],
  };
  const drivable: DrivableBoat[] = MOORINGS.map((m, i) => {
    const at = { x: m.x, z: m.z, yaw: m.yaw };
    const b = m.type === 'gozzo' ? new Gozzo(at, m.quay, `gozzo-${i}`)
      : new ExternalBoat(`${m.type}-${i}`, at, ...EXT[m.type], m.quay);
    scene.add(b.group);
    terrain.decks.set(b.name, b.floors);
    terrain.colliders.set(b.name, [...b.walls, ...b.circles]);
    return b;
  });
  const gozzo = drivable.find((b) => b instanceof Gozzo)!;
  scene.add(walls.group, trees.group, boats.group);
  const heroes = new Heroes(wallMat, daynight.lamps);
  await heroes.init();
  scene.add(heroes.group);
  scene.add(propInstances.group);           // the detailed areas' library objects, drawn instanced (instances.ts)
  // the old low-poly LiDAR trees in front of Bar Napoleone duplicate the detailed ficus row: not drawn
  const napoleoneTrees = [{ x: 3430, z: -700, r: 25 }];
  trees.setExclusions([...heroes.exclusions, ...napoleoneTrees]);
  terrain.addRaises(heroes.heroes.flatMap((h) => h.raises ?? []));
  const planes = heroes.heroes.flatMap((h) => h.planes ?? []);
  terrain.addPlanes(planes);
  setWallCuts(planes.filter((p) => p.cut));
  setDeckCuts(heroes.heroes.flatMap((h) => h.deck_cut ?? []));
  for (const h of heroes.heroes) {
    // the porphyry walls along the road; the quay face to the sea stays open (swimmers climb out). Objects (railings,
    // lamps, benches...) get their colliders from the editor, which knows where they are now
    for (const p of h.props ?? []) {
      if (p.kind === 'wall' && p.pts && p.style === 'porphyry') terrain.colliders.addLine(p.pts.map(([x, z, , t]) => [x, z, t]));
    }
    const fixed: (Segment | Circle)[] = [];
    for (const t of h.trees) {
      fixed.push({ x: t.x, z: t.z, r: 0.3, top: t.y + 6 });                            // trunk
      if (h.benches && t.bench !== 0) fixed.push({ x: t.x, z: t.z, r: (t.bench ?? 3.3) + 0.25, top: t.y + 0.5 });   // ring bench
    }
    const props = h.props ?? [];
    props.forEach((p, i) => {                                                        // the chain between two bollards
      const next = props[i + 1];
      if (p.chain_to_next && next) fixed.push({ x0: p.x, z0: p.z, x1: next.x, z1: next.z, top: Math.max(p.y, next.y) + 0.8 });
    });
    for (const p of props) {
      if (p.kind !== 'flower_bed') continue;                                         // stone kerb of the bed, 0.45 m
      const rx = p.rx ?? 4, rz = p.rz ?? 3, n = 20;
      for (let k = 0; k < n; k++) {
        const a0 = (k / n) * Math.PI * 2, a1 = ((k + 1) / n) * Math.PI * 2;
        fixed.push({ x0: p.x + rx * Math.cos(a0), z0: p.z + rz * Math.sin(a0), x1: p.x + rx * Math.cos(a1), z1: p.z + rz * Math.sin(a1), top: p.y + 0.45 });
      }
    }
    terrain.colliders.set(`hero:${h.id}`, fixed);
  }
  for (const h of heroes.heroes) places.unshift({ name: h.name, x: h.x, z: h.z, y: 0, kind: 'piazza' });
  { const [x, , z] = ferry.spot('quay'); places.unshift({ name: 'Traghetto GB Conte', x, z, y: 0, kind: 'traghetto', yaw: ferry.at.yaw }); }
  const community = new Models(daynight.lamps);
  await community.init();
  // a model that replaces a generated building hides it in the client too, until a world release rebuilds
  // the buildings without it (the published world still has the old textured building under the model)
  buildingStream.hideBoxes = community.models.flatMap(modelHideBoxes);
  // a model that laid its own paving (Partenope's lungomare slab) cuts the hero ground paving under
  // it: that mesh follows the DTM and its asphalt poked through the flat slab in dark blotches
  setPavingCuts(community.models.flatMap(modelGroundCuts));
  scene.add(community.group);
  if (community.treeExclusions.length) trees.setExclusions([...heroes.exclusions, ...napoleoneTrees, ...community.treeExclusions]);
  for (const m of community.models) {                                                // walls and steps of the models
    if (m.interior) continue;   // interior collision is registered only while inside (interior.ts)
    const { segments, raises, decks } = modelShapes(m);
    if (segments.length) terrain.colliders.set(`model:${m.slug}`, segments);
    if (raises.length) terrain.addRaises(raises);
    if (decks.length) terrain.decks.set(`model:${m.slug}`, decks);
  }
  if (community.models.length) {
    $('credits').textContent += ' · Models: ' + community.models.map((m) => `${m.name} (${m.author}, ${m.license})`).join(', ');
  }
  const islandLamps = await loadLamps(daynight.lamps, [...heroes.exclusions, ...community.lampExclusions]);
  scene.add(islandLamps.group);
  // the parked cars (world/cars): loaded in the background, they appear when ready
  const fleet = new Fleet(terrain.colliders, daynight.lamps, coarse);
  fleet.ground = (x, z, y) => terrain.floorAt(x, z, y);
  scene.add(fleet.group);
  void fleet.init().catch((e) => console.warn('cars', e));
  // object editor (E / ✎) and the warm lights of the nearest lamps
  const editor = new Editor(scene, terrain, daynight.lamps, islandLamps, coarse);
  editorRef = editor;
  heroes.onBuilt = (g) => editor.register(g);
  editor.setColliders(terrain.colliders);
  buildingStream.colliders = terrain.colliders;
  trees.colliders = terrain.colliders;
  walls.colliders = terrain.colliders;   // dry-stone walls, fences and hedges of the loaded chunks
  // the others see the player once in the game (Entra), under the name confirmed on the start screen
  let entered = params.has('nointro');
  const sync = syncUrl && syncUrl !== 'off'
    ? new Sync(syncUrlForRoom(syncUrl, roomChoice), () => (entered ? startScreen.profile?.name ?? '' : ''), Editor.deviceId, officialSync) : undefined;
  syncCreated = !!sync;
  let peaceful = false;
  try { peaceful = localStorage.getItem('sanpietro-peaceful') === '1'; } catch { /* private mode */ }
  if (sync) {
    sync.peaceful = peaceful;
    sync.onWelcome = (room) => {
      if (roomChoice && room !== roomChoice) serverSay('Questo server non supporta ancora i server privati: sei sul globale');
      else if (room) serverSay(`Server privato ${showRoomCode(room)}: Y cambia l'orario per tutti`);
    };
  }
  if (sync) editor.connect(sync);
  editor.anchor = () => ({ x: player.pos.x, y: player.pos.y, z: player.pos.z,
    heading: character.enabled && character.thirdPerson && !player.fly ? character.heading : player.yaw });
  const lampLights = new LampLights(coarse ? 4 : 6, daynight.lamps);
  scene.add(lampLights.group);
  const faro = places.find((p) => p.kind === 'faro');
  if (faro) daynight.addLighthouse(faro.x, terrain.heightAt(faro.x, faro.z) + 26, faro.z);

  // ?near=R (tests and screenshots on slow machines): only what is within about R m of the start is loaded and drawn
  const near = Number(params.get('near')) || 0;
  if (near > 0) {
    terrain.radius = Math.max(2 * near, 300);
    Buildings.RADIUS = 800;                               // building chunks are 1 km: their centre can be 700 m away
    Heroes.LOAD = near; Heroes.DROP = 1.5 * near;
    Models.LOAD = near;
    walls.radius = 2 * near;
    trees.near = Math.min(trees.near, near); trees.far = trees.loadRadius = 2 * near; trees.shrubFar = near;
    camera.far = Math.max(4 * near, 1000);
    sky.scale.setScalar(0.9 * camera.far);               // the sky dome inside the shorter view
    camera.updateProjectionMatrix();
  }
  const player = new Player(camera, terrain, canvas);
  player.seaAt = (x, z) => water.heightAt(x, z);       // swimmers ride the swell
  // start: one of the five spawn points in Carloforte (combat.ts), at random among those with nobody near (or
  // ?x=&z=&yaw= for tests)
  const start = SPAWNS[pickSpawn([...(sync?.players.values() ?? [])].filter((p) => p.x !== undefined && !p.dead) as { x: number; z: number }[])];
  // where you left off last time on this device (unless ?x=&z= says otherwise)
  let saved: { x: number; z: number; yaw: number; pitch: number } | null = null;
  try { saved = JSON.parse(localStorage.getItem('sanpietro-last-pos') ?? 'null'); } catch { /* private mode */ }
  if (saved && (!Number.isFinite(saved.x) || !Number.isFinite(saved.z))) saved = null;
  const sx = Number(params.get('x') ?? saved?.x ?? start.x);
  const sz = Number(params.get('z') ?? saved?.z ?? start.z);
  terrain.update(sx, sz);
  walls.update(sx, sz);
  if (params.has('fly')) player.fly = true;
  // ?y= absolute height, ?above= metres above the ground (used by the contribution tools)
  const sy = params.has('y') ? Number(params.get('y')) : params.has('above') ? terrain.heightAt(sx, sz) + Number(params.get('above')) : undefined;
  player.place(sx, sz, Number(params.get('yaw') ?? saved?.yaw ?? (params.has('x') ? 1.9 : start.yaw)), sy);
  player.pitch = Number(params.get('pitch') ?? saved?.pitch ?? 0);
  // remember where you are, so closing and reopening the game brings you back to the same spot
  const savePos = () => {
    try {
      localStorage.setItem('sanpietro-last-pos', JSON.stringify(
        { x: Math.round(player.pos.x * 10) / 10, z: Math.round(player.pos.z * 10) / 10,
          yaw: Math.round(player.yaw * 1000) / 1000, pitch: Math.round(player.pitch * 1000) / 1000 }));
    } catch { /* private mode */ }
  };
  setInterval(savePos, 2000);
  addEventListener('pagehide', savePos);
  document.addEventListener('visibilitychange', () => { if (document.hidden) savePos(); });
  // third-person character (GTA-style); ?fp starts in first person
  const character = new Character(player, camera, terrain);
  scene.add(character.root);
  if (params.has('fp')) character.thirdPerson = false;
  // the character confirmed on the start screen (with ?nointro, the one of this device, or the first)
  let wornId: string | undefined;
  wear = () => {
    if (!wanted || wanted === wornId) return;
    const c = characterById(wornId = wanted);
    const w: Promise<unknown> = wearing = character.load(modelOf(c.id)).then((ok) => (!ok && !lite ? character.load(characterUrl(c.lite)) : ok));
    worn = false;
    readyToEnter();
    void w.then(() => { if (w === wearing) { worn = true; readyToEnter(); } });
  };
  wear();
  $('credits').textContent += ' · Characters: Grab3D (CC0)';
  // what is visible from the start point first; the rest streams in while playing (frame loop)
  loading.step('Edifici, piazze e personaggi intorno a te');
  const groundAt = () => player.pos.y - terrain.heightAt(player.pos.x, player.pos.z);
  await Promise.all([buildingStream.update(player.pos.x, player.pos.z, groundAt()),
    heroes.update(player.pos.x, player.pos.z, camera), community.update(player.pos.x, player.pos.z)]);

  // HUD, places menu
  const hud = $('hud');
  const placeEl = $('place');
  const clockEl = $<HTMLButtonElement>('clock');
  const clockIconEl = $('clock-icon');
  const clockTimeEl = $('clock-time');
  const pause = $('pause');
  const menu = $('places');
  // the big map (M, a click on the minimap, 🗺 on phones), with the places list beside it
  const orthoTiles = new OrthoTiles(world);
  const bigmap = new BigMap(orthoTiles);
  const playersEl = document.createElement('section');
  playersEl.id = 'players';
  bigmap.panel.append(playersEl, menu);
  const heading = () => (character.enabled && character.thirdPerson && !player.fly ? character.heading : player.yaw);
  hud.hidden = !params.has('hud');
  // the FPS counter (fps.ts): on by default, P or the FPS button on phones turns it off, remembered
  const fpsCounter = new FpsCounter($('fps'));
  const toggleFps = () => {
    const on = fpsCounter.toggle();
    const b = document.getElementById('t-fps');
    if (b) b.textContent = on ? 'FPS Contatore FPS: sì' : 'FPS Contatore FPS: no';
    b?.classList.toggle('active', on);
    b?.setAttribute('aria-pressed', String(on));
    return on;
  };
  const touch = isTouch();
  // (refused without a click or a key, e.g. after Esc: the pause card stays, a click locks)
  const lock = () => { if (!touch) void Promise.resolve(canvas.requestPointerLock()).catch(() => undefined); };
  loading.done();
  islandReady = true;
  readyToEnter();
  startScreen.onEnter = () => {
    if (entered) return;
    entered = true;
    enteredGame = true;
    startScreen.enter();
    serverBar.hide();
    sync?.hello();                                          // now the others see the player come in
    showMe();
    gunAudio.resume();
    drive?.audio.resume();
    if (touch) enterLandscape(); else lock();
  };
  if (params.has('nointro')) startScreen.hide();
  // the pause card (Esc on desktop): the player's name and character, the keys; to change them, leave the game
  const showMe = () => {
    const p = startScreen.profile;
    if (!p) return;
    const c = characterById(p.character);
    $('p-me').innerHTML = `<img src="${characterThumb(c)}" alt=""> <b></b> <small>${c.name}</small>`;
    $('p-me').querySelector('b')!.textContent = p.name;
  };
  const keys = document.getElementById('keys') as HTMLTemplateElement | null;
  if (keys) $('p-keys').appendChild(keys.content.cloneNode(true));
  pause.addEventListener('click', (e) => { const el = e.target as HTMLElement;
    if (touch && (el === pause || el.id === 'p-close')) { pause.hidden = true; return; }   // ⚙ settings, closed by ✕ or outside
    if (el.id !== 'p-home' && !el.closest('#pad-settings,#p-server,#p-social,#p-touch')) { gunAudio.resume(); drive?.audio.resume(); lock(); } });
  $('p-home').addEventListener('click', () => { askStartScreen(); location.reload(); });
  const pauseTitle = pause.querySelector('h1')!;
  document.addEventListener('pointerlockchange', () => {
    pause.hidden = !entered || !!document.pointerLockElement || !menu.hidden || editor.catalog.isOpen;
    if (!pause.hidden) renderPause();
    if (document.pointerLockElement) pauseTitle.textContent = 'Pausa';
  });
  // the editor's catalogue: the mouse is freed to pick an object, then taken back (if the browser refuses, the
  // pause card asks for a click as usual)
  editor.onCatalog = (open) => {
    if (touch) return;
    if (open) { if (document.pointerLockElement) document.exitPointerLock(); return; }
    void Promise.resolve(canvas.requestPointerLock()).catch(() => {
      pause.hidden = !entered || !!document.pointerLockElement || !menu.hidden;
      if (!pause.hidden) renderPause();
    });
  };
  const esc = (t: string) => t.replace(/[&<>"]/g, (c) => `&#${c.charCodeAt(0)};`);
  menu.innerHTML = '<h2>Luoghi</h2><p class="nav-help">🧭 Tocca un punto sulla mappa, o 📍 accanto a un luogo, per impostare la destinazione del navigatore. Il nome teletrasporta, come sempre.</p><input id="q" placeholder="Cerca…" autocomplete="off">' +
    places.map((p, i) => `<div class="place-row"><button data-i="${i}">${esc(p.name)} <small>${esc(p.kind ?? '')}</small></button><button data-nav="${i}" class="place-nav" title="Imposta come destinazione" aria-label="Imposta ${esc(p.name)} come destinazione">📍</button></div>`).join('') +
    `<p class="cred">${esc($('credits').textContent ?? '')}</p>`;
  const q = menu.querySelector<HTMLInputElement>('#q')!;
  q.addEventListener('input', () => {
    const term = q.value.toLowerCase();
    menu.querySelectorAll<HTMLElement>('.place-row').forEach((r) => { r.hidden = !r.textContent!.toLowerCase().includes(term); });
  });
  let cancelEmote: (standUp?: boolean) => void = () => {};
  const teleport = (p: Place) => {
    cancelEmote(false);
    // buildings: stand 30 m south of them, looking north; other places: on the spot
    const dz = p.kind === 'edificio' ? 30 : 0;
    terrain.update(p.x, p.z + dz);
    player.place(p.x, p.z + dz, p.yaw ?? 0);
  };
  menu.addEventListener('click', (e) => {
    const b = (e.target as HTMLElement).closest('button');
    if (!b) return;
    if (b.dataset.nav !== undefined) {
      const p = places[Number(b.dataset.nav)];
      void nav?.setDestination(p.x, p.z, p.name);
      closeMap();
      return;
    }
    teleport(places[Number(b.dataset.i)]);
    closeMap();
  });
  // the players online, in the map's side panel: who, how far, Raggiungi (teleport just behind them)
  const renderPlayers = () => {
    const list = sync ? [...sync.players.values()] : [];
    const dist = (p: (typeof list)[number]) => p.x === undefined || p.z === undefined ? Infinity
      : Math.hypot(p.x - player.pos.x, p.z - player.pos.z);
    list.sort((a, b) => dist(a) - dist(b));
    const server = roomChoice ? `🔒 Privato ${showRoomCode(roomChoice)}` : '🌍 Globale';
    playersEl.innerHTML = `<h2>Giocatori online (${list.length + (sync?.connected ? 1 : 0)})</h2><p class="srv">${server}${sync && !sync.connected ? ' · connessione…' : ''}</p>` +
      (!sync ? '<p class="none">Multiplayer non attivo</p>'
        : !list.length ? '<p class="none">Nessun altro giocatore online. Invita un amico con un server privato (pausa).</p>'
        : list.map((p) => {
            const d = dist(p);
            const can = Number.isFinite(d) && !p.dead && !drive?.busy;
            return `<div class="prow"><span class="dot" style="background:${playerColor(p.id)}">${esc(initials(p.name))}</span>` +
              `<span class="pname">${esc(p.name)}${p.peace ? ' 🕊' : ''}${p.dead ? ' 💀' : ''}</span>` +
              `<span class="pdist">${Number.isFinite(d) ? formatDistance(d) : '…'}</span>` +
              `<button type="button" data-player="${esc(p.id)}" ${can ? '' : 'disabled'}>Raggiungi</button></div>`;
          }).join(''));
  };
  playersEl.addEventListener('click', (e) => {
    const b = (e.target as HTMLElement).closest('button');
    const p = b?.dataset.player ? sync?.players.get(b.dataset.player) : undefined;
    if (!p || p.x === undefined || p.z === undefined || p.dead) return;
    const h = p.h ?? 0;
    teleport({ name: p.name, x: p.x + Math.sin(h) * 3, z: p.z + Math.cos(h) * 3, y: 0, yaw: h });
    closeMap();
    chat?.add(`Sei da ${p.name}`);
  });
  // a tap on the big map sets the destination there (named after the nearest place, when close)
  bigmap.onPick = (x, z) => {
    let name = 'Punto sulla mappa', bd = 150 * 150;
    for (const p of places) {
      const d = (p.x - x) ** 2 + (p.z - z) ** 2;
      if (d < bd) { bd = d; name = p.name; }
    }
    void nav?.setDestination(x, z, name);
    closeMap();
  };
  // open: the cursor is freed to move and zoom the map; closed: back in the game (the pause card if the pointer
  // cannot be locked at once, as after Esc)
  const openMap = () => {
    if (!entered || bigmap.isOpen) return;
    bigmap.open(player.pos.x, player.pos.z, heading());
    renderPlayers();
    menu.hidden = false;
    if (!touch) document.exitPointerLock();
    pause.hidden = true; q.value = ''; q.dispatchEvent(new Event('input'));
  };
  const closeMap = () => {
    if (!bigmap.isOpen) return;
    bigmap.close();
    menu.hidden = true;
    if (!touch) pause.hidden = false;
    lock();
  };
  bigmap.onClose = closeMap;
  const toggleMenu = () => (bigmap.isOpen ? closeMap() : openMap());
  // time of day, shared: the cycle, or the hour fixed by the admin (button ☀ on phones, key Y on desktop).
  // On top of it, each player's own choice (time-mode.ts): the 🌓/☀️/🌙 symbol beside the HUD clock, or key O,
  // cycles shared cycle -> day -> night for this device only, remembered between sessions.
  const modes: [string, number | null][] = [['Giorno (11:00)', 11], ['Tramonto (18:00)', 18], ['Notte (22:00)', 22], ['Ciclo (1 h giorno, 1 h notte)', null]];
  let mode = -1;
  let sharedHours: number | null = clockStart.hours ?? null;   // null: the shared cycle
  let sharedSpeed = params.has('speed') ? Number(params.get('speed')) : 1;
  // ?dev with ?time=/?speed= is for testing: it wins over the remembered choice for this visit
  let timePref: TimePreference = devMode && (params.has('time') || params.has('speed')) ? 'auto' : loadTimePreference();
  let timeBlend = false;   // easing toward the chosen hour (a short sunset/dawn, not a jump)
  const marks = sunMarks();
  const sharedTarget = () => sharedHours ?? cycleAt(Date.now(), marks).hours;
  const applyShared = () => {
    if (sharedHours === null) daynight.cycle = true;
    else { daynight.cycle = false; daynight.setHours(sharedHours); daynight.speed = sharedSpeed; }
  };
  const applyTimePref = (instant = false) => {
    const h = inPrivate() ? null : preferenceHours(timePref);
    if (h === null && instant) { timeBlend = false; applyShared(); return; }
    daynight.cycle = false; daynight.speed = 0;
    if (instant && h !== null) { daynight.setHours(h); timeBlend = false; }
    else timeBlend = true;
  };
  const inPrivate = () => roomChoice !== null;
  const showTimePref = () => {
    if (inPrivate()) {
      clockIconEl.textContent = sharedHours === null ? '🌓' : sharedHours >= 20 || sharedHours < 6 ? '🌙' : '☀️';
      clockEl.title = 'Ora del server privato: tocca per cambiarla per tutti (ciclo, giorno, tramonto, notte)';
      clockEl.setAttribute('aria-label', clockEl.title);
      return;
    }
    const { icon, label } = TIME_MODES[timePref];
    const next = TIME_MODES[nextTimePreference(timePref)].label.toLowerCase();
    clockIconEl.textContent = icon;
    clockEl.title = `Ora per te: ${label.toLowerCase()}. Tocca per ${next}`;
    clockEl.setAttribute('aria-label', `Ora per te: ${label}. Tocca per ${next}. Cambia solo la tua vista`);
  };
  const dayNightBtn = document.createElement('button');
  dayNightBtn.id = 'p-daynight'; dayNightBtn.type = 'button';
  const showDayNightBtn = () => {
    dayNightBtn.textContent = inPrivate() ? `${clockIconEl.textContent} Ora per tutti` : `${TIME_MODES[timePref].icon} Ora per te: ${TIME_MODES[timePref].label}`;
  };
  const toggleTimePref = () => {
    if (inPrivate()) { chat?.add(`Ora per tutti: ${cycleTime()}`); return; }
    timePref = nextTimePreference(timePref);
    storeTimePreference(timePref);
    showTimePref();
    applyTimePref();
    chat?.add(`Ora per te: ${TIME_MODES[timePref].label} (solo per te)`);
  };
  clockEl.addEventListener('click', (e) => { toggleTimePref(); (e.currentTarget as HTMLButtonElement).blur(); });
  dayNightBtn.addEventListener('touchend', (e) => { e.preventDefault(); toggleTimePref(); showDayNightBtn(); });
  showDayNightBtn();
  showTimePref();
  applyTimePref(true);
  const setSharedTime = (h: number | null, speed = 0) => {
    sharedHours = h; sharedSpeed = speed;
    if ((timePref === 'auto' || inPrivate()) && !timeBlend) applyShared();
    showTimePref();
  };
  const cycleTime = () => {
    mode = (mode + 1) % modes.length;
    const [label, h] = modes[mode];
    if (sync && !devMode) sync.setTime(h === null ? 'real' : 'fixed', h ?? undefined);   // for everybody (admin)
    else setSharedTime(h);
    return label;
  };
  // the shared time of day comes from the server: the cycle, or the hour fixed by the admin
  if (sync && !devMode) {
    sync.onTime = (m, h) => setSharedTime(m === 'fixed' && h !== undefined ? h : null);
    sync.onTime(sync.time.mode, sync.time.hours);
  }
  // only the admin (or ?dev) changes the shared time: key Y, ☀ on phones. Everybody changes their own: key O, the clock symbol
  const canSetTime = () => devMode || !!sync?.admin || inPrivate();
  addEventListener('keydown', (e) => {
    if (e.target instanceof HTMLInputElement || e.target instanceof HTMLTextAreaElement || e.repeat) return;
    if (e.code === 'KeyY' && canSetTime()) chat?.add(`Ora per tutti: ${cycleTime()}`);
    else if (e.code === 'KeyO') toggleTimePref();
  });
  if (touch) {
    setupTouch(player, canvas, toggleMenu, (() => (canSetTime() ? cycleTime() : '')) as () => string,
      () => character.toggleView(), { toggle: toggleFps, enabled: fpsCounter.enabled },
      () => { pauseTitle.textContent = 'Impostazioni'; pause.hidden = false; showDayNightBtn(); });
    // the rest of the old top row goes into ⚙ too: day/night (the clock itself is display-only on phones)
    // and the object editor's ✎, which closes the card when it opens the editor
    toSettings(dayNightBtn);
    const editBtn = document.getElementById('t-edit') as HTMLButtonElement | null;
    if (editBtn) { toSettings(editBtn, '✎ Modifica oggetti'); editBtn.addEventListener('touchend', () => { pause.hidden = true; }); }
    const flyBtn = document.getElementById('t-fly');
    flyBtn?.addEventListener('touchend', () => { pause.hidden = true; });   // flying starts at once, card away
  }
  const showAdmin = () => { const b = document.getElementById('t-time'); if (b && canSetTime()) b.hidden = false; };
  showAdmin();
  if (sync) sync.onAdmin = () => { showAdmin(); chat?.add('Sei l’admin: Y (☀ nelle impostazioni sul telefono) cambia giorno e notte per tutti'); };
  showAdmin();   // in a private server the ☀ button is everybody's

  // multiplayer: the other players, what they carry, the chat
  const others = new RemotePlayers();
  others.useCars(fleet, daynight.lamps);
  scene.add(others.group);
  // the NPCs (npc.ts): Paolino in front of the ferry, the same for everybody; solid, like a person standing there
  const npcs = new Npcs(ferry, (x, z) => terrain.heightAt(x, z));
  scene.add(npcs.group);
  for (const s of npcs.spots()) terrain.colliders.set(`npc:${s.x},${s.z}`, [{ x: s.x, z: s.z, r: 0.35, top: s.y + 1.8 }]);
  // the shoot-out: a pistol in everybody's hand, health, shots seen and heard, born again at a spawn point
  const shotFx = new ShotFx(), gunAudio = new GunAudio();
  scene.add(shotFx.group);
  let drive: Driving | undefined;
  let nav: Navigator | undefined;
  let gamepads: Gamepads | undefined;
  const gunplay = new Gunplay({
    player, character, camera, world: terrain, fx: shotFx, audio: gunAudio, others, touch,
    busy: () => editor.active || !menu.hidden || !!editor.carryInfo() || !!drive?.busy,
    onUse: () => cancelEmote(true),
    net: sync ? {
      get id() { return sync.id; },
      shot: (o, e, hit) => sync.shot(o, e, hit),
      respawn: () => sync.respawn(),
      reload: () => sync.reload(),
      others: () => [...sync.players.values()].filter((p) => p.x !== undefined && !p.dead) as { x: number; z: number }[],
    } : undefined,
  });
  // cars: steal one (F by one of its front doors), drive it, leave it (car/drive.ts)
  drive = new Driving({
    player, character, camera, scene, fleet, touch, lamps: daynight.lamps,
    world: { ground: (x, z, y) => terrain.floorAt(x, z, y), push: (x, z, y, r) => terrain.colliders.push(x, z, y, r), sea: (x, z) => water.heightAt(x, z) },
    ray: (x0, z0, y0, x1, z1, y1) => terrain.ray(x0, z0, y0, x1, z1, y1),
    heightAt: (x, z) => terrain.heightAt(x, z),
    blocked: () => editor.active || !menu.hidden || !!editor.carryInfo() || bigmap.isOpen,
    dead: () => gunplay.dead,
    onBump: (strength) => gamepads?.rumble(strength, 150),
    autopilot: (manual, dt) => nav?.driveControls(manual, dt) ?? null,
    left: sync ? (c) => sync.leftCar(c) : undefined,
    // passengers (car/seats.ts): who drives what, and the server assigns the seats
    others: sync ? () => [...sync.players.values()] : undefined,
    seat: sync ? (car) => sync.seatRequest(car) : undefined,
    online: sync ? () => sync.connected : undefined,
  });
  const driving = drive;
  // Via Caprera 51a: F by the doors enters Danilo's room, F by its door leaves (interior.ts)
  const interior = new CapreraInterior({ player, models: community, scene, touch, terrain, character,
    outside: () => [terrain.group, buildings, walls.group, trees.group, heroes.group, propInstances.group, islandLamps.group, fleet.group] });
  boatDrive = new GozzoDrive(drivable, {
    player, camera, heightAt: (x, z) => terrain.heightAt(x, z),
    sync: (b) => { terrain.decks.set(b.name, b.floors); terrain.colliders.set(b.name, [...b.walls, ...b.circles]); },
    // ashore: the ground and the big pier's quay deck (not the boats' decks)
    quayAt: (x, z) => pier.reduce((y, s) => (onSurface(s, x, z) ? Math.max(y, surfaceY(s, x, z)) : y), terrain.heightAt(x, z)),
    openings: quayEdges,
    // a boat left somewhere: kept there for everybody, as the cars are
    left: (b) => sync?.leftBoat({ id: b.name, x: Math.round(b.at.x * 100) / 100, z: Math.round(b.at.z * 100) / 100,
      yaw: Math.round(b.at.yaw * 1000) / 1000 }),
  });
  // Paolino's race (mission.ts): talk to him by the ferry, statue -> La Caletta against the clock
  const race = new RaceMission({
    scene,
    npcSpot: () => npcs.spots()[0],
    player: () => ({ x: player.pos.x, z: player.pos.z }),
    car: () => {
      if (!driving.driving || !driving.car) return null;
      const [x, z] = driving.car.centre();
      return { x, z, speed: driving.car.speed };
    },
    heightAt: (x, z) => terrain.heightAt(x, z),
    restartCar: (x, z, yaw) => driving.teleport(x, z, yaw),
    startCar: (x, z, yaw) => driving.raceStart(x, z, yaw),
    navTo: (x, z, name) => { nav?.setAutopilotBlocked(true); void nav?.setDestination(x, z, name); },
    navOff: () => { nav?.cancel(); nav?.setAutopilotBlocked(false); },
  });
  gunplay.peaceful = peaceful;
  // the navigator (navigator.ts): destination from the map/places, route line on the ground, autopilot
  nav = new Navigator({
    scene,
    heightAt: (x, z) => terrain.heightAt(x, z),
    context: () => {
      const car = driving.car;
      const seat = bigmap.isOpen || !pause.hidden ? 'none' as const
        : driving.driving ? 'driver' as const
        : driving.ride ? 'passenger' as const
        : !driving.busy && !player.fly && player.mode === 0 && !gunplay.dead ? 'foot' as const : 'none' as const;
      const centre = seat === 'driver' && car ? car.centre() : [player.pos.x, player.pos.z] as [number, number];
      return {
        x: centre[0], z: centre[1],
        yaw: seat === 'driver' && car ? car.yaw : player.yaw,
        seat,
        speed: car?.speed ?? 0,
        manual: player.manualMove,
        impact: car && car.impactT < 0.05 ? car.impact : 0,
      };
    },
    obstacles: () => {
      const out: { x: number; z: number; kind: 'person' | 'parked' | 'moving'; yaw?: number }[] = [];
      for (const o of sync ? [...sync.players.values()] : []) {
        if (o.car && o.car.id !== driving.parked?.id) out.push({ x: o.car.x, z: o.car.z, kind: 'moving', yaw: o.car.yaw });
        else if (!o.car && !o.ride && o.x !== undefined && o.z !== undefined && !o.dead) out.push({ x: o.x, z: o.z, kind: 'person' });
      }
      for (const c of fleet.cars) {
        if (c.id === driving.parked?.id) continue;
        if (Math.abs(c.x - player.pos.x) > 45 || Math.abs(c.z - player.pos.z) > 45) continue;
        const at = fleet.where(c.id);
        if (at) out.push({ x: at.x, z: at.z, kind: 'parked', yaw: at.yaw });
      }
      return out;
    },
    walk: (yaw) => { player.navYaw = yaw; },
    say: (msg) => chat?.add(msg),
  });
  gunplay.onBorn = (where) => { terrain.update(player.pos.x, player.pos.z); walls.update(player.pos.x, player.pos.z); chat?.add(`Sei rinato: ${where}`); };
  chat = sync ? new Chat(touch) : undefined;
  if (sync && chat) {
    let greeted = false;
    sync.onPlayers = (list) => {
      others.set(list);
      if (!greeted && sync.connected) { greeted = true;
        chat.add(roomChoice ? `Server privato ${showRoomCode(roomChoice)} · codice per gli amici` : 'Server globale');
        chat.add(list.length ? `Online: ${list.map((p) => p.name).join(', ')}` : 'Sei l’unico online per ora'); }
    };
    sync.onJoin = (p) => { others.add(p); chat.add(`${p.name} è entrato`); };
    sync.onLeave = (p) => { others.remove(p.id); editor.remoteCarry(p.id, null); chat.add(`${p.name} è uscito`); };
    sync.onPose = (id, p) => { others.pose(id, p); editor.remoteCarry(id, p.carry); };
    sync.onChat = (name, text) => chat.add(text, name);
    // the others' shots: recoil, flash and tracer from their gun, the bang (later and duller far away)
    sync.onShot = (id, o, e, hit) => {
      const from = others.fired(id) ?? new THREE.Vector3(...o), to = new THREE.Vector3(...e);
      shotFx.shot(from, to, hit ? 'player' : 'world');
      const rel = from.clone().sub(camera.position), right = new THREE.Vector3(1, 0, 0).applyQuaternion(camera.quaternion);
      gunAudio.bang(rel.length(), rel.normalize().dot(right));
    };
    sync.onHp = (id, hp, by) => { others.setHp(id, hp); gunplay.onHp(id, hp, by); };
    sync.onKill = (id, by, part) => { others.setDead(id, true); gunplay.onKill(id, by, part); };
    sync.onSpawn = (id, i) => { others.setDead(id, false); gunplay.onSpawn(id, i); };
    sync.onReload = (id) => others.reloading(id);
    // cars the players left about the island (all of them on connecting): there, with their window broken
    sync.onCars = (list, full) => { const l = list.filter((c) => c.id !== driving.parked?.id); if (full) fleet.resetLeft(l); else fleet.placeLeft(l); };
    // the boats the players left somewhere (all of them on connecting, maybe while the island was loading)
    sync.onBoats = (list, full) => boatDrive?.place(list, full);
    boatDrive.place([...sync.boats.values()], true);
    // the server's answer to a request for a passenger seat
    sync.onSeat = (ok, car, seat, why) => driving.seatAck(ok, car, seat, why);
    chat.onSend = (t) => sync.chat(t);
    if (sync.connected) sync.onPlayers([...sync.players.values()]);   // already connected while loading
  }
  // proximity voice: T on desktop, 🎤 on phones
  const voice = sync ? new Voice(sync, (id) => others.head(id), camera, () => player.pos) : undefined;
  if (voice) {
    voice.onMessage = (m) => chat?.add(m);
    voice.onPose = (id, raw) => { const p = peerPose(raw, sync?.players.get(id)); if (p) others.pose(id, p); };
    addEventListener('keydown', (e) => { if (e.code === 'KeyT' && !devMode && !(e.target instanceof HTMLInputElement)) voice.toggle().then(() => micBtn?.classList.toggle('active', voice.enabled)); });
  }
  let micBtn: HTMLButtonElement | undefined;
  (window as unknown as { sanpietro: unknown }).sanpietro = { voice, sync, daynight, editor };   // for the browser console and tests
  if (voice && touch) {
    micBtn = document.createElement('button'); micBtn.id = 't-mic';
    micBtn.addEventListener('touchend', (e) => { e.preventDefault(); voice.toggle().then(() => {
      micBtn!.classList.toggle('active', voice.enabled);
      micBtn!.textContent = voice.enabled ? '🎤 Microfono: sì' : '🎤 Microfono: no';
    }); });
    toSettings(micBtn, '🎤 Microfono: no');
  }
  // emotes (B or 😀, keys 1-4): wave, point, sit (on a bench or chair nearby, else on the ground), dance;
  // the others see them through the pose (e/q). Moving, aiming, driving, editing or dying cancels.
  type EmoteKind = 'wave' | 'point' | 'sit' | 'dance';
  let emote: { id: EmoteId; seq: number; until: number; seat?: { exitX: number; exitZ: number; heading: number } } | null = null;
  let emoteSeq = 0;
  const ringSeat = () => {
    // the ring benches round the trees of Piazza della Repubblica (hero.ts): sit facing out, anywhere round
    const occupied = [...(sync?.players.values() ?? [])].filter((p) => p.e === EMOTES.sit && p.x !== undefined)
      .map((p) => ({ x: p.x!, z: p.z! }));
    let best: { x: number; y: number; z: number; heading: number; exitX: number; exitZ: number } | undefined, bd = 1.8;
    for (const h of heroes.heroes) {
      if (!h.benches) continue;
      for (const t of h.trees) {
        if (!t.bench) continue;
        const a = Math.atan2(player.pos.z - t.z, player.pos.x - t.x);
        const sx = t.x + Math.cos(a) * t.bench, sz = t.z + Math.sin(a) * t.bench;
        const d = Math.hypot(sx - player.pos.x, sz - player.pos.z);
        if (d >= bd || occupied.some((o) => Math.hypot(o.x - sx, o.z - sz) < 0.5)) continue;
        bd = d;
        best = { x: sx, y: t.y, z: sz, heading: Math.atan2(-Math.cos(a), -Math.sin(a)),
          exitX: t.x + Math.cos(a) * (t.bench + 0.9), exitZ: t.z + Math.sin(a) * (t.bench + 0.9) };
      }
    }
    return best;
  };
  const startEmote = (kind: EmoteKind) => {
    if (!entered || gunplay.dead || driving.busy || editor.active || editor.carryInfo() || player.fly
      || player.mode !== Mode.Ground || character.moveSpeed > 0.6) return;
    if (emote && ((kind === 'sit' && (emote.id === EMOTES.sit || emote.id === EMOTES.sitGround))
      || (kind === 'dance' && emote.id === EMOTES.dance))) { cancelEmote(true); return; }
    cancelEmote(true);
    let id: EmoteId = EMOTES[kind];
    let seat: { exitX: number; exitZ: number; heading: number } | undefined;
    if (kind === 'sit') {
      const occupied = [...(sync?.players.values() ?? [])].filter((p) => p.e === EMOTES.sit && p.x !== undefined)
        .map((p) => ({ x: p.x!, z: p.z! }));
      const anchor = editor.nearestSeat(player.pos.x, player.pos.z, occupied) ?? ringSeat();
      if (anchor) {
        id = EMOTES.sit;
        seat = anchor;
        player.pos.set(anchor.x, anchor.y + 1.7, anchor.z);
        player.seated = true;
        character.heading = anchor.heading;
      } else id = EMOTES.sitGround;
    }
    if (!seat) character.heading = player.yaw;
    emoteSeq = (emoteSeq + 1) % 1_000_000;
    const dur = EMOTE_DURATIONS[id];
    emote = { id, seq: emoteSeq, until: dur ? performance.now() / 1000 + dur : Infinity, seat };
    character.animator?.setEmote(id, emoteSeq, 0);
    gunplay.emoteActive = true;
  };
  cancelEmote = (standUp = true) => {
    if (!emote) return;
    const seat = emote.seat;
    emote = null;
    gunplay.emoteActive = false;
    character.animator?.setEmote(null);
    if (player.seated) {
      player.seated = false;
      if (standUp && seat) player.place(seat.exitX, seat.exitZ, seat.heading);
    }
  };
  const updateEmote = () => {
    if (!emote) return;
    if (performance.now() / 1000 >= emote.until || gunplay.dead || driving.busy || editor.active || editor.carryInfo()
      || player.fly || player.mode !== Mode.Ground || character.moveSpeed > 0.8
      || Math.hypot(player.stick.x, player.stick.y) > 0.35 || Math.hypot(player.padStick.x, player.padStick.y) > 0.35) {
      cancelEmote(true);
      return;
    }
    character.animator?.setEmote(emote.id, emote.seq);
    if (character.animator && 'emotePitch' in character.animator) character.animator.emotePitch = player.pitch;
  };
  const takePhoto = () => {
    renderer.render(scene, camera);   // the HUD is DOM, so the canvas is the clean picture
    canvas.toBlob((blob) => {
      if (!blob) return;
      const a = document.createElement('a');
      a.href = URL.createObjectURL(blob);
      a.download = `sanpietro-${new Date().toISOString().slice(0, 19).replace(/[:T]/g, '-')}.png`;
      a.click();
      setTimeout(() => URL.revokeObjectURL(a.href), 5000);
      chat?.add('Foto salvata 📷');
    }, 'image/png');
  };
  const bugs = bugPanel(syncUrl && syncUrl !== 'off' ? httpBase(syncUrl) : undefined, () => {
    renderer.render(scene, camera);
    const c = document.createElement('canvas');
    const scale = Math.min(1, 960 / canvas.width);
    c.width = Math.round(canvas.width * scale); c.height = Math.round(canvas.height * scale);
    c.getContext('2d')!.drawImage(canvas, 0, 0, c.width, c.height);
    return c.toDataURL('image/jpeg', 0.72);
  }, () => ({ x: player.pos.x, z: player.pos.z, yaw: player.yaw, hours: daynight.clock.hours, name: startScreen.profile?.name ?? '' }),
  (m) => chat?.add(m));
  const setPeaceful = (on: boolean) => {
    peaceful = on;
    gunplay.peaceful = on;
    sync?.setPeaceful(on);
    try { localStorage.setItem('sanpietro-peaceful', on ? '1' : '0'); } catch { /* private mode */ }
    chat?.add(on ? '🕊 Modalità pacifica: non spari e nessuno può spararti' : 'Modalità pacifica spenta');
    renderPause();
  };
  const emoteMenu = document.createElement('div');
  emoteMenu.id = 'emote-menu';
  emoteMenu.hidden = true;
  emoteMenu.innerHTML = [['wave', '👋 Saluta'], ['point', '👉 Indica'], ['sit', '🪑 Siediti'], ['dance', '💃 Balla'],
    ['photo', '📷 Foto'], ['peace', '🕊 Pacifico'], ['bug', '🐞 Segnala']]
    .map(([k, label]) => `<button type="button" data-emote="${k}">${label}</button>`).join('');
  document.body.appendChild(emoteMenu);
  const toggleEmoteMenu = (show?: boolean) => { emoteMenu.hidden = show === undefined ? !emoteMenu.hidden : !show; };
  emoteMenu.addEventListener('click', (e) => {
    const b = (e.target as HTMLElement).closest('button');
    if (!b) return;
    toggleEmoteMenu(false);
    if (b.dataset.emote === 'bug') { if (document.pointerLockElement) document.exitPointerLock(); bugs.open(); return; }
    if (b.dataset.emote === 'photo') takePhoto();
    else if (b.dataset.emote === 'peace') setPeaceful(!peaceful);
    else startEmote(b.dataset.emote as EmoteKind);
    if (!touch) lock();
  });
  if (touch) {
    const b = document.createElement('button');
    b.id = 't-emote';
    b.addEventListener('touchend', (e) => { e.preventDefault(); pause.hidden = true; toggleEmoteMenu(true); });
    toSettings(b, '😀 Emote e foto');
  }
  addEventListener('keydown', (e) => {
    if (!entered || e.target instanceof HTMLInputElement || e.target instanceof HTMLTextAreaElement || e.repeat) return;
    if (e.code === 'KeyB') toggleEmoteMenu();
    else if (e.code === 'Digit1') startEmote('wave');
    else if (e.code === 'Digit2') startEmote('point');
    else if (e.code === 'Digit3') startEmote('sit');
    else if (e.code === 'Digit4') startEmote('dance');
    else if (emote && ['KeyW', 'KeyA', 'KeyS', 'KeyD', 'Space', 'KeyC', 'KeyF', 'KeyE'].includes(e.code)) cancelEmote(true);
  });

  // the pause card's server and social controls: same choices as the loading bar, plus the private
  // server's time, the peaceful toggle and the graphics quality
  let setQuality: (c: Choice) => void = () => {};
  const renderPause = () => {
    const srv = document.getElementById('p-server');
    const soc = document.getElementById('p-social');
    if (!srv || !soc) return;
    const timeBtns = canSetTime()
      ? `<div class="prow2"><span>Ora${inPrivate() ? ' per tutti' : ''}:</span>${[['Ciclo', ''], ['Giorno', '11'], ['Tramonto', '18'], ['Notte', '22']]
          .map(([label, h]) => `<button type="button" data-time="${h}">${label}</button>`).join('')}</div>` : '';
    srv.innerHTML = `<h2>${roomChoice ? `🔒 Server privato ${showRoomCode(roomChoice)}` : '🌍 Server globale'}</h2>
      <div class="prow2"><button type="button" data-srv="new">Nuovo server</button>
      <input id="p-code" placeholder="Codice amico" autocomplete="off" maxlength="40">
      <button type="button" data-srv="join">Join</button>
      ${roomChoice ? '<button type="button" data-srv="copy">Copia invito</button><button type="button" data-srv="global">Globale</button>' : ''}</div>${timeBtns}`;
    const peaceBtn = document.getElementById('p-peace');
    if (peaceBtn) { peaceBtn.textContent = peaceful ? '🕊 Modalità pacifica: sì' : '🕊 Modalità pacifica: no'; peaceBtn.classList.toggle('active', peaceful); }
    soc.innerHTML = `<div class="prow2"><button type="button" data-soc="peace">${peaceful ? '🕊 Pacifico: sì' : '🕊 Pacifico: no'}</button>
      <button type="button" data-soc="photo">📷 Foto</button>
      <span class="hint2">B: emote (1 saluta, 2 indica, 3 siediti, 4 balla) · M: amici sulla mappa</span></div>
      <div class="prow2"><span>Grafica:</span>${(['auto', ...TIERS] as Choice[]).map((c) => `<button type="button" data-gfx="${c}"${c === quality ? ' class="active"' : ''}>${
        c === 'auto' ? `Automatica (${TIER_NAMES[tier].toLowerCase()})` : TIER_NAMES[c]}</button>`).join('')}</div>`;
  };
  pause.addEventListener('click', (e) => {
    const el = e.target as HTMLElement;
    const b = el.closest('button');
    if (!b || (!b.dataset.srv && !b.dataset.soc && !b.dataset.gfx && b.dataset.time === undefined)) return;
    e.stopPropagation();
    if (b.dataset.gfx) setQuality(b.dataset.gfx as Choice);
    else if (b.dataset.time !== undefined) {
      const h = b.dataset.time === '' ? null : Number(b.dataset.time);
      if (sync && !devMode) sync.setTime(h === null ? 'real' : 'fixed', h ?? undefined);
      else setSharedTime(h);
      chat?.add(`Ora per tutti: ${h === null ? 'ciclo' : `${h}:00`}`);
    } else if (b.dataset.srv === 'new') chooseRoom(newRoomCode());
    else if (b.dataset.srv === 'global') chooseRoom(null);
    else if (b.dataset.srv === 'join') {
      const code = cleanRoomCode((document.getElementById('p-code') as HTMLInputElement | null)?.value);
      if (code) chooseRoom(code); else chat?.add('Codice non valido: sono 8 lettere, es. ABCD-EFGH');
    } else if (b.dataset.srv === 'copy' && roomChoice) {
      const link = inviteUrl(location.href, roomChoice);
      if (navigator.clipboard?.writeText) navigator.clipboard.writeText(link).then(() => chat?.add('Invito copiato'), () => prompt('Link di invito', link));
      else prompt('Link di invito', link);
    } else if (b.dataset.soc === 'peace') setPeaceful(!peaceful);
    else if (b.dataset.soc === 'photo') takePhoto();
  });
  renderPause();

  // controller and racing wheel (gamepad.ts): a standard pad on foot and in cars, wheel pedals when seated.
  // X by a car steals/gets in (or gets out), as F does; away from a car X is the editor's pick-up/put-down.
  const padToast = document.createElement('div');
  padToast.id = 'pad-toast'; padToast.hidden = true;
  document.body.appendChild(padToast);
  let padToastT = 0;
  const padSay = (msg: string) => {
    padToast.textContent = msg; padToast.hidden = false;
    clearTimeout(padToastT); padToastT = window.setTimeout(() => { padToast.hidden = true; }, 3800);
  };
  const padAction = (a: PadAction) => {
    gunAudio.resume(); driving.audio.resume();
    if (a === 'interact') {
      void interior.interact().then((took) => {
        if (!took && !driving.interact() && editor.active) dispatchEvent(new KeyboardEvent('keydown', { code: 'KeyG' }));
      });
    } else if (a === 'reload') gunplay.reload();
    else if (a === 'view') character.toggleView();
    else if (a === 'map') toggleMenu();
    else if (a === 'pause') {
      if (!touch && document.pointerLockElement) document.exitPointerLock();   // the pause card appears
      else pause.hidden = false;
    } else if (a === 'back') {
      if (bigmap.isOpen) closeMap();
      else { pause.hidden = true; lock(); }
    } else if (a === 'voice') voice?.toggle().then(() => micBtn?.classList.toggle('active', voice.enabled));
    else if (a === 'fly') player.toggleFly();
    else if (a === 'fire') gunplay.trigger();
    else if (a === 'autopilot') nav?.toggleAutopilot();
    else if (a === 'enter') startScreen.tryEnter();
  };
  gamepads = new Gamepads({
    onAction: padAction,
    say: padSay,
    seated: () => driving.busy,
    context: () => {
      const el = document.activeElement;
      const typing = el instanceof HTMLTextAreaElement ||
        (el instanceof HTMLInputElement && ['text', 'search', ''].includes(el.type));
      if (document.hidden || typing) return 'blocked';
      if (!entered || startScreen.visible) return 'start';
      if (bigmap.isOpen || !pause.hidden) return 'menu';
      return 'game';
    },
  });
  mountPadSettings($('pad-settings'), gamepads);
  let poseT = 0, lastPose = '';
  const minimap = params.has('top') || params.has('nomap') ? undefined : new Minimap(orthoTiles, touch, openMap);
  addEventListener('keydown', (e) => {
    if (e.code === 'KeyH') hud.hidden = !hud.hidden;
    if (e.code === 'KeyP' && !e.repeat && !(e.target instanceof HTMLInputElement)) toggleFps();
    if (devMode && (e.code === 'BracketRight' || e.code === 'BracketLeft' || e.code === 'KeyT')) {
      timePref = 'auto'; timeBlend = false; showTimePref();   // dev keys drive the shared time directly
      if (e.code === 'KeyT') { sharedHours = daynight.clock.hours; sharedSpeed = sharedSpeed === 1 ? 240 : 1; }
      else { sharedHours = daynight.clock.hours + (e.code === 'BracketRight' ? 1 : -1); }
      applyShared();
    }
    if (e.target instanceof HTMLInputElement) return;
    if (e.code === 'KeyM') toggleMenu();
    if (e.code === 'KeyJ' && !e.repeat) nav?.toggleAutopilot();
    if (e.code === 'KeyK' && !e.repeat) nav?.cancel();
  });
  const goto = params.get('place');
  if (goto) { const p = places.find((pl) => pl.name.toLowerCase().includes(goto.toLowerCase())); if (p) teleport(p); }

  // fit the drawing buffer to the canvas' real size, checked every frame: after a rotation iPhone (above all
  // as a Home screen app) reports the new size late, and an old portrait width left half the screen empty
  let fitW = 0, fitH = 0;
  const fit = (force = false) => {
    const w = canvas.clientWidth, h = canvas.clientHeight;
    if (w > 0 && h > 0 && (force || w !== fitW || h !== fitH)) {
      fitW = w; fitH = h;
      renderer.setSize(w, h, false);
      camera.aspect = w / h;
      camera.updateProjectionMatrix();
      post?.resize();
    }
  };
  addEventListener('resize', () => fit());
  addEventListener('orientationchange', () => setTimeout(fit, 300));

  const timer = new THREE.Timer();
  let streamT = 0;
  // dynamic resolution: the render scale follows the frame time (the way console games hold
  // their frame rate), down fast when frames run long, back up slowly with headroom. The HUD
  // and menus are DOM, so they stay sharp; only the 3D view softens, briefly.
  const drs = new DynamicResolution();
  const drsOn = !params.has('nodrs') && !params.has('near') && !params.has('top');
  // a quality tier at work: pixel ratio, shadow map, post-processing, all changed in place
  const applyTier = (t: Tier) => {
    tier = t;
    const spec = tierSpec(t, coarse);
    basePixelRatio = Math.min(devicePixelRatio, spec.pixelCap);
    renderer.setPixelRatio(basePixelRatio * drs.scale);
    if (sun.shadow.mapSize.x !== spec.shadowMap) {
      sun.shadow.map?.dispose(); sun.shadow.map = null;
      sun.shadow.mapSize.setScalar(spec.shadowMap);
      renderer.shadowMap.needsUpdate = true;
    }
    if (spec.post && !post) post = new Post(renderer, scene, camera);
    else if (!spec.post && post) { post.dispose(); post = undefined; }
    useSkyLight(spec.ibl);
    useCascades(spec.cascades);
    relief.value = spec.relief ? 1 : 0;
    fit(true);
    renderPause();
  };
  setQuality = (c: Choice) => {
    quality = c;
    storeChoice(c);
    applyTier(c === 'auto' ? detected.tier : c);
    chat?.add(`Grafica: ${TIER_NAMES[c].toLowerCase()}${c === 'auto' ? ` (${TIER_NAMES[tier].toLowerCase()})` : ''}`);
  };
  // automatic quality: still too slow at the lowest render scale for a while, one tier down
  const tierGuard = new TierGuard();
  let frameNo = 0, mapT = 1, placeT = 1, playersT = 1;
  const texel = (2 * S) / sun.shadow.mapSize.x;
  // ?top=x0,z0,x1,z1: orthographic view straight down on that box, north up, nothing but the scene
  // (scripts/compare_ortho.py puts it side by side with the orthophoto of the same box)
  const topBox = params.get('top')?.split(',').map(Number);
  let topCam: THREE.OrthographicCamera | undefined;
  if (topBox && topBox.length === 4 && topBox.every(Number.isFinite)) {
    const [x0, z0, x1, z1] = topBox;
    const w = Math.abs(x1 - x0), h = Math.abs(z1 - z0);
    topCam = new THREE.OrthographicCamera(-w / 2, w / 2, h / 2, -h / 2, 1, 3000);
    topCam.position.set((x0 + x1) / 2, 1000, (z0 + z1) / 2);
    topCam.up.set(0, 0, -1);
    topCam.lookAt((x0 + x1) / 2, 0, (z0 + z1) / 2);
    topCam.updateProjectionMatrix();
    // ?lean=kx,kz: shear x += kx*y, z += kz*y, the relief displacement of the aerial photo (it is not a
    // true orthophoto: a roof h metres up appears h*(kx, kz) away from its foot), so roofs line up with it
    const lean = (params.get('lean') ?? '0,0').split(',').map(Number);
    if (lean.length === 2 && (lean[0] || lean[1])) {
      topCam.updateMatrixWorld();
      const shear = new THREE.Matrix4().set(1, lean[0], 0, 0, 0, 1, 0, 0, 0, lean[1], 1, 0, 0, 0, 0, 1);
      const view = topCam.matrixWorldInverse.clone().multiply(shear);
      topCam.matrixAutoUpdate = false;
      topCam.matrixWorld.copy(view).invert();
      topCam.matrixWorldInverse.copy(view);
      topCam.matrixWorldAutoUpdate = false;
    }
    for (const el of Array.from(document.body.children)) if (el !== canvas) (el as HTMLElement).style.display = 'none';
  }

  // ?stats: triangles drawn per scene group and per hero child, printed on the console (scripts/scene_stats.mjs)
  if (params.has('stats')) {
    const tris = (o: THREE.Object3D) => {
      let t = 0;
      o.traverseVisible((c) => {
        const m = c as THREE.Mesh;
        if (!m.isMesh || !m.geometry) return;
        const g = m.geometry;
        const n = (g.index ? g.index.count : g.attributes.position.count) / 3;
        t += n * ((c as THREE.InstancedMesh).isInstancedMesh ? (c as THREE.InstancedMesh).count : 1);
      });
      return t;
    };
    setTimeout(() => {
      const named: [string, THREE.Object3D][] = [['terrain', terrain.group], ['buildings', buildings], ['walls', walls.group],
        ['trees', trees.group], ['boats', boats.group], ['heroes', heroes.group], ['models', community.group]];
      const out: Record<string, number> = {};
      for (const [k, o] of named) out[k] = Math.round(tris(o) / 1000);
      const kids: Record<string, number> = {};
      heroes.group.children.forEach((c) => { const k = c.name || c.type + ':' + (c.children[0]?.name ?? ''); kids[k] = (kids[k] ?? 0) + tris(c); });
      const top = Object.entries(kids).sort((a, b) => b[1] - a[1]).slice(0, 12).map(([k, v]) => `${k}=${Math.round(v / 1000)}k`);
      console.log('STATS ktris ' + JSON.stringify(out) + ' heroTop ' + top.join(' '));
    }, 20000);
  }

  let lastPending = -1;
  const underwater = document.createElement('div');
  underwater.id = 'underwater'; underwater.hidden = true;
  document.body.appendChild(underwater);
  function frame() {
    fit();
    timer.update();
    const rawDt = timer.getDelta();
    const dt = Math.min(rawDt, 0.1);
    const t = timer.getElapsed();
    propInstances.update(dt, camera.position);
    pumpUploads(renderer, 4);                 // terrain textures to the GPU, ~4 ms a frame (texload.ts)
    const pad = gamepads?.update();
    if (pad) {
      player.padStick = pad.move;
      player.padJump = pad.jump;
      player.padDive = pad.dive;
      player.padSprint = pad.sprint;
      // right stick (or the wheel's paddles): on foot it looks, in a car car/drive.ts reads the
      // yaw/pitch it moved as a look around the car
      if (pad.look.x || pad.look.y) {
        player.yaw -= pad.look.x * dt * 2.6;
        player.pitch = Math.max(-1.5, Math.min(1.5, player.pitch - pad.look.y * dt * 1.9));
      }
      gunplay.aimPad = pad.aim;
      driving.padInput = pad.drive;
      driving.padPrompt = pad.kind ?? '';
      if (driving.driving && pad.drive.handbrake && driving.car && Math.abs(driving.car.speed) > 3) gamepads?.rumble(0.25, 90);
    }
    updateEmote();
    gunplay.update(dt);
    player.update(dt);
    interior.update();
    driving.update(dt);
    nav?.update(dt, t);
    character.update(dt);
    boatDrive?.update(dt);
    fleet.update(dt, player.pos.x, player.pos.z);
    editor.update();
    lampLights.update(dt, editor, player.pos.x, player.pos.z, community.lights);
    others.update(dt, player.pos.x, player.pos.z);
    npcs.update(dt, player.pos.x, player.pos.z);
    race.update(dt);
    voice?.update(dt);
    poseT += dt;
    if (sync && poseT > 0.05) {               // 20 times a second, only when something changed (server allows ~22)
      poseT = 0;
      const third = character.enabled && character.thirdPerson && !player.fly;
      const p = { x: +player.pos.x.toFixed(2), y: +(player.pos.y - 1.7).toFixed(2), z: +player.pos.z.toFixed(2),
        h: +(third || emote ? character.heading : player.yaw).toFixed(3), s: +character.moveSpeed.toFixed(2), fly: player.fly, carry: editor.carryInfo(),
        v: !!voice?.enabled, c: wornId, m: player.fly ? undefined : player.mode,
        a: gunplay.stance ? 1 : undefined, p: gunplay.stance || emote?.id === EMOTES.point ? +player.pitch.toFixed(2) : undefined,
        car: driving.pose(), e: emote?.id, q: emote?.seq, peace: peaceful || undefined };
      const k = JSON.stringify(p);
      if (k !== lastPose) { lastPose = k; const wire = { ...p, ts: Math.round(performance.now()) }; sync.pose(wire); voice?.sendPose(wire); }
    }
    mapT += dt;
    const onMap = sync ? [...sync.players.values()] : [];
    if (mapT > 0.05) { mapT = 0; minimap?.draw(player.pos.x, player.pos.z, player.yaw, heading(), player.pos.y - terrain.heightAt(player.pos.x, player.pos.z), onMap, nav?.routePoints); }
    bigmap.setRoute(nav?.routePoints ?? null, nav?.destination ?? null);
    bigmap.update(player.pos.x, player.pos.z, heading(), onMap);
    playersT += dt;
    if (bigmap.isOpen && playersT > 1) { playersT = 0; renderPlayers(); }
    streamT += dt;
    if (streamT > 0.25) {
      streamT = 0;
      terrain.update(player.pos.x, player.pos.z);
      walls.update(player.pos.x, player.pos.z);
      trees.update(player.pos);
      buildingStream.update(player.pos.x, player.pos.z, player.pos.y - terrain.heightAt(player.pos.x, player.pos.z));
      heroes.update(player.pos.x, player.pos.z, camera);
      community.update(player.pos.x, player.pos.z);
      ferryMesh.visible = Math.hypot(player.pos.x - ferry.at.x, player.pos.z - ferry.at.z) < 1800;
      // depth of the sea around the player (colour, foam, calm shallows): again when the terrain tiles change
      const pend = terrain.pending;
      water.depthAround(player.pos.x, player.pos.z, pend !== lastPending && pend === 0);
      lastPending = pend;
    }
    trees.time.value = t;
    if (Math.floor(t * 20) !== Math.floor((t - dt) * 20)) boats.update(t, player.pos.x, player.pos.z);

    // shadow box follows the player, snapped to shadow texels to avoid shimmering
    const fx = Math.round(player.pos.x / texel) * texel, fz = Math.round(player.pos.z / texel) * texel;
    const fy = terrain.heightAt(fx, fz);
    sun.target.position.set(fx, fy, fz);
    const ld = daynight.lightDir;
    sun.position.set(fx + ld.x * 600, fy + Math.max(ld.y, 0.05) * 600, fz + ld.z * 600);
    sun.castShadow = sun.castShadow && player.pos.y - fy < 400;

    // the player's own day/night choice: ease toward its hour, then hold it; back on auto, ease to the shared time
    if (timeBlend || (timePref !== 'auto' && !inPrivate())) {
      const target = (inPrivate() ? null : preferenceHours(timePref)) ?? sharedTarget();
      daynight.cycle = false; daynight.speed = 0;
      daynight.setHours(blendHours(daynight.clock.hours, target, Math.min(rawDt, 0.5)));
      const delta = Math.abs(((target - daynight.clock.hours + 36) % 24) - 12);
      if ((timePref === 'auto' || inPrivate()) && delta < 0.02) { timeBlend = false; applyShared(); }
    }
    daynight.update(dt, t, camera);
    skyEnv?.update(daynight.sunDir);
    water.mesh.position.set(Math.round(player.pos.x / 2) * 2, 0, Math.round(player.pos.z / 2) * 2);   // the grid's step
    water.update(t, daynight.lightDir, daynight.horizon, sun.intensity / 2.4, daynight.night.value);
    // under water: blue-green haze instead of the sky, darker at night and deeper down
    const view = topCam ?? camera;
    const below = water.heightAt(view.position.x, view.position.z) - view.position.y;
    if (below > 0) {
      const lightK = (1 - daynight.night.value * 0.9) * Math.exp(-below / 25);
      fog.color.setRGB(0.05 * lightK, 0.27 * lightK, 0.33 * lightK);
      fog.density = 0.07;
      scene.background = fog.color;
    } else scene.background = null;
    sky.visible = below <= 0;
    underwater.hidden = below <= 0;
    sky.position.copy(camera.position);
    shotFx.update(dt);
    frameNo++;
    cascades?.update(sun, daynight.lightDir, topCam ?? camera);
    if (renderer.shadowMap.enabled && sun.castShadow && frameNo % 2 === 0) renderer.shadowMap.needsUpdate = true;
    if (post) post.draw(topCam ?? camera, daynight.night.value);
    else renderer.render(scene, topCam ?? camera);
    if (drsOn && entered) {
      const scale = drs.frame(dt);
      if (scale !== undefined) { renderer.setPixelRatio(basePixelRatio * scale); fit(true); }
      if (quality === 'auto' && tier !== 'low' && tierGuard.frame(rawDt, drs.atMin)) {
        applyTier(TIERS[TIERS.indexOf(tier) - 1]);
        chat?.add(`Grafica ridotta a ${TIER_NAMES[tier].toLowerCase()} per restare fluida`);
      }
    }
    if (!topCam) gunplay.drawViewModel(renderer, 1 - daynight.night.value);

    fpsCounter.frame(rawDt, !hud.hidden);   // the technical panel shows the same reading
    if (!hud.hidden) {
      const fps = fpsCounter.fps;
      const [e, n] = toUTM(world, player.pos.x, player.pos.z);
      const info = renderer.info;
      hud.textContent = [
        `${fps.toFixed(0)} fps   ${(1000 / Math.max(fps, 1)).toFixed(1)} ms   scala ${(drs.scale * 100).toFixed(0)}%   grafica ${TIER_NAMES[tier].toLowerCase()}${quality === 'auto' ? ` (auto: ${detected.why})` : ''}`,
        `draw ${info.render.calls}   tris ${(info.render.triangles / 1e3).toFixed(0)}k`,
        `tiles ${terrain.loadedCount} (+${terrain.pending})   tex ${info.memory.textures}   alberi ${trees.drawn}`,
        `UTM ${e.toFixed(0)} E ${n.toFixed(0)} N   h ${player.pos.y.toFixed(1)} m`,
        player.fly ? 'volo libero' : driving.busy ? `in auto ${driving.car ? driving.car.kmh.toFixed(0) + ' km/h' : ''}` : 'a piedi',
      ].join('\n');
    }
    // nearest named place within 120 m, a few times a second
    placeT += dt;
    if (placeT > 0.25) {
      placeT = 0;
      let best: Place | undefined, bd = 120 * 120;
      for (const p of places) {
        const dx = p.x - player.pos.x, dz = p.z - player.pos.z, d = dx * dx + dz * dz;
        if (d < bd) { bd = d; best = p; }
      }
      placeEl.textContent = best ? best.name : '';
    }
    const lbl = daynight.label + (daynight.speed > 1 ? ' ▸▸' : '');
    if (clockTimeEl.textContent !== lbl) clockTimeEl.textContent = lbl;
    requestAnimationFrame(frame);
  }
  // straight into the game (a returning player), once all of the game above exists. With no click yet the browser
  // refuses the pointer lock, the sound and the full screen: on desktop the pause card waits for one ("Bentornato"),
  // on phones the first touch turns them on
  if (straightIn) {
    autoEnter = () => {
      autoEnter = () => {};
      startScreen.onEnter?.();
      if (touch) {
        addEventListener('pointerup', () => { gunAudio.resume(); enterLandscape(); }, { once: true });
      } else if (!document.pointerLockElement) {
        pauseTitle.textContent = 'Bentornato';
        pause.hidden = !menu.hidden;
      }
    };
    readyToEnter();
  }
  frame();
  (window as unknown as { __game: unknown }).__game = { post: () => post, cascades: () => cascades, relief, dn: daynight, propInstances, player, character, water, terrain, renderer, camera, trees, walls, boats, scene, THREE, ferry, gunplay, others, shotFx, fleet, drive: driving, boatDrive, gozzo, drivable, gamepads, navigator: nav, bigmap, npcs };
}

main().catch((e) => {
  console.error(e);
  const s = document.getElementById('status');
  if (s) s.textContent = `Errore: ${e.message ?? e}`;
  document.getElementById('start')?.removeAttribute('hidden');
});
