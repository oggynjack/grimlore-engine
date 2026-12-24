// SPDX-License-Identifier: PolyForm-Shield-1.0.0   Copyright 2026 0Code
// draws the shots of one batch; batch.ts is written by film.py. Every place, person and light is real 3D on the graphics card.
import { AbsoluteFill, Composition, registerRoot, Sequence, staticFile, useCurrentFrame } from "raea";
import { Cylinder, Model, Bloom, ToneMapping, Shadows, Fog, Environment, Grade, DepthOfField, VolumetricFog, FogVolume } from "raea/3d";
import { Mesh3d } from "raea/mesh";
import { StandardMaterial } from "raea/pbr";
import { AmbientLight, DirectionalLight, PointLight, RectLight, SpotLight } from "raea/light";
import { Transform } from "raea/transform";
import { Camera3d } from "raea/camera";
import { Srgba } from "raea/color";
import { SHOTS, LENGTH } from "./batch";

const FPS = 24;
type V = [number, number, number];
// Blender's sun angles (degrees round x, then round z) as the place the light comes from, y up
const sun = (rx: number, rz: number): V => {
  const a = (rx * Math.PI) / 180, b = (rz * Math.PI) / 180;
  return [Math.sin(b) * Math.sin(a) * 30, Math.cos(a) * 30, Math.cos(b) * Math.sin(a) * 30];
};
type Look = { bg: string; amb: string; ambB: number; sun?: [number, number]; sunC?: string; sunL?: number; exp: number; fog?: [string, number, number]; bloom: number; sat: number; env: number; temp?: number; tint?: number; rot?: number; key: string; keyL: number; air?: [string, number, number] };
const LOOK: Record<string, Look> = {
  day: { bg: "#b9cbdc", amb: "#c9dcf5", ambB: 260, sun: [52, -48], sunC: "#ffdfb4", sunL: 8200, exp: -0.15, fog: ["#d9c8a8", 16, 120], bloom: 0.12, sat: 1.22, env: 0.5, temp: 0.035, key: "#fff0dc", keyL: 0 },
  dawn: { bg: "#c9a58c", amb: "#a9b0d8", ambB: 200, sun: [76, -60], sunC: "#ffb27c", sunL: 5600, exp: -0.05, fog: ["#c9a890", 12, 80], bloom: 0.2, sat: 1.08, env: 0.6, key: "#ffdcc0", keyL: 6000 },
  dusk: { bg: "#c98a63", amb: "#a79fce", ambB: 190, sun: [66, 148], sunC: "#ffa566", sunL: 6400, exp: -0.1, fog: ["#c08a6c", 12, 80], bloom: 0.2, sat: 1.12, env: 0.6, key: "#ffc794", keyL: 11000, air: ["#e0a070", 0.008, 0.6] },
  night: { bg: "#101a33", amb: "#6f8fd8", ambB: 80, sun: [52, 52], sunC: "#a9c4ff", sunL: 1900, exp: 0.5, fog: ["#1b2a4e", 9, 70], bloom: 0.62, sat: 1.05, env: 0.9, temp: -0.03, tint: 0.022, key: "#ccd8ff", keyL: 22000, air: ["#6f95e0", 0.014, 0.9] },
  cave: { bg: "#04070a", amb: "#6f97bd", ambB: 210, exp: 0.55, bloom: 0.5, sat: 0.85, env: 0.1, key: "#a8d4ff", keyL: 9000 },
  room_night: { bg: "#1c2c5a", amb: "#7f93d4", ambB: 60, exp: 0.0, bloom: 0.45, sat: 1.12, env: 0.5, rot: 2.2, key: "#ffc794", keyL: 5000 },
  room_day: { bg: "#c9d4e0", amb: "#c4cbe0", ambB: 120, exp: 0.0, bloom: 0.3, sat: 1.12, env: 0.6, rot: 2.2, key: "#ffe2c4", keyL: 5000 },
};
const SOFT: Record<string, number> = { close: 2.2, eyes: 2.0, over: 2.0, hands: 2.2, mid: 3.2, two: 4, low: 4, insert: 4, feet: 3.2, back: 3.2 };
const lookOf = (s: any): Look => (s.look && LOOK[s.look] ? LOOK[s.look] : s.set === "room" ? LOOK[s.light === "night" ? "room_night" : "room_day"] : s.light === "dusk" && s.set === "house" ? { ...LOOK.dusk, sun: [74, -62] } : LOOK[s.light]);

const Shot = ({ s }: { s: any }) => {
  const f = useCurrentFrame(); const i = Math.min(f, s.n); const [p, q, fov, focus] = s.cam[i]; const L = lookOf(s); const t = s.f0 / FPS + f / FPS;
  const fl = 1 + 0.10 * Math.sin(t * 9.1) * Math.sin(t * 5.3 + 1) + 0.06 * Math.sin(t * 17.7 + 2);
  const room = s.set === "room", night = s.light === "night"; let key: V | null = null;
  if (s.key && L.keyL) { // a soft light beside the camera, so the face can always be read
    const c = s.cam[Math.floor(s.n / 2)][0]; let x = c[0] - s.key[0], z = c[2] - s.key[2]; const l = Math.hypot(x, z) || 1; x /= l; z /= l; const a = (-48 * Math.PI) / 180, C = Math.cos(a), S = Math.sin(a);
    key = [s.key[0] + (x * C - z * S) * 1.1, s.key[1] + 0.45, s.key[2] + (x * S + z * C) * 1.1];
    const under = Math.max(0, Math.min(1, (s.key[1] - c[1] - 0.04) / 0.16)); if (night && !room && s.f !== "up") key[1] -= 0.8 * under; // the camera looks up at a bent head: the light comes from below too, or only the hair is lit
    if (s.f === "up") { const m = s.cam[Math.floor(s.n / 2)][0]; key = [0, 1, 2].map((j) => s.key[j] + (m[j] - s.key[j]) * 0.14) as V; } // seen from inside the well: light the face from below
  }
  const cave = s.look === "cave", on = s.glow?.[i] ?? 1, GL = night ? 5 : 3;
  // the lit windows nearest to what the camera sees throw light, the lamps of the place first
  const m = s.cam[Math.floor(s.n / 2)], hub = [(m[0][0] + m[1][0]) / 2, (m[0][2] + m[1][2]) / 2], far = (c: V) => Math.hypot(c[0] - hub[0], c[2] - hub[1]);
  const lit: V[] = room || !(night || s.light === "dusk") ? [] : [...(s.shine ?? []), ...[...(s.panes ?? [])].sort((a: V, b: V) => far(a) - far(b)).map((c: V) => { const l = Math.hypot(c[0], c[2]) || 1; return [c[0] - (c[0] / l) * 0.35, c[1] + 0.05, c[2] - (c[2] / l) * 0.35] as V; })].slice(0, 4);
  const bare = !s.key && s.f === "insert" && night && !room && !["sky", "lamp", "water"].includes(s.thing), beam = s.beams?.[i]?.[0];
  const ap = SOFT[s.f];
  return (
    <AbsoluteFill style={{ background: L.bg }}>
      <Camera3d transform={Transform.fromXyz(p[0], p[1], p[2]).lookingAt([q[0], q[1], q[2]])} projection={{ Perspective: { fov } }}>
        {ap ? <DepthOfField focal_distance={Math.max(0.2, focus)} aperture_f_stops={ap} max_circle_of_confusion_diameter={20} mode="Gaussian" /> : null}
      </Camera3d>
      <AmbientLight color={L.amb} brightness={L.ambB} />
      <Shadows distance={room ? 12 : 34} firstCascade={5} mapSize={4096} bias={0.06} normalBias={0.8} />
      <ToneMapping mode="agx" exposure={L.exp} />
      <Bloom intensity={L.bloom} threshold={0.9} />
      <Grade temperature={L.temp ?? 0} tint={L.tint ?? 0} saturation={L.sat} vignette={0.28} />
      <Environment src={staticFile(`sky_${s.light === "dawn" ? "dusk" : s.light}.png`)} intensity={L.env * (s.f === "up" ? 2.6 : 1)} rotation={L.rot ?? 0} background={!cave} />
      {L.fog ? <Fog color={L.fog[0]} near={L.fog[1]} far={L.fog[2]} /> : null}
      {L.sun ? <DirectionalLight transform={Transform.fromXyz(...sun(L.sun[0], L.sun[1])).lookingAt([0, 0, 0])} color={L.sunC} illuminance={L.sunL} shadow_maps_enabled soft_shadow_size={1.2} /> : null}
      {room ? <>
        <PointLight name="flame" transform={Transform.fromXyz(-0.09, 1.56, -1.5)} color="#ff9440" intensity={78000 * fl * on * (s.thing === "lamp" ? 0.16 : 1)} radius={0.03} range={9} shadow_maps_enabled />
        <RectLight name="lamp" transform={Transform.fromXyz(-1.35, 1.75, 1.5).lookingAt([-0.1, 0.8, -0.8])} color="#ffb070" intensity={on * (night ? 78000 : 40000) * (0.7 + 0.3 * fl)} width={0.9} height={0.9} range={12} />
        <SpotLight name="moon" transform={Transform.fromXyz(2.2, 3.6, -4.6).lookingAt([0.4, 0.6, -0.2])} color={night ? "#86aaff" : "#ffd9a8"} intensity={night ? 900000 : 1500000} outer_angle={0.35} inner_angle={0.2} range={14} shadow_maps_enabled />
      </> : null}
      {L.air && !room && s.f !== "up" ? <><VolumetricFog /><FogVolume name="mist" position={[0, 2.5, -1]} scale={[44, 5, 44]} density={L.air[1]} color={L.air[0]} scattering={0.3} absorption={0.08} anisotropy={0.3} falloff={L.air[2]} soft={0.3} /></> : null}
      {cave ? <>
        <VolumetricFog />
        <FogVolume name="air" position={[0, 4, 0]} scale={[16, 9, 16]} density={0.012} color="#c3d6dc" scattering={0.3} absorption={0.1} anisotropy={0.2} />
        <SpotLight name="shaft" transform={Transform.fromXyz(0, 8.4, 0).lookingAt([0, 0, 0.001])} color="#a9d8ff" intensity={5200000} outer_angle={0.42} inner_angle={0.10} range={30} shadow_maps_enabled volumetric />
        {([[-3.4, 2.6, -2.2, 9], [3.6, 3.2, -3.4, 9], [0, 3.6, -5.5, 8], [-4.6, 2.4, 3, 5]] as number[][]).map(([x, y, z, w], n) => <PointLight key={n} name={"fill" + n} transform={Transform.fromXyz(x, y, z)} color="#7fb2dc" intensity={w * 26000} radius={0.08} range={11} />)}
      </> : null}
      {lit.map((c, n) => <PointLight key={"w" + n} name={"pane" + n} transform={Transform.fromXyz(c[0], c[1], c[2])} color="#ff8f3e" intensity={on * GL * (s.shine?.length ? 3400 : 5200) * (0.85 + 0.15 * fl)} radius={0.06} range={9} shadow_maps_enabled={n === 0} />)}
      {L.air ? lit.map((c, n) => <FogVolume key={"h" + n} name={"halo" + n} position={c} scale={[3.2, 3.2, 3.2]} density={0.10 * on} color="#ffb27a" scattering={0.5} absorption={0.05} soft={1} />) : null}
      {s.f === "up" && s.key ? <PointLight name={"edge" + s.id} transform={Transform.fromXyz(s.key[0] * 1.35, s.key[1] + 0.75, s.key[2] * 1.35)} color="#8fb4ff" intensity={26000} radius={0.1} range={1.6} /> : null}
      {bare ? <PointLight name="bare" transform={Transform.fromXyz(m[1][0] + (m[0][0] - m[1][0]) * 0.55 - 0.5, m[1][1] + 0.55, m[1][2] + (m[0][2] - m[1][2]) * 0.55)} color="#ffb877" intensity={9000} radius={0.1} range={4} /> : null}
      {beam ? <SpotLight name="torch" transform={Transform.fromXyz(beam[0], beam[1], beam[2]).lookingAt([beam[0] + beam[3] * 5, beam[1] + beam[4] * 5, beam[2] + beam[5] * 5])} color="#fff1d6" intensity={1100000} outer_angle={0.3} inner_angle={0.13} range={22} shadow_maps_enabled /> : null}
      {key ? <PointLight name={"key" + s.id} transform={Transform.fromXyz(key[0], key[1], key[2])} color={L.key} intensity={L.keyL * (s.f === "up" ? 0.6 : 1)} radius={s.f === "up" ? 0.05 : 0.3} range={s.f === "up" ? 1.1 : 5} /> : null}
      {(s.lamps[i] ?? []).map((l: V, n: number) => <PointLight key={n} name={"lantern" + n} transform={Transform.fromXyz(l[0], l[1], l[2])} color="#ff9a48" intensity={13000 * fl} radius={0.05} range={9} shadow_maps_enabled />)}
      {s.well ? Array.from({ length: 26 }, (_, i) => (
        <Mesh3d key={i} name={"dark" + i} shadow={false} transform={Transform.fromXyz(0, -0.35 - i * 0.17, 0)}><Cylinder radius={0.93} half_height={0.001} /><StandardMaterial base_color={Srgba.hex("#030305").with_alpha(0.05 + i * 0.011)} alpha_mode="Blend" unlit /></Mesh3d>
      )) : null}
      <Model name={"set-" + s.setfile} src={staticFile(s.setfile + ".glb")} />
      {[...s.items.map((o: any) => [o.prop, o.at[i]]), ...s.still.map((o: any) => [o.prop, o.at])].map(([n, a]: [string, number[]], k: number) => <Model key={"p" + k} name={"p" + k} src={staticFile("p_" + n + ".glb")} position={[a[0], a[1], a[2]]} rotation={[a[3], a[4], a[5]]} scale={[a[6], a[7], a[8]]} shadow={!["lantern", "candle", "torch"].includes(n)} allowOverlap posed floating />)}
      {s.files.map(([n, moves]: [string, boolean]) => moves
        ? <Model key={n} name={n} src={staticFile(n + ".glb")} animation={0} time={i / FPS} loop={false} />
        : <Model key={n} name={n} src={staticFile(n + ".glb")} />)}
    </AbsoluteFill>
  );
};
export const Film = () => (
  <AbsoluteFill style={{ background: "#000000" }}>
    {SHOTS.map((s: any) => <Sequence key={s.id} from={s.from} durationInFrames={s.len} layout="none"><Shot s={s} /></Sequence>)}
  </AbsoluteFill>
);
registerRoot(() => <Composition id="grimlore" component={Film} width={1920} height={1080} fps={FPS} durationInFrames={LENGTH} />);
