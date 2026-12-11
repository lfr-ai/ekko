import "@fontsource-variable/inter";
import "@/presentation/styles/tailwind.css";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { ThemeProvider } from "next-themes";
import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import { ErrorBoundary } from "react-error-boundary";
import { apiClient } from "@/infrastructure/api";
import { ErrorFallback } from "@/presentation/components/error-fallback";
import { Toaster } from "@/presentation/components/ui/sonner";
import { TooltipProvider } from "@/presentation/components/ui/tooltip";
import { HomePage } from "@/presentation/pages";

const _QUERY_CLIENT = new QueryClient({
  defaultOptions: {
    mutations: { retry: false },
    queries: { refetchOnWindowFocus: false, retry: 1 },
  },
});

const _ROOT_ELEMENT = document.getElementById("root");
if (!_ROOT_ELEMENT) throw new Error("Ekko cannot start because the #root element is missing.");

createRoot(_ROOT_ELEMENT).render(
  <StrictMode>
    <ThemeProvider attribute="class" defaultTheme="system" disableTransitionOnChange enableSystem>
      <ErrorBoundary FallbackComponent={ErrorFallback} onReset={() => _QUERY_CLIENT.clear()}>
        <QueryClientProvider client={_QUERY_CLIENT}>
          <TooltipProvider>
            <HomePage loadCatalog={apiClient.loadPromptCatalog} summarize={apiClient.summarize} />
            <Toaster />
          </TooltipProvider>
        </QueryClientProvider>
      </ErrorBoundary>
    </ThemeProvider>
  </StrictMode>,
);
