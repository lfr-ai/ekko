import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { type RenderOptions, type RenderResult, render } from "@testing-library/react";
import type { ReactElement, ReactNode } from "react";
import { TooltipProvider } from "@/presentation/components/ui/tooltip";

interface TestProvidersProps {
  readonly children: ReactNode;
  readonly queryClient: QueryClient;
}

function TestProviders({ children, queryClient }: TestProvidersProps): ReactElement {
  return (
    <QueryClientProvider client={queryClient}>
      <TooltipProvider>{children}</TooltipProvider>
    </QueryClientProvider>
  );
}

/** Render `ui` inside the app providers with a fresh, non-retrying query client. */
function renderWithProviders(ui: ReactElement, options?: RenderOptions): RenderResult {
  const queryClient = new QueryClient({
    defaultOptions: { queries: { retry: false, gcTime: 0 }, mutations: { retry: false } },
  });
  return render(<TestProviders queryClient={queryClient}>{ui}</TestProviders>, options);
}

export { screen, waitFor, within } from "@testing-library/react";
export { userEvent } from "@testing-library/user-event";
export { renderWithProviders as render };
