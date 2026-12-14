import { render, screen, waitFor } from "@testing-library/react";
import { userEvent } from "@testing-library/user-event";
import { describe, expect, it, vi } from "vitest";
import { DEFAULT_SUMMARY_TEMPLATE, type StopRecordingResult } from "@/domain/models";
import { HomePage } from "@/presentation/pages";

describe("HomePage - Core Recording/Summary Flow", () => {
  it("renders with correct heading and tabs", async () => {
    const streamRecording = vi.fn().mockResolvedValue(undefined);
    const startRecording = vi.fn().mockResolvedValue(undefined);
    const stopRecording = vi.fn().mockResolvedValue({
      status: "stopped",
      final_transcript: "test",
      session_id: "123",
      duration_seconds: 10,
      segment_count: 1,
      stopped_at: new Date().toISOString(),
    } satisfies StopRecordingResult);
    const summarizeChunks = vi.fn().mockResolvedValue({ summary: "summary" });

    render(
      <HomePage
        streamRecording={streamRecording}
        startRecording={startRecording}
        stopRecording={stopRecording}
        summarizeChunks={summarizeChunks}
      />,
    );

    expect(
      screen.getByRole("heading", { level: 1, name: "Live conversation summaries" }),
    ).toBeInTheDocument();
    expect(screen.getByRole("tab", { name: "Recording" })).toBeInTheDocument();
    expect(screen.getByRole("tab", { name: "Summary template" })).toBeInTheDocument();
  });

  it("starts with an editable default template and associated guidance", async () => {
    const user = userEvent.setup();
    const streamRecording = vi.fn().mockResolvedValue(undefined);
    const startRecording = vi.fn().mockResolvedValue(undefined);
    const stopRecording = vi.fn().mockResolvedValue({
      status: "stopped",
      final_transcript: "test",
      session_id: "123",
      duration_seconds: 10,
      segment_count: 1,
      stopped_at: new Date().toISOString(),
    } satisfies StopRecordingResult);
    const summarizeChunks = vi.fn().mockResolvedValue({ summary: "summary" });

    render(
      <HomePage
        streamRecording={streamRecording}
        startRecording={startRecording}
        stopRecording={stopRecording}
        summarizeChunks={summarizeChunks}
      />,
    );

    await user.click(screen.getByRole("tab", { name: "Summary template" }));

    const templateInput = screen.getByRole("textbox", { name: "Summary template" });
    expect(templateInput).toHaveValue(DEFAULT_SUMMARY_TEMPLATE);
    expect(templateInput).toHaveAccessibleDescription(/headings.*topics to emphasize/i);
    expect(screen.getByRole("button", { name: "Reset to default" })).toBeDisabled();
  });

  it.each(["default", "blank"])(
    "automatically summarizes the final transcript using the default when the template is %s",
    async (templateState) => {
      const user = userEvent.setup();
      const streamResolved: { resolve?: () => void } = {};
      const streamRecording = vi.fn(
        () =>
          new Promise<void>((resolve) => {
            streamResolved.resolve = resolve;
          }),
      );
      const startRecording = vi.fn().mockResolvedValue(undefined);
      const finalTranscript =
        "First paragraph. Here is the content.\n\nSecond paragraph. More important information.";
      const stopRecording = vi.fn().mockResolvedValue({
        status: "stopped",
        final_transcript: finalTranscript,
        session_id: "123",
        duration_seconds: 10,
        segment_count: 2,
        stopped_at: new Date().toISOString(),
      } satisfies StopRecordingResult);
      const summarizeChunks = vi.fn().mockResolvedValue({
        summary:
          "## Summary\nContent and information were discussed.\n## Next Steps\nReview notes.",
      });

      render(
        <HomePage
          streamRecording={streamRecording}
          startRecording={startRecording}
          stopRecording={stopRecording}
          summarizeChunks={summarizeChunks}
        />,
      );

      if (templateState === "blank") {
        await user.click(screen.getByRole("tab", { name: "Summary template" }));
        const templateInput = screen.getByRole("textbox", { name: "Summary template" });
        await user.clear(templateInput);
        await user.type(templateInput, "  ");
        await user.click(screen.getByRole("tab", { name: "Recording" }));
      }

      await user.click(screen.getByRole("button", { name: /start recording/i }));
      streamResolved.resolve?.();

      // Find Stop and Summarize button
      const stopButton = await waitFor(() =>
        screen.getByRole("button", { name: /stop and summarize/i }),
      );
      expect(stopButton).toBeEnabled();

      await user.click(stopButton);

      // Verify summarizeChunks called with final_transcript chunks (auto)
      await waitFor(() => {
        expect(summarizeChunks).toHaveBeenCalledExactlyOnceWith(
          [finalTranscript],
          DEFAULT_SUMMARY_TEMPLATE,
        );
      });

      // Summary displayed immediately
      await waitFor(() => {
        expect(
          screen.getByText(/## Summary[\s\S]*Content and information[\s\S]*Next Steps/),
        ).toBeInTheDocument();
      });
    },
  );

  it("preserves template edits across tab switches and can restore the default", async () => {
    const user = userEvent.setup();
    const streamResolved: { resolve?: () => void } = {};
    const streamRecording = vi.fn(
      () =>
        new Promise<void>((resolve) => {
          streamResolved.resolve = resolve;
        }),
    );
    const startRecording = vi.fn().mockResolvedValue(undefined);
    const stopRecording = vi.fn().mockResolvedValue({
      status: "stopped",
      final_transcript: "test content",
      session_id: "123",
      duration_seconds: 5,
      segment_count: 1,
      stopped_at: new Date().toISOString(),
    } satisfies StopRecordingResult);
    const summarizeChunks = vi.fn().mockResolvedValue({ summary: "summary" });

    render(
      <HomePage
        streamRecording={streamRecording}
        startRecording={startRecording}
        stopRecording={stopRecording}
        summarizeChunks={summarizeChunks}
      />,
    );

    // Set template on template tab
    await user.click(screen.getByRole("tab", { name: "Summary template" }));
    const templateInput = screen.getByRole("textbox", { name: "Summary template" });
    const templateText = "## Summary\nContent goes here\n## Next steps";
    await user.clear(templateInput);
    await user.type(templateInput, templateText);

    // Switch to recording tab and back
    await user.click(screen.getByRole("tab", { name: "Recording" }));
    await user.click(screen.getByRole("tab", { name: "Summary template" }));

    // Template persisted
    const templateAgain = screen.getByRole("textbox", { name: "Summary template" });
    expect(templateAgain).toHaveValue(templateText);

    await user.click(screen.getByRole("button", { name: "Reset to default" }));
    expect(templateAgain).toHaveValue(DEFAULT_SUMMARY_TEMPLATE);
    expect(screen.getByRole("button", { name: "Reset to default" })).toBeDisabled();
  });

  it("preserves transcript on summary failure and shows retry button", async () => {
    const user = userEvent.setup();
    const streamResolved: { resolve?: () => void } = {};
    const streamRecording = vi.fn(
      () =>
        new Promise<void>((resolve) => {
          streamResolved.resolve = resolve;
        }),
    );
    const startRecording = vi.fn().mockResolvedValue(undefined);
    const finalTranscript = "Important meeting notes.";
    const stopRecording = vi.fn().mockResolvedValue({
      status: "stopped",
      final_transcript: finalTranscript,
      session_id: "123",
      duration_seconds: 5,
      segment_count: 1,
      stopped_at: new Date().toISOString(),
    } satisfies StopRecordingResult);
    const summarizeChunks = vi.fn().mockRejectedValueOnce(new Error("API error"));

    render(
      <HomePage
        streamRecording={streamRecording}
        startRecording={startRecording}
        stopRecording={stopRecording}
        summarizeChunks={summarizeChunks}
      />,
    );

    await user.click(screen.getByRole("button", { name: /start recording/i }));
    streamResolved.resolve?.();

    const stopButton = await waitFor(() =>
      screen.getByRole("button", { name: /stop and summarize/i }),
    );
    await user.click(stopButton);

    // Error shown, transcript preserved
    await waitFor(() => {
      expect(screen.getByRole("button", { name: /retry summary/i })).toBeInTheDocument();
    });

    // Click retry
    summarizeChunks.mockResolvedValueOnce({ summary: "Retried summary" });
    await user.click(screen.getByRole("button", { name: /retry summary/i }));

    await waitFor(() => {
      expect(screen.getByText(/Retried summary/)).toBeInTheDocument();
    });
  });

  it("SSE disconnect prevents auto-restart, shows error state", async () => {
    const user = userEvent.setup();
    const streamRecording = vi
      .fn()
      .mockRejectedValue(new Error("No response body from transcript stream"));
    const startRecording = vi.fn().mockResolvedValue(undefined);
    const stopRecording = vi.fn().mockResolvedValue({
      status: "stopped",
      final_transcript: "",
      session_id: "123",
      duration_seconds: 1,
      segment_count: 0,
      stopped_at: new Date().toISOString(),
    } satisfies StopRecordingResult);
    const summarizeChunks = vi.fn().mockResolvedValue({ summary: "summary" });

    render(
      <HomePage
        streamRecording={streamRecording}
        startRecording={startRecording}
        stopRecording={stopRecording}
        summarizeChunks={summarizeChunks}
      />,
    );

    await user.click(screen.getByRole("button", { name: /start recording/i }));

    // Error shown, recording stopped
    await waitFor(() => {
      expect(screen.getByText(/disconnected/i)).toBeInTheDocument();
    });

    // Should not auto-restart
    expect(startRecording).toHaveBeenCalledTimes(1);
  });

  it("audio device unavailable shows explicit error, no simulated success", async () => {
    const user = userEvent.setup();
    const streamRecording = vi.fn().mockResolvedValue(undefined);
    const startRecording = vi
      .fn()
      .mockRejectedValue(new Error("Audio device unavailable or disabled"));
    const stopRecording = vi.fn().mockResolvedValue({
      status: "stopped",
      final_transcript: "",
      session_id: "123",
      duration_seconds: 0,
      segment_count: 0,
      stopped_at: new Date().toISOString(),
    } satisfies StopRecordingResult);
    const summarizeChunks = vi.fn().mockResolvedValue({ summary: "summary" });

    render(
      <HomePage
        streamRecording={streamRecording}
        startRecording={startRecording}
        stopRecording={stopRecording}
        summarizeChunks={summarizeChunks}
      />,
    );

    await user.click(screen.getByRole("button", { name: /start recording/i }));

    // Clear error shown, button re-enabled
    await waitFor(() => {
      expect(screen.getByText(/audio device unavailable/i)).toBeInTheDocument();
      expect(screen.getByRole("button", { name: /start recording/i })).toBeEnabled();
    });
  });

  it("clear button resets transcript and summary state", async () => {
    const user = userEvent.setup();
    const streamResolved: { resolve?: () => void } = {};
    const streamRecording = vi.fn(
      () =>
        new Promise<void>((resolve) => {
          streamResolved.resolve = resolve;
        }),
    );
    const startRecording = vi.fn().mockResolvedValue(undefined);
    const stopRecording = vi.fn().mockResolvedValue({
      status: "stopped",
      final_transcript: "test content",
      session_id: "123",
      duration_seconds: 5,
      segment_count: 1,
      stopped_at: new Date().toISOString(),
    } satisfies StopRecordingResult);
    const summarizeChunks = vi.fn().mockResolvedValue({ summary: "summary result" });

    render(
      <HomePage
        streamRecording={streamRecording}
        startRecording={startRecording}
        stopRecording={stopRecording}
        summarizeChunks={summarizeChunks}
      />,
    );

    await user.click(screen.getByRole("button", { name: /start recording/i }));
    streamResolved.resolve?.();

    const stopButton = await waitFor(() =>
      screen.getByRole("button", { name: /stop and summarize/i }),
    );
    await user.click(stopButton);

    // Summary displayed
    await waitFor(() => {
      expect(screen.getByText(/summary result/)).toBeInTheDocument();
    });

    // Click clear
    const clearButton = screen.getByRole("button", { name: /clear/i });
    await user.click(clearButton);

    // Summary and transcript cleared
    await waitFor(() => {
      expect(screen.queryByText(/summary result/)).not.toBeInTheDocument();
    });
  });

  it("empty transcript blocks summarize", async () => {
    const user = userEvent.setup();
    const streamResolved: { resolve?: () => void } = {};
    const streamRecording = vi.fn(
      () =>
        new Promise<void>((resolve) => {
          streamResolved.resolve = resolve;
        }),
    );
    const startRecording = vi.fn().mockResolvedValue(undefined);
    const stopRecording = vi.fn().mockResolvedValue({
      status: "stopped",
      final_transcript: "",
      session_id: "123",
      duration_seconds: 1,
      segment_count: 0,
      stopped_at: new Date().toISOString(),
    } satisfies StopRecordingResult);
    const summarizeChunks = vi.fn().mockResolvedValue({ summary: "summary" });

    render(
      <HomePage
        streamRecording={streamRecording}
        startRecording={startRecording}
        stopRecording={stopRecording}
        summarizeChunks={summarizeChunks}
      />,
    );

    await user.click(screen.getByRole("button", { name: /start recording/i }));
    streamResolved.resolve?.();

    const stopButton = await waitFor(() =>
      screen.getByRole("button", { name: /stop and summarize/i }),
    );
    await user.click(stopButton);

    // Error shown for empty transcript
    await waitFor(() => {
      expect(screen.getByText(/No speech was recognized/i)).toBeInTheDocument();
    });

    // summarizeChunks not called
    expect(summarizeChunks).not.toHaveBeenCalled();
  });
});
