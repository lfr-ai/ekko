import { AlertCircleIcon, CopyIcon, Loader2Icon, MicIcon, XIcon } from "lucide-react";
import { useId } from "react";
import { toast } from "sonner";
import type { RecordingState } from "@/domain/models";
import { Alert, AlertDescription, AlertTitle } from "@/presentation/components/ui/alert";
import { Button } from "@/presentation/components/ui/button";
import {
  Card,
  CardContent,
  CardDescription,
  CardFooter,
  CardHeader,
  CardTitle,
} from "@/presentation/components/ui/card";
import { Skeleton } from "@/presentation/components/ui/skeleton";

const _SKELETON_LINE_WIDTHS = ["w-full", "w-11/12", "w-4/5", "w-2/3"];

interface RecordingPanelProps {
  readonly recordingState: RecordingState;
  readonly isSummarizing: boolean;
  readonly summaryResult: { summary: string } | null;
  readonly summaryError: string | null;
  readonly onStartRecording: () => Promise<void>;
  readonly onStopAndSummarize: () => Promise<void>;
  readonly onClear: () => void;
  readonly onRetry: (() => Promise<void>) | undefined;
}

export function RecordingPanel({
  recordingState,
  isSummarizing,
  summaryResult,
  summaryError,
  onStartRecording,
  onStopAndSummarize,
  onClear,
  onRetry,
}: RecordingPanelProps): React.JSX.Element {
  const transcriptId = useId();
  const summaryHeadingId = useId();

  const {
    isStarting,
    isRecording,
    isStopping,
    transcript,
    audioDeviceUnavailable,
    sseDisconnected,
    lastError,
  } = recordingState;

  const canStartRecording = !isRecording && !isStopping && !isSummarizing;
  const canStopAndSummarize = isRecording;
  const canClear =
    (transcript.length > 0 || summaryResult !== null) &&
    !isStarting &&
    !isRecording &&
    !isStopping &&
    !isSummarizing;

  async function handleCopyToClipboard(): Promise<void> {
    if (!summaryResult) return;
    try {
      await navigator.clipboard.writeText(summaryResult.summary);
      toast.success("Summary copied to clipboard");
    } catch {
      toast.error("Could not copy summary to clipboard");
    }
  }

  return (
    <div className="grid gap-6 lg:grid-cols-2">
      <div className="flex flex-col gap-4">
        <Card aria-busy={isStarting || isRecording || isStopping} className="flex-1 flex flex-col">
          <CardHeader>
            <CardTitle>
              <h2 id={transcriptId}>Live transcript</h2>
            </CardTitle>
            <CardDescription>
              Capture this computer's microphone and system audio. Get everyone's consent before
              recording.
            </CardDescription>
          </CardHeader>
          <CardContent className="flex-1 overflow-y-auto">
            {!transcript && !isRecording && (
              <p className="rounded-lg border border-dashed p-8 text-center text-sm text-muted-foreground">
                Start recording to see the live transcript here.
              </p>
            )}
            {isRecording && (
              <span className="sr-only" role="status">
                Listening…
              </span>
            )}
            {transcript && (
              <p className="text-sm leading-relaxed whitespace-pre-wrap">{transcript}</p>
            )}
          </CardContent>
          <CardFooter className="flex flex-wrap items-center justify-end gap-3 border-t pt-4">
            <div className="flex items-center gap-2">
              {canStopAndSummarize && (
                <Button
                  disabled={isStopping || isSummarizing}
                  onClick={onStopAndSummarize}
                  variant="outline"
                >
                  {isStopping ? (
                    <Loader2Icon aria-hidden="true" className="animate-spin" />
                  ) : (
                    <MicIcon aria-hidden="true" />
                  )}
                  {isStopping ? "Stopping…" : "Stop and summarize"}
                </Button>
              )}
              {canStartRecording && (
                <Button disabled={isStarting} onClick={onStartRecording}>
                  <MicIcon aria-hidden="true" />
                  {isStarting ? "Starting…" : "Start recording"}
                </Button>
              )}
              {canClear && (
                <Button disabled={!canClear} onClick={onClear} type="button" variant="ghost">
                  <XIcon aria-hidden="true" />
                  Clear
                </Button>
              )}
            </div>
          </CardFooter>
        </Card>

        {audioDeviceUnavailable && (
          <Alert variant="destructive">
            <AlertCircleIcon aria-hidden="true" />
            <AlertTitle>Audio device unavailable</AlertTitle>
            <AlertDescription>
              Your audio device is unavailable or disabled. Check your system settings and try
              again.
            </AlertDescription>
          </Alert>
        )}
        {sseDisconnected && (
          <Alert variant="destructive">
            <AlertCircleIcon aria-hidden="true" />
            <AlertTitle>Transcript stream disconnected</AlertTitle>
            <AlertDescription>
              Live updates were lost. Stop recording to recover the complete transcript and generate
              your summary.
            </AlertDescription>
          </Alert>
        )}
        {lastError && !audioDeviceUnavailable && !sseDisconnected && (
          <Alert variant="destructive">
            <AlertCircleIcon aria-hidden="true" />
            <AlertTitle>Recording error</AlertTitle>
            <AlertDescription>{lastError}</AlertDescription>
          </Alert>
        )}
      </div>

      <Card aria-busy={isSummarizing} aria-labelledby={summaryHeadingId} role="region">
        <CardHeader>
          <CardTitle>
            <h2 id={summaryHeadingId}>Summary</h2>
          </CardTitle>
        </CardHeader>
        <CardContent>
          {!summaryResult && !isSummarizing && !summaryError && (
            <p className="rounded-lg border border-dashed p-8 text-center text-sm text-muted-foreground">
              The summary will appear here after you stop recording.
            </p>
          )}
          {isSummarizing && (
            <div className="space-y-3">
              <span className="sr-only" role="status">
                Summarizing…
              </span>
              {_SKELETON_LINE_WIDTHS.map((width) => (
                <Skeleton className={`h-4 ${width}`} key={width} />
              ))}
            </div>
          )}
          {summaryError && (
            <Alert variant="destructive">
              <AlertCircleIcon aria-hidden="true" />
              <AlertTitle>Summary failed</AlertTitle>
              <AlertDescription>{summaryError}</AlertDescription>
            </Alert>
          )}
          {summaryResult && (
            <p className="text-sm leading-relaxed whitespace-pre-wrap">{summaryResult.summary}</p>
          )}
        </CardContent>
        {summaryError && onRetry && (
          <CardFooter className="border-t pt-4">
            <Button disabled={isSummarizing} onClick={onRetry} variant="outline" className="w-full">
              Retry summary
            </Button>
          </CardFooter>
        )}
        {summaryResult && (
          <CardFooter className="border-t pt-4">
            <div className="flex items-center gap-2 w-full justify-end">
              <Button onClick={handleCopyToClipboard} size="sm" variant="outline">
                <CopyIcon aria-hidden="true" className="size-4" />
                Copy
              </Button>
              <Button disabled={!canClear} onClick={onClear} size="sm" variant="ghost">
                New recording
              </Button>
            </div>
          </CardFooter>
        )}
      </Card>
    </div>
  );
}
