/** Same-origin HTTP API client for EKKO recording workflow. */

import { z } from "zod";
import type { StopRecordingResult, SummarizeResult, TranscriptSegment } from "@/domain/models";

const _REQUEST_TIMEOUT_MS = 30_000;
const _SUMMARIZE_TIMEOUT_MS = 120_000;

const _ErrorResponseSchema = z.object({ detail: z.string() });

const _StopRecordingSchema = z.object({
  status: z.literal("stopped"),
  session_id: z.string(),
  final_transcript: z.string(),
  duration_seconds: z.number().nonnegative(),
  segment_count: z.number().nonnegative(),
  stopped_at: z.string(), // ISO 8601
});

const _SummarizeResponseSchema = z.object({
  summary: z.string(),
});

const _TranscriptSegmentSchema = z.object({
  text: z.string(),
  source: z.enum(["microphone", "system"]),
  timestamp: z.iso.datetime({ offset: true }),
  session_id: z.string().nullable(),
});

export class ApiClientError extends Error {
  constructor(
    message: string,
    public readonly status: number,
  ) {
    super(message);
    this.name = "ApiClientError";
  }
}

type RequestOptions = RequestInit & { timeoutMs?: number };

async function _request<T>(
  url: string,
  schema: z.ZodType<T>,
  { timeoutMs = _REQUEST_TIMEOUT_MS, ...init }: RequestOptions,
): Promise<T> {
  const response = await fetch(url, { ...init, signal: AbortSignal.timeout(timeoutMs) });
  const body: unknown = await response.json().catch(() => null);

  if (!response.ok) {
    const errorParse = _ErrorResponseSchema.safeParse(body);
    const message = errorParse.success
      ? errorParse.data.detail
      : `Request to ${url} failed with status ${response.status}.`;
    throw new ApiClientError(message, response.status);
  }

  const parsed = schema.safeParse(body);
  if (!parsed.success) {
    throw new ApiClientError(
      `Invalid response from ${url}: ${parsed.error.message}`,
      response.status,
    );
  }

  return parsed.data;
}

export const apiClient = {
  /**
   * Stream recording transcript segments via native EventSource.
   * Expects server to send SSE events with event:'transcript' and JSON data.
   * Rejects on parse error or network failure; does NOT auto-restart on error.
   */
  streamRecording(
    onSegment: (segment: TranscriptSegment) => void,
    signal: AbortSignal,
  ): Promise<void> {
    return new Promise<void>((resolve, reject) => {
      if (signal.aborted) {
        resolve();
        return;
      }
      const eventSource = new EventSource("/transcripts/stream");
      let closed = false;

      const cleanup = (): void => {
        closed = true;
        eventSource.close();
        signal.removeEventListener("abort", onAbort);
      };
      const onAbort = (): void => {
        cleanup();
        resolve();
      };
      signal.addEventListener("abort", onAbort, { once: true });

      eventSource.addEventListener("transcript", (event: Event) => {
        if (closed) return;
        try {
          if (!(event instanceof MessageEvent) || typeof event.data !== "string") {
            throw new Error("Invalid transcript event");
          }
          const data: unknown = JSON.parse(event.data);
          const parsed = _TranscriptSegmentSchema.safeParse(data);
          if (!parsed.success) {
            throw new Error(`Invalid segment: ${parsed.error.message}`);
          }
          onSegment(parsed.data);
        } catch (error) {
          cleanup();
          reject(
            new ApiClientError(
              error instanceof Error ? error.message : "Failed to parse transcript segment",
              400,
            ),
          );
        }
      });

      eventSource.addEventListener("stream_finalized", () => {
        if (closed) return;
        cleanup();
        resolve();
      });

      eventSource.addEventListener("error", () => {
        if (closed) return;
        cleanup();
        reject(new ApiClientError("Transcript stream connection failed", 503));
      });
    });
  },

  async startRecording(): Promise<void> {
    await _request("/stream/start", z.object({ status: z.literal("started") }), {
      method: "POST",
      headers: { "Content-Type": "application/json" },
    });
  },

  async stopRecording(): Promise<StopRecordingResult> {
    return _request("/stream/stop", _StopRecordingSchema, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      timeoutMs: _SUMMARIZE_TIMEOUT_MS,
    });
  },

  /**
   * Summarize chunks with optional format template.
   * Canonical backend contract: {chunks, summary_format_template}
   * Format guidance is plain text; managed system prompts remain server-owned.
   */
  async summarizeChunks(
    chunks: ReadonlyArray<string>,
    summaryFormatTemplate?: string,
  ): Promise<SummarizeResult> {
    const response = await _request("/summarize", _SummarizeResponseSchema, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        chunks,
        summary_format_template: summaryFormatTemplate || null,
      }),
      timeoutMs: _SUMMARIZE_TIMEOUT_MS,
    });

    return {
      summary: response.summary,
    };
  },

  /**
   * Best-effort stop signal on page unload via sendBeacon.
   * Does not wait for response; suitable for beforeunload/pagehide handlers.
   */
  beaconStopRecording(): void {
    navigator.sendBeacon("/stream/stop");
  },
};
