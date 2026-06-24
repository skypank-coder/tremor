import type { FullGraph } from "./types";

export interface Vec3 {
  x: number;
  y: number;
  z: number;
}

// Deterministic pseudo-random in [0,1) from a string seed.
function hash01(s: string, salt = 0): number {
  let h = 2166136261 ^ salt;
  for (let i = 0; i < s.length; i++) {
    h ^= s.charCodeAt(i);
    h = Math.imul(h, 16777619);
  }
  return ((h >>> 0) % 100000) / 100000;
}

/** Idle layout: nodes scattered on a deterministic sphere shell. */
export function idleLayout(graph: FullGraph): Record<string, Vec3> {
  const pos: Record<string, Vec3> = {};
  const n = graph.nodes.length || 1;
  graph.nodes.forEach((node, i) => {
    // Fibonacci-sphere for an even, calm distribution.
    const phi = Math.acos(1 - (2 * (i + 0.5)) / n);
    const theta = Math.PI * (1 + Math.sqrt(5)) * i;
    const r = 7 + hash01(node.id, 3) * 1.5;
    pos[node.id] = {
      x: r * Math.sin(phi) * Math.cos(theta),
      y: r * Math.cos(phi),
      z: r * Math.sin(phi) * Math.sin(theta),
    };
  });
  return pos;
}

/**
 * Blast layout: concentric shells by graph distance from ground zero so the
 * shockwave reads as it propagates. Ground zero clustered at the center.
 */
export function blastLayout(
  graph: FullGraph,
  distances: Record<string, number>,
): Record<string, Vec3> {
  const idle = idleLayout(graph);
  const pos: Record<string, Vec3> = {};
  const byDist: Record<number, string[]> = {};
  for (const node of graph.nodes) {
    const d = distances[node.id];
    if (d === undefined) {
      pos[node.id] = scale(idle[node.id], 1.9); // push unaffected nodes far out, dim
      continue;
    }
    (byDist[d] ||= []).push(node.id);
  }
  Object.entries(byDist).forEach(([dStr, ids]) => {
    const d = Number(dStr);
    const ringR = d === 0 ? 0.0 : 2.4 + d * 2.6;
    ids.forEach((id, i) => {
      if (d === 0) {
        // tiny cluster around the origin for multiple ground-zero nodes
        const a = (i / Math.max(1, ids.length)) * Math.PI * 2;
        pos[id] = { x: Math.cos(a) * 0.8, y: Math.sin(a) * 0.5, z: Math.sin(a) * 0.8 };
        return;
      }
      const phi = Math.acos(1 - (2 * (i + 0.5)) / ids.length);
      const theta = Math.PI * (1 + Math.sqrt(5)) * i + hash01(id) * 0.6;
      pos[id] = {
        x: ringR * Math.sin(phi) * Math.cos(theta),
        y: ringR * Math.cos(phi) * 0.7,
        z: ringR * Math.sin(phi) * Math.sin(theta),
      };
    });
  });
  return pos;
}

/**
 * Split layout: regroup blast nodes into separated clusters (one per proposed
 * MR) so applying the safer split visibly re-arranges the graph.
 */
export function splitLayout(
  graph: FullGraph,
  clusterOf: Record<string, number>,
  clusterCount: number,
): Record<string, Vec3> {
  const idle = idleLayout(graph);
  const pos: Record<string, Vec3> = {};
  const centers: Vec3[] = [];
  const spread = 9.5;
  for (let c = 0; c < clusterCount; c++) {
    const a = (c / clusterCount) * Math.PI * 2 - Math.PI / 2;
    centers.push({ x: Math.cos(a) * spread, y: (c - (clusterCount - 1) / 2) * 1.2, z: Math.sin(a) * spread });
  }
  const counters: Record<number, number> = {};
  for (const node of graph.nodes) {
    const c = clusterOf[node.id];
    if (c === undefined) {
      pos[node.id] = scale(idle[node.id], 2.4);
      continue;
    }
    const i = (counters[c] = (counters[c] ?? 0) + 1);
    const center = centers[c] ?? { x: 0, y: 0, z: 0 };
    const phi = Math.acos(1 - (2 * (i + 0.5)) / 8);
    const theta = Math.PI * (1 + Math.sqrt(5)) * i;
    const r = 1.7 + hash01(node.id, 7) * 1.0;
    pos[node.id] = {
      x: center.x + r * Math.sin(phi) * Math.cos(theta),
      y: center.y + r * Math.cos(phi),
      z: center.z + r * Math.sin(phi) * Math.sin(theta),
    };
  }
  return pos;
}

function scale(v: Vec3, k: number): Vec3 {
  return { x: v.x * k, y: v.y * k, z: v.z * k };
}
