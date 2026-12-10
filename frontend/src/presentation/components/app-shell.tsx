import { AudioLinesIcon, GithubIcon } from "lucide-react";
import type { ReactNode } from "react";
import { ThemeToggle } from "@/presentation/components/theme-toggle";
import { Button } from "@/presentation/components/ui/button";

const _REPOSITORY_URL = "https://github.com/lfr-ai/ekko";
const _MAIN_CONTENT_ID = "main-content";

interface AppShellProps {
  readonly children: ReactNode;
}

export function AppShell({ children }: AppShellProps): React.JSX.Element {
  return (
    <div className="relative isolate flex min-h-svh flex-col">
      <div
        aria-hidden="true"
        className="pointer-events-none absolute inset-x-0 top-0 -z-10 h-96 bg-gradient-to-b from-muted/70 to-transparent"
      />
      <a
        className="sr-only rounded-md bg-background px-3 py-2 text-sm font-medium shadow focus:not-sr-only focus:fixed focus:top-3 focus:left-3 focus:z-50"
        href={`#${_MAIN_CONTENT_ID}`}
      >
        Skip to content
      </a>
      <header className="sticky top-0 z-10 border-b bg-background/80 backdrop-blur supports-[backdrop-filter]:bg-background/60">
        <div className="mx-auto flex h-14 w-full max-w-6xl items-center justify-between px-4 sm:px-6">
          <a
            className="flex items-center gap-2 rounded-md font-semibold tracking-tight outline-none focus-visible:ring-[3px] focus-visible:ring-ring/50"
            href="/"
          >
            <span className="flex size-7 items-center justify-center rounded-md bg-primary text-primary-foreground shadow-sm">
              <AudioLinesIcon aria-hidden="true" className="size-4" />
            </span>
            Ekko
          </a>
          <div className="flex items-center gap-1">
            <Button asChild size="icon" variant="ghost">
              <a
                aria-label="Source code on GitHub"
                href={_REPOSITORY_URL}
                rel="noreferrer"
                target="_blank"
              >
                <GithubIcon aria-hidden="true" />
              </a>
            </Button>
            <ThemeToggle />
          </div>
        </div>
      </header>
      <main
        className="mx-auto w-full max-w-6xl flex-1 px-4 py-10 outline-none sm:px-6 sm:py-14"
        id={_MAIN_CONTENT_ID}
        tabIndex={-1}
      >
        {children}
      </main>
      <footer className="border-t py-6 text-center text-xs text-muted-foreground">
        Open source · Personal data is anonymized before any text reaches a language model.
      </footer>
    </div>
  );
}
