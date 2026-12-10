import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, describe, expect, it, vi } from "vitest";
import { App } from "@/App";
import { TooltipProvider } from "@/presentation/components/ui/tooltip";

describe("App", () => {
  afterEach(() => {
    vi.unstubAllGlobals();
  });

  it("renders the summarize view and switches to the prompt catalog", async () => {
    const user = userEvent.setup();
    vi.stubGlobal(
      "fetch",
      vi.fn().mockResolvedValue(
        Response.json({
          prompts: [{ content: null, key: "summary_chunks", version: null }],
          selector: "filesystem",
        }),
      ),
    );

    render(
      <QueryClientProvider client={new QueryClient()}>
        <TooltipProvider>
          <App />
        </TooltipProvider>
      </QueryClientProvider>,
    );

    expect(
      screen.getByRole("heading", { level: 1, name: "Conversation summaries" }),
    ).toBeInTheDocument();
    expect(screen.getByLabelText("Transcript")).toBeInTheDocument();

    await user.click(screen.getByRole("tab", { name: "Prompts" }));

    expect(await screen.findByRole("heading", { name: "Prompt catalog" })).toBeInTheDocument();
    expect(await screen.findByRole("heading", { name: "summary_chunks" })).toBeInTheDocument();
  });
});
