import { describe, expect, it, vi } from "vitest";
import type { LoadPromptCatalog } from "@/domain/models";
import { PromptCatalogPanel } from "@/presentation/components/prompt-catalog-panel";
import { render, screen, userEvent } from "../test-utils";

describe("PromptCatalogPanel", () => {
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
    render(<PromptCatalogPanel loadCatalog={loadCatalog} />);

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
    render(
      <PromptCatalogPanel
        loadCatalog={vi
          .fn<LoadPromptCatalog>()
          .mockResolvedValue({ prompts: [], selector: "langfuse" })}
      />,
    );

    expect(await screen.findByText("No prompts are registered.")).toBeInTheDocument();
  });

  it("announces loading failures", async () => {
    const loadCatalog = vi.fn<LoadPromptCatalog>().mockRejectedValue(new Error("Unavailable"));
    render(<PromptCatalogPanel loadCatalog={loadCatalog} />);

    expect(await screen.findByRole("alert")).toHaveTextContent("Unavailable");
  });
});
