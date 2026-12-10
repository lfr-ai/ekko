// @vitest-environment node

import { afterEach, describe, expect, it, vi } from "vitest";
import { loadPromptCatalog } from "@/infrastructure/api/prompt-catalog-client";

describe("loadPromptCatalog (REST)", () => {
  afterEach(() => {
    vi.unstubAllGlobals();
  });

  it("builds URL with include_content query parameter", async () => {
    const fetchMock = vi.fn().mockResolvedValue(
      new Response(
        JSON.stringify({
          prompts: [{ content: "Template", key: "summary_chunks", version: "3" }],
          selector: "filesystem",
        }),
        { headers: { "Content-Type": "application/json" }, status: 200 },
      ),
    );
    vi.stubGlobal("fetch", fetchMock);

    await loadPromptCatalog(true);

    const [url] = fetchMock.mock.calls[0] ?? [];
    expect(String(url)).toContain("/prompts");
    expect(String(url)).toContain("include_content=true");
  });

  it("maps null content and version to undefined", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn().mockResolvedValue(
        new Response(
          JSON.stringify({
            prompts: [
              { content: "Template", key: "with_content", version: "local-1a2b3c4d" },
              { content: null, key: "without_content", version: null },
            ],
            selector: "filesystem",
          }),
          { headers: { "Content-Type": "application/json" }, status: 200 },
        ),
      ),
    );

    const catalog = await loadPromptCatalog(false);

    expect(catalog.prompts[0]?.content).toBe("Template");
    expect(catalog.prompts[0]?.version).toBe("local-1a2b3c4d");
    expect(catalog.prompts[1]?.content).toBeUndefined();
    expect(catalog.prompts[1]?.version).toBeUndefined();
  });

  it("surfaces error details from response", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn().mockResolvedValue(
        new Response(JSON.stringify({ detail: "Prompt source unavailable" }), {
          headers: { "Content-Type": "application/json" },
          status: 500,
        }),
      ),
    );

    await expect(loadPromptCatalog(false)).rejects.toThrow("Prompt source unavailable");
  });

  it("surfaces default error when detail is missing", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn().mockResolvedValue(
        new Response(JSON.stringify({}), {
          headers: { "Content-Type": "application/json" },
          status: 503,
        }),
      ),
    );

    await expect(loadPromptCatalog(false)).rejects.toThrow("failed with status 503");
  });

  it.each([
    { data: { promptCatalog: { prompts: [], selector: "filesystem" } } },
    { prompts: [{ content: 42, key: "invalid", version: null }], selector: "filesystem" },
    { prompts: [{ content: null, key: "no_version" }], selector: "filesystem" },
    { prompts: [], selector: null },
  ])("rejects malformed catalog responses: %j", async (body) => {
    vi.stubGlobal("fetch", vi.fn().mockResolvedValue(new Response(JSON.stringify(body))));

    await expect(loadPromptCatalog(false)).rejects.toThrow("Prompt catalog response is invalid.");
  });
});
