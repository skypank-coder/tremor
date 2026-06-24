"use client";

import { Html, OrbitControls, Stars } from "@react-three/drei";
import { Canvas, useFrame, useThree } from "@react-three/fiber";
import { Bloom, EffectComposer, Vignette } from "@react-three/postprocessing";
import { useEffect, useMemo, useRef } from "react";
import * as THREE from "three";
import { useTremor } from "../lib/store";
import { nodeColor } from "../lib/teams";
import type { GraphNode } from "../lib/types";

const SLATE = new THREE.Color("#5b6478");
const WHITE = new THREE.Color("#ffffff");
const CYAN = new THREE.Color("#22d3ee");
const VIOLET = new THREE.Color("#7c3aed");
const MAGENTA = new THREE.Color("#ec4899");
const AMBER = new THREE.Color("#f59e0b");
const GREEN = new THREE.Color("#34d399");
const CLUSTER_COLORS = [
  new THREE.Color("#22d3ee"),
  new THREE.Color("#a78bfa"),
  new THREE.Color("#fb7185"),
];

function colorForDistance(d: number | undefined): THREE.Color {
  if (d === undefined) return SLATE.clone();
  if (d <= 0) return WHITE.clone().lerp(CYAN, 0.25);
  if (d === 1) return CYAN.clone();
  if (d === 2) return CYAN.clone().lerp(VIOLET, 0.6);
  return VIOLET.clone().lerp(MAGENTA, 0.7);
}

function radiusForKind(kind: string): number {
  if (kind === "service") return 0.44;
  if (kind === "pipeline") return 0.3;
  return 0.34;
}

function prefersReducedMotion(): boolean {
  if (typeof window === "undefined") return false;
  return window.matchMedia?.("(prefers-reduced-motion: reduce)").matches ?? false;
}

function CameraIntro({ reduced }: { reduced: boolean }) {
  const { camera } = useThree();
  const t = useRef(0);
  const done = useRef(reduced);
  useEffect(() => {
    if (reduced) return;
    camera.position.set(0, 22, 46);
  }, [camera, reduced]);
  useFrame((_, delta) => {
    if (done.current) return;
    t.current += delta;
    const p = Math.min(1, t.current / 1.6);
    const eased = 1 - Math.pow(1 - p, 3);
    camera.position.lerp(new THREE.Vector3(0, 6, 22), eased * 0.12 + 0.02);
    if (p >= 1) done.current = true;
  });
  return null;
}

function Scene() {
  const graph = useTremor((s) => s.graph);
  const targets = useTremor((s) => s.targets);
  const distances = useTremor((s) => s.distances);
  const discovered = useTremor((s) => s.discovered);
  const historyFlags = useTremor((s) => s.historyFlags);
  const hovered = useTremor((s) => s.hovered);
  const selected = useTremor((s) => s.selected);
  const shockwave = useTremor((s) => s.shockwave);
  const buildMode = useTremor((s) => s.buildMode);
  const selectedFiles = useTremor((s) => s.selectedFiles);
  const clusterOf = useTremor((s) => s.clusterOf);
  const mode = useTremor((s) => s.mode);
  const setHovered = useTremor((s) => s.setHovered);
  const setSelected = useTremor((s) => s.setSelected);
  const toggleFile = useTremor((s) => s.toggleFile);

  const groupRef = useRef<THREE.Group>(null);
  const meshes = useRef<Map<string, THREE.Mesh>>(new Map());
  const rings = useRef<Map<string, THREE.Mesh>>(new Map());
  const current = useRef<Map<string, THREE.Vector3>>(new Map());
  const lineRef = useRef<THREE.LineSegments>(null);
  const shockRef = useRef<THREE.Mesh>(null);
  const reduced = useMemo(prefersReducedMotion, []);

  const nodes: GraphNode[] = graph?.nodes ?? [];
  const edges = graph?.edges ?? [];

  useEffect(() => {
    nodes.forEach((n) => {
      if (!current.current.has(n.id)) {
        const t = targets[n.id];
        current.current.set(n.id, new THREE.Vector3(t?.x ?? 0, t?.y ?? 0, t?.z ?? 0));
      }
    });
  }, [nodes, targets]);

  const lineGeom = useMemo(() => {
    const g = new THREE.BufferGeometry();
    g.setAttribute("position", new THREE.BufferAttribute(new Float32Array(edges.length * 6), 3));
    g.setAttribute("color", new THREE.BufferAttribute(new Float32Array(edges.length * 6), 3));
    return g;
  }, [edges.length]);

  useFrame((state, delta) => {
    const lerp = reduced ? 1 : Math.min(1, delta * 3.2);
    const t = state.clock.elapsedTime;

    nodes.forEach((n) => {
      const mesh = meshes.current.get(n.id);
      const cur = current.current.get(n.id);
      const tgt = targets[n.id];
      if (!mesh || !cur || !tgt) return;
      cur.lerp(new THREE.Vector3(tgt.x, tgt.y, tgt.z), lerp);
      mesh.position.copy(cur);

      const inBlast = distances[n.id] !== undefined;
      const revealed = discovered.has(n.id) || inBlast;
      const isGZ = distances[n.id] === 0;
      const isSel = selectedFiles.has(n.id);
      const cl = clusterOf[n.id];
      const team = new THREE.Color(nodeColor(n.team, n.kind));

      // Idle / non-blast nodes are coloured by their owning team so the whole
      // constellation is legible at rest; blast nodes switch to the blast spectrum.
      let base = inBlast ? colorForDistance(distances[n.id]) : team.clone();
      if (mode === "split" && cl !== undefined) base = CLUSTER_COLORS[cl % CLUSTER_COLORS.length].clone();
      if (buildMode && isSel) base = GREEN.clone();

      const mat = mesh.material as THREE.MeshStandardMaterial;
      mat.color.copy(base);
      mat.emissive.copy(base);
      const idleGlow = mode === "idle" ? 0.55 : 0.22; // dim non-blast once a blast is live
      mat.emissiveIntensity = isGZ ? 2.0 : isSel ? 1.4 : inBlast ? 1.0 : idleGlow;
      const focused = hovered === n.id || selected === n.id;
      const targetScale = isGZ ? 1.8 : isSel ? 1.5 : focused ? 1.4 : 1;
      const pulse = (isGZ || isSel) && !reduced ? 1 + Math.sin(t * 5) * 0.07 : 1;
      mesh.scale.setScalar(THREE.MathUtils.lerp(mesh.scale.x, targetScale * pulse, 0.2));
      mat.transparent = true;
      mat.opacity = revealed || !inBlast || buildMode || mode === "idle" ? 1 : 0.4;

      const ring = rings.current.get(n.id);
      if (ring) {
        const flagged = !!historyFlags[n.id];
        ring.visible = flagged || isSel;
        ring.position.copy(cur);
        const ringMat = ring.material as THREE.MeshBasicMaterial;
        ringMat.color.copy(isSel ? GREEN : AMBER);
        if (ring.visible) {
          const s = 1 + (reduced ? 0 : Math.sin(t * 3 + n.id.length) * 0.12);
          ring.scale.setScalar(s);
          ring.lookAt(state.camera.position);
        }
      }
    });

    if (lineRef.current) {
      const pos = lineGeom.getAttribute("position") as THREE.BufferAttribute;
      const col = lineGeom.getAttribute("color") as THREE.BufferAttribute;
      edges.forEach((e, i) => {
        const a = current.current.get(e.source);
        const b = current.current.get(e.target);
        if (!a || !b) return;
        pos.setXYZ(i * 2, a.x, a.y, a.z);
        pos.setXYZ(i * 2 + 1, b.x, b.y, b.z);
        const da = distances[e.source];
        const db = distances[e.target];
        const lit = da !== undefined && db !== undefined;
        const c = lit ? colorForDistance(Math.max(da!, db!)) : SLATE;
        const dim = lit ? 1 : 0.3;
        col.setXYZ(i * 2, c.r * dim, c.g * dim, c.b * dim);
        col.setXYZ(i * 2 + 1, c.r * dim, c.g * dim, c.b * dim);
      });
      pos.needsUpdate = true;
      col.needsUpdate = true;
    }

    if (shockRef.current) {
      const mat = shockRef.current.material as THREE.MeshBasicMaterial;
      if (shockwave >= 0) {
        const r = 2.4 + shockwave * 2.6 + 1.4;
        shockRef.current.scale.setScalar(THREE.MathUtils.lerp(shockRef.current.scale.x, r, 0.16));
        mat.opacity = 0.16;
        mat.color.copy(colorForDistance(shockwave));
      } else {
        mat.opacity = THREE.MathUtils.lerp(mat.opacity, 0, 0.1);
      }
    }

    if (groupRef.current && !reduced && mode !== "split") groupRef.current.rotation.y += delta * 0.02;
  });

  // which nodes get an in-scene label
  const labelIds = useMemo(() => {
    const ids = new Set<string>();
    nodes.forEach((n) => {
      if (distances[n.id] === 0) ids.add(n.id);
    });
    if (hovered) ids.add(hovered);
    if (selected) ids.add(selected);
    Object.keys(historyFlags).forEach((id) => ids.add(id));
    selectedFiles.forEach((id) => ids.add(id));
    return ids;
  }, [nodes, distances, hovered, selected, historyFlags, selectedFiles]);

  return (
    <>
      <ambientLight intensity={0.4} />
      <pointLight position={[0, 0, 0]} intensity={2.4} color="#22d3ee" distance={34} />
      <pointLight position={[14, 12, 8]} intensity={0.7} color="#7c3aed" />
      <Stars radius={80} depth={40} count={1400} factor={3} saturation={0} fade speed={0.5} />
      <CameraIntro reduced={reduced} />

      <group ref={groupRef}>
        <lineSegments ref={lineRef} geometry={lineGeom}>
          <lineBasicMaterial vertexColors transparent opacity={0.95} />
        </lineSegments>

        <mesh ref={shockRef} scale={0.1}>
          <sphereGeometry args={[1, 32, 32]} />
          <meshBasicMaterial color={CYAN} transparent opacity={0} side={THREE.BackSide} depthWrite={false} />
        </mesh>

        {nodes.map((n) => (
          <group key={n.id}>
            <mesh
              ref={(m) => {
                if (m) meshes.current.set(n.id, m);
              }}
              onPointerOver={(e) => {
                e.stopPropagation();
                setHovered(n.id);
                document.body.style.cursor = buildMode && n.kind === "file" ? "copy" : "pointer";
              }}
              onPointerOut={() => {
                setHovered(null);
                document.body.style.cursor = "auto";
              }}
              onClick={(e) => {
                e.stopPropagation();
                if (buildMode && n.kind === "file") toggleFile(n.id);
                else setSelected(n.id);
              }}
            >
              <sphereGeometry args={[radiusForKind(n.kind), 24, 24]} />
              <meshStandardMaterial color={SLATE} emissive={SLATE} emissiveIntensity={0.1} />
            </mesh>
            <mesh
              ref={(m) => {
                if (m) rings.current.set(n.id, m);
              }}
              visible={false}
            >
              <ringGeometry args={[radiusForKind(n.kind) + 0.16, radiusForKind(n.kind) + 0.28, 36]} />
              <meshBasicMaterial color={AMBER} transparent opacity={0.9} side={THREE.DoubleSide} />
            </mesh>
            {labelIds.has(n.id) && (
              <Html
                position={[
                  current.current.get(n.id)?.x ?? 0,
                  (current.current.get(n.id)?.y ?? 0) + radiusForKind(n.kind) + 0.5,
                  current.current.get(n.id)?.z ?? 0,
                ]}
                center
                distanceFactor={16}
                style={{ pointerEvents: "none" }}
                zIndexRange={[10, 0]}
              >
                <div className="node-label">{n.label}</div>
              </Html>
            )}
          </group>
        ))}
      </group>

      <OrbitControls enablePan={false} enableDamping dampingFactor={0.08} minDistance={6} maxDistance={44} />

      {!reduced && (
        <EffectComposer>
          <Bloom luminanceThreshold={0.25} luminanceSmoothing={0.9} intensity={0.9} mipmapBlur />
          <Vignette eskil={false} offset={0.2} darkness={0.85} />
        </EffectComposer>
      )}
    </>
  );
}

export default function Graph3D() {
  return (
    <Canvas camera={{ position: [0, 6, 22], fov: 52 }} dpr={[1, 2]} frameloop="always">
      <color attach="background" args={["#0a0a14"]} />
      <fog attach="fog" args={["#0a0a14", 30, 60]} />
      <Scene />
    </Canvas>
  );
}
