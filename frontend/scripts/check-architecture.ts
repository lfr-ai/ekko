#!/usr/bin/env node
// Frontend Clean Architecture boundary checker.
//
// Mirrors the backend's backend/.importlinter contract: the
// backend enforces layer boundaries with import-linter, and this is the
// frontend equivalent. It is intentionally dependency-free (pure Node) so it
// runs in CI and locally even when node_modules is degraded.
//
// Dependencies flow inward. Each layer may import from itself, from the layers
// in its allowed set, and from `lib` (shared leaf utilities). Any other
// cross-layer import is a violation.
//
// Usage: bun ./scripts/check-architecture.ts   (exit 0 = clean, 1 = violations)

import { readdirSync, readFileSync, statSync } from "node:fs";
import { dirname, join, relative, resolve, sep } from "node:path";
import { fileURLToPath } from "node:url";

const _SCRIPT_DIR = dirname(fileURLToPath(import.meta.url));
const _SRC = resolve(_SCRIPT_DIR, "..", "src");

/**
 * Allowed inward dependency targets per layer.
 * Read as: files in <key> may import from any layer listed in the value set.
 */
const _ALLOWED: Record<string, Set<string>> = {
  domain: new Set(["domain", "lib"]),
  infrastructure: new Set(["infrastructure", "domain", "lib"]),
  application: new Set(["application", "infrastructure", "domain", "lib"]),
  presentation: new Set(["presentation", "application", "domain", "lib"]),
  router: new Set(["router", "presentation", "application", "domain", "lib"]),
  lib: new Set(["lib"]),
};
const _LAYERS = new Set(Object.keys(_ALLOWED));

const _SOURCE_PATTERNS = [
  /\bfrom\s*["']([^"']+)["']/g, // import ... from "x" / export ... from "x"
  /\bimport\s*\(\s*["']([^"']+)["']/g, // dynamic import("x")
  /^\s*import\s+["']([^"']+)["']/gm, // side-effect import "x"
];

/** Recursively collect .ts/.tsx source files under a directory, skipping tests. */
function collectSourceFiles(dir: string): string[] {
  const out: string[] = [];
  for (const entry of readdirSync(dir)) {
    const full = join(dir, entry);
    if (statSync(full).isDirectory()) {
      out.push(...collectSourceFiles(full));
      continue;
    }
    if (!/\.tsx?$/.test(entry)) continue;
    if (/\.(test|spec)\.tsx?$/.test(entry)) continue;
    if (/\.d\.ts$/.test(entry)) continue;
    out.push(full);
  }
  return out;
}

/** Layer of a path relative to src/, or null for composition-root files. */
function layerOf(relPathFromSrc: string): string | null {
  const parts = relPathFromSrc.split(sep);
  const first = parts[0];
  return first && _LAYERS.has(first) ? first : null;
}

/** Resolve an import specifier to a target layer, or null when out of scope. */
function targetLayerOf(spec: string, fileDir: string): string | null {
  let relPath: string;
  if (spec.startsWith("@/")) {
    relPath = spec.slice(2);
  } else if (spec.startsWith(".")) {
    const resolved = resolve(fileDir, spec);
    relPath = relative(_SRC, resolved);
    if (relPath.startsWith("..")) return null; // escapes src/
  } else {
    return null; // external dependency
  }
  const parts = relPath.split(/[\\/]/);
  const first = parts[0];
  return first && _LAYERS.has(first) ? first : null;
}

function extractSpecifiers(text: string): Set<string> {
  const specs = new Set<string>();
  for (const pattern of _SOURCE_PATTERNS) {
    pattern.lastIndex = 0;
    let match: RegExpExecArray | null = null;
    // biome-ignore lint/suspicious/noAssignInExpressions: RegExp.exec() pattern
    while ((match = pattern.exec(text)) !== null) {
      const spec = match[1];
      if (spec) specs.add(spec);
    }
  }
  return specs;
}

interface Violation {
  file: string;
  sourceLayer: string;
  targetLayer: string;
  spec: string;
}

function main(): number {
  const violations: Violation[] = [];
  for (const file of collectSourceFiles(_SRC)) {
    const relFromSrc = relative(_SRC, file);
    const sourceLayer = layerOf(relFromSrc);
    if (sourceLayer === null) continue; // App.tsx / main.tsx composition root

    const text = readFileSync(file, "utf8");
    for (const spec of extractSpecifiers(text)) {
      const targetLayer = targetLayerOf(spec, dirname(file));
      if (targetLayer === null || targetLayer === sourceLayer) continue;
      if (_ALLOWED[sourceLayer]?.has(targetLayer)) continue;
      violations.push({
        file: relative(resolve(_SRC, ".."), file).replace(/\\/g, "/"),
        sourceLayer,
        targetLayer,
        spec,
      });
    }
  }

  if (violations.length === 0) {
    // biome-ignore lint/suspicious/noConsole: CLI script
    console.log("Clean Architecture boundaries KEPT (frontend).");
    return 0;
  }

  // biome-ignore lint/suspicious/noConsole: CLI script
  console.error(`Clean Architecture boundary violations (frontend): ${violations.length}`);
  for (const v of violations) {
    // biome-ignore lint/suspicious/noConsole: CLI script
    console.error(`  ${v.file}: '${v.sourceLayer}' must not import '${v.targetLayer}' (${v.spec})`);
  }
  return 1;
}

process.exit(main());
