import type { StopRecording, StreamRecording, SummarizeChunks } from "@/domain/models";

const _SAMPLE_TRANSCRIPT =
  "Anna opened the meeting and reviewed last quarter's numbers.\n\nThe team agreed to ship the redesign next sprint.";

export const streamRecording: StreamRecording = async (onSegment, signal) => {
  onSegment({
    text: "Anna opened the meeting and reviewed last quarter's numbers.",
    source: "microphone",
    timestamp: new Date().toISOString(),
    session_id: "storybook-session",
  });
  if (!signal.aborted) {
    await new Promise<void>((resolve) =>
      signal.addEventListener("abort", () => resolve(), { once: true }),
    );
  }
};

export const startRecording = async (): Promise<void> => {};

export const stopRecording: StopRecording = async () => ({
  status: "stopped",
  final_transcript: _SAMPLE_TRANSCRIPT,
  session_id: "storybook-session",
  duration_seconds: 42,
  segment_count: 2,
  stopped_at: new Date().toISOString(),
});

export const summarizeChunks: SummarizeChunks = async () => ({
  summary: "The team reviewed results and agreed to ship the redesign next sprint.",
});
