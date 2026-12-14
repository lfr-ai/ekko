import { test as base, expect } from "@playwright/test";

export const LIVE_TRANSCRIPT = "The team agreed to publish the release.";
export const FINAL_TRANSCRIPT = `${LIVE_TRANSCRIPT} Morgan will prepare the release notes.`;
export const SUMMARY_TEMPLATE = "## Decisions\n{{content}}\n## Next steps";
export const MOCK_SUMMARY =
  "## Decisions\nPublish the release.\n## Next steps\nPrepare release notes.";
const _SESSION_ID = "b9edff83-5aca-4198-bba8-a5189af89524";
const _RECORDING_TIME = "2026-12-11T12:00:00Z";

/** Mock API boundaries while exercising the real SSE decoder and recording UI. */
export const test = base.extend<{ mockApi: undefined }>({
  mockApi: [
    async ({ page }, use) => {
      await page.route("**/stream/status", (route) =>
        route.fulfill({
          json: {
            ready: true,
            disabled: false,
            current_state: "idle",
            session_id: null,
            recording_started_at: null,
            segment_count: 0,
            transcript_preview: "",
          },
        }),
      );
      await page.route("**/stream/start", (route) =>
        route.fulfill({ json: { status: "started", session_id: _SESSION_ID } }),
      );
      await page.route("**/stream/stop", (route) =>
        route.fulfill({
          json: {
            status: "stopped",
            session_id: _SESSION_ID,
            final_transcript: FINAL_TRANSCRIPT,
            duration_seconds: 4,
            segment_count: 2,
            stopped_at: _RECORDING_TIME,
          },
        }),
      );
      await page.route("**/summarize", (route) =>
        route.fulfill({ json: { summary: MOCK_SUMMARY } }),
      );
      // Mock only the transport here; the full-stack suite exercises native SSE.
      await page.addInitScript(
        ({ text, sessionId, timestamp }) => {
          class RecordingEventSource extends EventTarget {
            static readonly CONNECTING = 0;
            static readonly OPEN = 1;
            static readonly CLOSED = 2;
            readonly CONNECTING = 0;
            readonly OPEN = 1;
            readonly CLOSED = 2;
            readonly withCredentials = false;
            readonly url: string;
            readyState = 1;
            onerror: ((this: EventSource, event: Event) => unknown) | null = null;
            onopen: ((this: EventSource, event: Event) => unknown) | null = null;
            onmessage: ((this: EventSource, event: MessageEvent) => unknown) | null = null;
            private disconnect = (): void => {
              this.dispatchEvent(new Event("error"));
            };

            constructor(url: string | URL) {
              super();
              this.url = String(url);
              window.addEventListener("recording-test:disconnect", this.disconnect);
              queueMicrotask(() => {
                if (this.readyState !== this.OPEN) return;
                this.dispatchEvent(
                  new MessageEvent("transcript", {
                    data: JSON.stringify({
                      text,
                      source: "microphone",
                      timestamp,
                      session_id: sessionId,
                    }),
                  }),
                );
              });
            }

            close(): void {
              this.readyState = this.CLOSED;
              window.removeEventListener("recording-test:disconnect", this.disconnect);
            }
          }
          Object.defineProperty(window, "EventSource", { value: RecordingEventSource });
        },
        { text: LIVE_TRANSCRIPT, sessionId: _SESSION_ID, timestamp: _RECORDING_TIME },
      );
      await use(undefined);
    },
    { auto: true },
  ],
});

export { expect };
