import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it, vi } from "vitest";
import type { SummarizeChunks } from "@/domain/models";
import { SummarizePanel } from "@/presentation/components/summarize-panel";

function _renderPage(summarize: SummarizeChunks) {
  const queryClient = new QueryClient({
    defaultOptions: { queries: { retry: false }, mutations: { retry: false } },
  });
  return render(
    <QueryClientProvider client={queryClient}>
      <SummarizePanel summarize={summarize} />
    </QueryClientProvider>,
  );
}

describe("SummarizePanel", () => {
  it("submits the pasted transcript and renders the summary", async () => {
    const summarize = vi.fn<SummarizeChunks>().mockResolvedValue({ summary: "A concise summary." });
    const user = userEvent.setup();
    _renderPage(summarize);

    await user.type(screen.getByLabelText("Transcript"), "Hello there, this is a transcript.");
    await user.click(screen.getByRole("button", { name: "Summarize" }));

    expect(await screen.findByText("A concise summary.")).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Copy summary" })).toBeInTheDocument();
    expect(summarize).toHaveBeenCalledWith(["Hello there, this is a transcript."]);
  });

  it("splits paragraphs into chunks and submits with Ctrl+Enter", async () => {
    const summarize = vi.fn<SummarizeChunks>().mockResolvedValue({ summary: "Done." });
    const user = userEvent.setup();
    _renderPage(summarize);

    await user.type(screen.getByLabelText("Transcript"), "First.{Enter}{Enter}Second.");
    expect(screen.getByText(/2 paragraphs/)).toBeInTheDocument();
    await user.keyboard("{Control>}{Enter}{/Control}");

    expect(await screen.findByText("Done.")).toBeInTheDocument();
    expect(summarize).toHaveBeenCalledWith(["First.", "Second."]);
  });

  it("focuses the transcript when its native label is clicked", async () => {
    const user = userEvent.setup();
    _renderPage(vi.fn());

    await user.click(screen.getByText("Transcript"));

    expect(screen.getByRole("textbox", { name: "Transcript" })).toHaveFocus();
  });

  it("disables submission until there is transcript text", () => {
    _renderPage(vi.fn());

    expect(screen.getByRole("button", { name: "Summarize" })).toBeDisabled();
  });

  it("announces failures", async () => {
    const summarize = vi
      .fn<SummarizeChunks>()
      .mockRejectedValue(new Error("Request could not be processed"));
    const user = userEvent.setup();
    _renderPage(summarize);

    await user.type(screen.getByLabelText("Transcript"), "Some transcript text.");
    await user.click(screen.getByRole("button", { name: "Summarize" }));

    expect(await screen.findByRole("alert")).toHaveTextContent("Request could not be processed");
  });
});
