import "@fontsource-variable/inter";
import "@/presentation/styles/tailwind.css";
import { QueryClientProvider } from "@tanstack/react-query";
import { ThemeProvider } from "next-themes";
import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import { ErrorBoundary } from "react-error-boundary";
import { applicationQueryClient } from "@/application/query-client";
import { loadPromptCatalog } from "@/infrastructure/api/prompt-catalog-client";
import { summarizeChunks } from "@/infrastructure/api/summarize-client";
import { ErrorFallback } from "@/presentation/components/error-fallback";
import { Toaster } from "@/presentation/components/ui/sonner";
import { TooltipProvider } from "@/presentation/components/ui/tooltip";
import { HomePage } from "@/presentation/pages";

const root = document.getElementById("root");
if (!root) throw new Error("Ekko cannot start because the #root element is missing.");

createRoot(root).render(
  <StrictMode>
    <ThemeProvider attribute="class" defaultTheme="system" disableTransitionOnChange enableSystem>
      <ErrorBoundary
        FallbackComponent={ErrorFallback}
        onReset={() => applicationQueryClient.clear()}
      >
        <QueryClientProvider client={applicationQueryClient}>
          <TooltipProvider>
            <HomePage loadCatalog={loadPromptCatalog} summarize={summarizeChunks} />
            <Toaster />
          </TooltipProvider>
        </QueryClientProvider>
      </ErrorBoundary>
    </ThemeProvider>
  </StrictMode>,
);
