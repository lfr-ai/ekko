import { afterEach, describe, expect, it, vi } from "vitest";
import { ApiClientError, apiClient } from "@/infrastructure/api";

function _stubFetch(body: unknown, status = 200) {
  const payload = typeof body === "string" ? body : JSON.stringify(body);
  vi.stubGlobal("fetch", vi.fn().mockResolvedValue(new Response(payload, { status })));
}

afterEach(() => {
  vi.unstubAllGlobals();
});

describe("apiClient.summarizeChunks", () => {
  it("posts the chunks and returns the summary", async () => {
    _stubFetch({ summary: "A concise summary." });

    const result = await apiClient.summarizeChunks(["First chunk.", "Second chunk."]);

    expect(result.summary).toBe("A concise summary.");
  });

  it("surfaces the server-provided error detail and status", async () => {
    _stubFetch({ detail: "Request could not be processed" }, 422);

    const error = await apiClient.summarizeChunks(["Some text"]).catch((caught: unknown) => caught);

    expect(error).toBeInstanceOf(ApiClientError);
    expect(error).toMatchObject({ message: "Request could not be processed", status: 422 });
  });

  it("includes optional template in request", async () => {
    const fetchSpy = vi
      .fn<typeof fetch>()
      .mockResolvedValue(new Response(JSON.stringify({ summary: "Result" })));
    vi.stubGlobal("fetch", fetchSpy);

    await apiClient.summarizeChunks(["chunk"], "## Summary\n{{content}}");

    expect(fetchSpy).toHaveBeenCalledWith(
      "/summarize",
      expect.objectContaining({
        body: JSON.stringify({
          chunks: ["chunk"],
          summary_format_template: "## Summary\n{{content}}",
        }),
      }),
    );
  });
});

class FakeEventSource extends EventTarget {
  static instances: FakeEventSource[] = [];
  close = vi.fn();

  constructor() {
    super();
    FakeEventSource.instances.push(this);
  }
}

describe("apiClient.streamRecording", () => {
  function connect() {
    FakeEventSource.instances = [];
    vi.stubGlobal("EventSource", FakeEventSource);
    const controller = new AbortController();
    const onSegment = vi.fn();
    const result = apiClient.streamRecording(onSegment, controller.signal);
    const source = FakeEventSource.instances[0];
    if (!source) throw new Error("Expected an SSE subscription");
    return { controller, onSegment, result, source };
  }

  it("decodes named transcript events and closes normally on finalization", async () => {
    const { source, result, onSegment } = connect();
    const segment = {
      text: "Live speech.",
      source: "microphone",
      timestamp: "2026-01-01T00:00:00Z",
      session_id: null,
    };
    source.dispatchEvent(new MessageEvent("transcript", { data: JSON.stringify(segment) }));
    source.dispatchEvent(new MessageEvent("stream_finalized", { data: "{}" }));
    await result;
    expect(onSegment).toHaveBeenCalledWith(segment);
    expect(source.close).toHaveBeenCalledOnce();
  });

  it("rejects malformed transcript data without reconnecting", async () => {
    const { source, result } = connect();
    const rejected = expect(result).rejects.toBeInstanceOf(ApiClientError);
    source.dispatchEvent(new MessageEvent("transcript", { data: "not JSON" }));
    await rejected;
    expect(source.close).toHaveBeenCalledOnce();
    expect(FakeEventSource.instances).toHaveLength(1);
  });

  it("rejects a disconnected stream but resolves intentional abort", async () => {
    const disconnected = connect();
    const rejected = expect(disconnected.result).rejects.toThrow("connection failed");
    disconnected.source.dispatchEvent(new Event("error"));
    await rejected;
    const aborted = connect();
    aborted.controller.abort();
    await aborted.result;
    expect(aborted.source.close).toHaveBeenCalledOnce();
  });
});
