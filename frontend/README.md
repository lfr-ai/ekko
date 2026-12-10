# Ekko frontend

React, TypeScript, Vite, Tailwind CSS v4, shadcn/ui, and TanStack Query.
Run `task install` from the repository root before using package scripts.

## Architecture

- `domain/`: shared UI data contracts and value types
- `application/`: hooks, state, and query orchestration
- `infrastructure/`: API clients and runtime environment wiring
- `presentation/`: pages and UI components only
- `lib/`: small shared utilities

`src/main.tsx` composes providers; `src/App.tsx` composes the tabbed UI.
Add shadcn primitives with `bun run ui:add <component>`; compose application
behavior outside `src/presentation/components/ui/`.

## Conventions

- TypeScript strict mode and named exports
- Functional components with explicit return types
- Semantic Tailwind tokens only
- Keep logic shallow in components; move complexity to hooks/utilities
- No magic numbers in runtime logic; use named constants

## Quality Checks

Run these before merging:

- `bun run lint`
- `bun run typecheck`
- `bun run test` (Vitest component and client tests)
- `bun run test:coverage`
- `bun run arch:check`
- `bun run build`
- `bun run test:e2e` (mocked browser journeys; Vite only, no backend)
- `bun run test:e2e:fullstack` (Playwright against the real API)

## Test suites

| Suite | Location | Runner | Backend |
| --- | --- | --- | --- |
| Unit and component | `tests/unit/` | Vitest (`vitest.config.ts`) | none |
| Browser (mocked) | `tests/browser/` | Playwright (`playwright.config.ts`) | routes mocked in `tests/browser/fixtures.ts` |
| Full-stack E2E | `e2e/` | Playwright (`e2e/playwright.config.ts`) | real FastAPI app |

Install browsers once with `bun run test:e2e:install`. The browser suite uses
UI port 4173 (`PLAYWRIGHT_FRONTEND_PORT`); the full-stack suite uses API port
8001 (`PLAYWRIGHT_BACKEND_PORT`) and UI port 4175 (`PLAYWRIGHT_FULLSTACK_PORT`)
and needs the backend's Python dependencies (`task install`). The development
proxy uses `EKKO_SERVER__PORT` when set (default 8000); it is server-only and
never exposed through Vite's public environment prefix.

## Notes

- Bundle analyzer is opt-in: set `ANALYZE_BUNDLE=true` for build profiling.
- Keep docs short and current; remove stale details rather than expanding prose.
