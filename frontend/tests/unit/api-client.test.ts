import { afterEach, describe, expect, it, vi } from "vitest";
import { ApiClientError, apiClient } from "@/infrastructure/api";

function _stubFetch(body: unknown, status = 200) {
  const payload = typeof body === "string" ? body : JSON.stringify(body);
  const fetchMock = vi.fn().mockResolvedValue(new Response(payload, { status }));
  vi.stubGlobal("fetch", fetchMock);
  return fetchMock;
}

afterEach(() => {
  vi.unstubAllGlobals();
});

describe("apiClient.summarize", () => {
  it("posts the chunks and returns the summary", async () => {
    const fetchMock = _stubFetch({ summary: "A concise summary." });

    const result = await apiClient.summarize(["First chunk.", "Second chunk."]);

    expect(result.summary).toBe("A concise summary.");
    const [url, options] = fetchMock.mock.calls[0] ?? [];
    expect(url).toBe("/summarize");
    expect(JSON.parse(String(options?.body))).toEqual({
      chunks: ["First chunk.", "Second chunk."],
    });
  });

  it("surfaces the server-provided error detail and status", async () => {
    _stubFetch({ detail: "Request could not be processed" }, 422);

    const error = await apiClient.summarize(["Some text"]).catch((caught: unknown) => caught);

    expect(error).toBeInstanceOf(ApiClientError);
    expect(error).toMatchObject({ message: "Request could not be processed", status: 422 });
  });

  it("rejects a malformed success response", async () => {
    _stubFetch({ text: "x" });

    await expect(apiClient.summarize(["Some text"])).rejects.toThrow(
      "Invalid response from /summarize.",
    );
  });

  it("falls back to the status when the error body has no detail", async () => {
    _stubFetch("oops", 502);

    await expect(apiClient.summarize(["Some text"])).rejects.toThrow(
      "Request to /summarize failed with status 502.",
    );
  });
});

describe("apiClient.loadPromptCatalog", () => {
  it("requests the catalog and omits absent optional fields", async () => {
    const fetchMock = _stubFetch({
      prompts: [
        { content: "Summarize.", key: "summary_chunks", version: "3" },
        { content: null, key: "no_content", version: null },
        { key: "bare" },
      ],
      selector: "langfuse",
    });

    const catalog = await apiClient.loadPromptCatalog(true);

    expect(fetchMock.mock.calls[0]?.[0]).toBe("/prompts?include_content=true");
    expect(catalog).toEqual({
      prompts: [
        { content: "Summarize.", key: "summary_chunks", version: "3" },
        { key: "no_content" },
        { key: "bare" },
      ],
      selector: "langfuse",
    });
  });

  it.each([
    { label: "missing selector", body: { prompts: [] } },
    { label: "prompt without key", body: { prompts: [{ content: "x" }], selector: "s" } },
    { label: "non-array prompts", body: { prompts: {}, selector: "s" } },
  ])("rejects a $label payload", async ({ body }) => {
    _stubFetch(body);

    await expect(apiClient.loadPromptCatalog(false)).rejects.toThrow(/Invalid response/);
  });

  it("reports the status when the catalog request fails", async () => {
    _stubFetch("unavailable", 503);

    await expect(apiClient.loadPromptCatalog(false)).rejects.toThrow("failed with status 503");
  });
});
