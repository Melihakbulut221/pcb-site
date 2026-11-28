import fs from 'node:fs';
import path from 'node:path';

export interface Part { ref: string; value: string; footprint: string; side: 'F' | 'B'; x: number; y: number; box: [number, number, number, number]; }
export interface Board {
  width_mm: number; height_mm: number; thickness_mm: number | null;
  copper_layers: { name: string; thickness_um: number | null }[];
  vias: number; nets: number; parts: Part[];
  checks: { drc: number | null; erc: number | null; parity: number | null; unrouted?: number | null };
  files: Record<string, number>; source: string; kicad_version: string;
}

/** board.json written by tools/export_kicad.py, or null for projects without a board. */
export function loadBoard(slug: string): Board | null {
  const f = path.join(process.cwd(), 'public', 'p', slug, 'board.json');
  return fs.existsSync(f) ? JSON.parse(fs.readFileSync(f, 'utf8')) : null;
}

export function fileSize(bytes: number): string {
  if (bytes >= 1e6) return `${(bytes / 1e6).toFixed(1)} MB`;
  return `${Math.max(1, Math.round(bytes / 1e3))} kB`;
}

/** loop.mp4 written by tools/make_loop.mjs: the board turning once. */
export function hasLoop(slug: string): boolean {
  return fs.existsSync(path.join(process.cwd(), 'public', 'p', slug, 'loop.mp4'));
}
