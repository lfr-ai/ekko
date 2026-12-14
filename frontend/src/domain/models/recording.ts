/** Recording workflow and transcript streaming domain types */

export interface TranscriptSegment {
  readonly text: string;
  readonly source: "microphone" | "system";
  readonly timestamp: string; // ISO 8601 datetime
  readonly session_id: string | null;
}

export interface RecordingState {
  readonly isStarting: boolean;
  readonly isRecording: boolean;
  readonly isStopping: boolean;
  readonly transcript: string;
  readonly segments: ReadonlyArray<TranscriptSegment>;
  readonly audioDeviceUnavailable: boolean;
  readonly sseDisconnected: boolean;
  readonly lastError: string | null;
}

export type StreamRecording = (
  onSegment: (segment: TranscriptSegment) => void,
  signal: AbortSignal,
) => Promise<void>;

export interface StopRecordingResult {
  readonly status: "stopped";
  readonly final_transcript: string;
  readonly session_id: string;
  readonly duration_seconds: number;
  readonly segment_count: number;
  readonly stopped_at: string; // ISO 8601 datetime
}

export type StopRecording = () => Promise<StopRecordingResult>;
