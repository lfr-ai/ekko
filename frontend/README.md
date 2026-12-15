# EKKO frontend

React, TypeScript, Vite, Tailwind CSS v4, and shadcn/ui.
Run `task bootstrap` from the repository root before using package scripts.

## Architecture

- `domain/`: shared UI data contracts and value types
- `application/`: hooks that take their API functions as parameters
- `infrastructure/`: the zod-validated `apiClient` and runtime environment wiring
- `presentation/`: `pages/` holds the top-level page; `components/` holds its sections
  and `components/ui/` the shadcn primitives
- `lib/`: small shared utilities

Each layer folder exposes an `index.ts` barrel; import from it, not from individual files.
Biome `noRestrictedImports` overrides in `biome.json` enforce the layer boundaries.
`src/app.ts` is the entry point; `src/bootstrap.tsx` is the composition root that wires
providers and injects `apiClient` methods into `presentation/pages/home-page.tsx`.
Add shadcn primitives with `bun run ui:add <component>`; compose application
behavior outside `src/presentation/components/ui/`.

## Conventions

- TypeScript strict mode and named exports
- Functional components with explicit return types
- Semantic Tailwind tokens only
- Keep logic shallow in components; move complexity to hooks/utilities
- No magic numbers in runtime logic; use named constants

## Component workbench

Browse UI components in isolation with Storybook: `task frontend:storybook`
runs the dev server on port 6006. Stories live in `.storybook/stories/` as
typed CSF3 `*.stories.tsx` files. A global decorator in `.storybook/preview.tsx`
supplies the app providers in the application's single light theme. Feature stories use
the fixtures in `.storybook/stories/fixtures.ts`, so they make no network calls.
`tests/unit/stories.test.tsx` renders every story in Vitest and runs its play
function.

## Quality Checks

Run these before merging:

- `bun run lint` (Biome, including layer boundaries)
- `bun run typecheck`
- `bun run test` (Vitest component and client tests)
- `bun run test:coverage`
- `bun run build`
- `task frontend:storybook:build` (verify Storybook compiles)
- `bun run test:browser` (mocked browser journeys; Vite only, no backend)
- `bun run test:e2e` (Playwright against the real API)

## Test suites

| Suite | Location | Runner | Backend |
| --- | --- | --- | --- |
| Unit and component | `tests/unit/` | Vitest (`vitest.config.ts`) | none |
| Browser (mocked) | `tests/browser/` | Playwright (`playwright.config.ts`) | routes mocked in `tests/browser/fixtures.ts` |
| Full-stack E2E | `e2e/` | Playwright (`e2e/playwright.config.ts`) | real FastAPI app |

Install browsers once with `bun run playwright:install`. The browser suite uses
UI port 4173 (`PLAYWRIGHT_FRONTEND_PORT`); the full-stack suite uses API port
8001 (`PLAYWRIGHT_BACKEND_PORT`) and UI port 4175 (`PLAYWRIGHT_FULLSTACK_PORT`).
A second pair, 8002/4176 (`PLAYWRIGHT_RECORDING_BACKEND_PORT` /
`PLAYWRIGHT_RECORDING_FRONTEND_PORT`), exercises real recording routes and SSE
with deterministic hardware/provider boundaries. These suites need the backend's
Python dependencies (`task bootstrap`). The development
proxy uses `EKKO_SERVER__PORT` when set (default 8000); it is server-only and
never exposed through Vite's public environment prefix.

## Notes

- Bundle analyzer is opt-in: set `ANALYZE_BUNDLE=true` for build profiling.
- The primary flow records desktop audio on the Windows backend host, shows live
  transcripts, and summarizes the finalized recording when stopped.
- **Summary template** starts with Overview, Decisions, Action items, and Open
  questions. It controls headings, writing style, detail, and topic focus; managed
  prompts stay server-side. Blank guidance uses the default, and **Reset to
  default** restores the editor. Edits remain in memory across tab switches.
- A disconnected live stream leaves the Stop control available to recover the
  authoritative transcript. Failed summaries can be retried without re-recording.
- `task dev:frontend` previews the UI without a backend; recording requires the
  running desktop backend and configured speech and LLM providers.
- Keep docs short and current; remove stale details rather than expanding prose.
