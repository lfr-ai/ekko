import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it, vi } from "vitest";
import type { LoadPromptCatalog } from "@/domain/models/prompt-catalog";
import { PromptCatalogPage } from "@/presentation/pages/prompt-catalog-page";

function _renderPage(loadCatalog: LoadPromptCatalog) {
  const queryClient = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  return render(
    <QueryClientProvider client={queryClient}>
      <PromptCatalogPage loadCatalog={loadCatalog} />
    </QueryClientProvider>,
  );
}

describe("PromptCatalogPage", () => {
  it("loads keys first and refetches content when selected", async () => {
    const loadCatalog = vi.fn<LoadPromptCatalog>().mockImplementation(async (includeContent) => ({
      prompts: [
        {
          ...(includeContent ? { content: "Summarize this content", version: "7" } : {}),
          key: "summary_chunks",
        },
      ],
      selector: "filesystem",
    }));
    const user = userEvent.setup();
    _renderPage(loadCatalog);

    expect(await screen.findByRole("heading", { name: "summary_chunks" })).toBeInTheDocument();
    expect(screen.getByText("Source: filesystem")).toBeInTheDocument();
    expect(loadCatalog).toHaveBeenCalledWith(false);
    expect(screen.queryByText("Summarize this content")).not.toBeInTheDocument();
    expect(screen.queryByText("v7")).not.toBeInTheDocument();

    await user.click(screen.getByRole("switch", { name: "Show content" }));

    expect(await screen.findByText("Summarize this content")).toBeInTheDocument();
    expect(screen.getByText("v7")).toBeInTheDocument();
    expect(loadCatalog).toHaveBeenLastCalledWith(true);
  });

  it("shows an empty state when no prompts are registered", async () => {
    _renderPage(
      vi.fn<LoadPromptCatalog>().mockResolvedValue({ prompts: [], selector: "langfuse" }),
    );

    expect(await screen.findByText("No prompts are registered.")).toBeInTheDocument();
  });

  it("announces loading failures", async () => {
    const loadCatalog = vi.fn<LoadPromptCatalog>().mockRejectedValue(new Error("Unavailable"));
    _renderPage(loadCatalog);

    expect(await screen.findByRole("alert")).toHaveTextContent("Unavailable");
  });
});
