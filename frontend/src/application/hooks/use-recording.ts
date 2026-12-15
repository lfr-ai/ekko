import { useCallback, useEffect, useRef, useState } from "react";
import { toast } from "sonner";
import type { RecordingState, StopRecording, StreamRecording } from "@/domain/models";

interface UseRecordingProps {
  readonly startRecording: () => Promise<void>;
  readonly stopRecording: StopRecording;
  readonly streamRecording: StreamRecording;
  readonly stopOnUnload?: (() => void) | undefined;
}

const _INITIAL_STATE: RecordingState = {
  isStarting: false,
  isRecording: false,
  isStopping: false,
  transcript: "",
  segments: [],
  audioDeviceUnavailable: false,
  sseDisconnected: false,
  lastError: null,
};

/** Own recording state above tab panels, including capture after SSE failure. */
export function useRecording({
  startRecording,
  stopRecording,
  streamRecording,
  stopOnUnload,
}: UseRecordingProps) {
  const [state, setState] = useState<RecordingState>(_INITIAL_STATE);
  const active = useRef(false);
  const mounted = useRef(true);
  const pending = useRef(false);
  const stream = useRef<AbortController | null>(null);

  const start = useCallback(async (): Promise<boolean> => {
    if (active.current || pending.current) return false;
    pending.current = true;
    setState((previous) => ({ ...previous, isStarting: true, lastError: null }));
    try {
      await startRecording();
      if (!mounted.current) {
        stopOnUnload?.();
        return false;
      }
      active.current = true;
      const controller = new AbortController();
      stream.current = controller;
      setState({ ..._INITIAL_STATE, isRecording: true });
      void streamRecording((segment) => {
        if (controller.signal.aborted) return;
        setState((previous) => ({
          ...previous,
          transcript: `${previous.transcript} ${segment.text}`.trim(),
          segments: [...previous.segments, segment],
        }));
      }, controller.signal).catch((error: unknown) => {
        if (controller.signal.aborted) return;
        const message = error instanceof Error ? error.message : "Transcript stream disconnected";
        setState((previous) => ({
          ...previous,
          sseDisconnected: true,
          lastError: message,
        }));
        toast.error("Live updates disconnected. Stop recording to recover the final transcript.");
      });
      return true;
    } catch (error) {
      const message = error instanceof Error ? error.message : "Could not start recording";
      setState((previous) => ({
        ...previous,
        isStarting: false,
        audioDeviceUnavailable: /audio|device|unavailable|disabled/i.test(message),
        lastError: message,
      }));
      toast.error(message);
      return false;
    } finally {
      pending.current = false;
    }
  }, [startRecording, streamRecording, stopOnUnload]);

  const stop = useCallback(async () => {
    if (!active.current || pending.current) {
      throw new Error("Recording is not ready to stop");
    }
    pending.current = true;
    setState((previous) => ({ ...previous, isStopping: true }));
    try {
      const result = await stopRecording();
      active.current = false;
      stream.current?.abort();
      stream.current = null;
      setState((previous) => ({
        ...previous,
        isRecording: false,
        isStopping: false,
        sseDisconnected: false,
        lastError: null,
        transcript: result.final_transcript,
      }));
      return result;
    } catch (error) {
      const message = error instanceof Error ? error.message : "Could not stop recording";
      setState((previous) => ({ ...previous, isStopping: false, lastError: message }));
      toast.error(`${message}. Try stopping again; your transcript is preserved.`);
      throw error;
    } finally {
      pending.current = false;
    }
  }, [stopRecording]);

  const clearTranscript = useCallback((): void => {
    if (!active.current && !pending.current) setState(_INITIAL_STATE);
  }, []);

  useEffect(() => {
    mounted.current = true;
    const beforeUnload = (event: BeforeUnloadEvent): void => {
      if (active.current || pending.current) {
        event.preventDefault();
        event.returnValue = "";
      }
    };
    const pageHide = (): void => {
      if (active.current) stopOnUnload?.();
    };
    window.addEventListener("beforeunload", beforeUnload);
    window.addEventListener("pagehide", pageHide);
    return () => {
      window.removeEventListener("beforeunload", beforeUnload);
      window.removeEventListener("pagehide", pageHide);
      mounted.current = false;
      stream.current?.abort();
      if (active.current) stopOnUnload?.();
    };
  }, [stopOnUnload]);

  return { state, start, stop, clearTranscript };
}
