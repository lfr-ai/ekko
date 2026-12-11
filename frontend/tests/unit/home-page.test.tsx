import { describe, expect, it, vi } from "vitest";
import { HomePage } from "@/presentation/pages";
import { render, screen, userEvent } from "../test-utils";

describe("HomePage", () => {
  it("renders the summarize view and switches to the prompt catalog", async () => {
    const user = userEvent.setup();
    const loadCatalog = vi.fn().mockResolvedValue({
      prompts: [{ content: null, key: "summary_chunks", version: null }],
      selector: "filesystem",
    });

    render(<HomePage loadCatalog={loadCatalog} summarize={vi.fn()} />);

    expect(
      screen.getByRole("heading", { level: 1, name: "Conversation summaries" }),
    ).toBeInTheDocument();
    expect(screen.getByLabelText("Transcript")).toBeInTheDocument();

    await user.click(screen.getByRole("tab", { name: "Prompts" }));

    expect(await screen.findByRole("heading", { name: "Prompt catalog" })).toBeInTheDocument();
    expect(await screen.findByRole("heading", { name: "summary_chunks" })).toBeInTheDocument();
  });
});
