import { FileTextIcon, MicIcon } from "lucide-react";
import { useState } from "react";
import { toast } from "sonner";
import { useRecording } from "@/application/hooks";
import {
  DEFAULT_SUMMARY_TEMPLATE,
  type StopRecording,
  type StreamRecording,
  type SummarizeChunks,
} from "@/domain/models";
import { AppShell } from "@/presentation/components/app-shell";
import { RecordingPanel } from "@/presentation/components/recording-panel";
import { SummaryTemplatePanel } from "@/presentation/components/summary-template-panel";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/presentation/components/ui/tabs";

interface HomePageProps {
  readonly streamRecording: StreamRecording;
  readonly startRecording: () => Promise<void>;
  readonly stopRecording: StopRecording;
  readonly summarizeChunks: SummarizeChunks;
  readonly stopOnUnload?: (() => void) | undefined;
}

export function HomePage({
  streamRecording,
  startRecording,
  stopRecording,
  summarizeChunks,
  stopOnUnload,
}: HomePageProps): React.JSX.Element {
  const [template, setTemplate] = useState(DEFAULT_SUMMARY_TEMPLATE);
  const [summaryResult, setSummaryResult] = useState<{ summary: string } | null>(null);
  const [isSummarizing, setIsSummarizing] = useState(false);
  const [summaryError, setSummaryError] = useState<string | null>(null);
  const [lastTranscript, setLastTranscript] = useState("");
  const summaryTemplate = template.trim() || DEFAULT_SUMMARY_TEMPLATE;

  const recording = useRecording({
    startRecording,
    stopRecording,
    streamRecording,
    stopOnUnload,
  });

  const isOperating =
    recording.state.isStarting ||
    recording.state.isRecording ||
    recording.state.isStopping ||
    isSummarizing;

  const handleStart = async (): Promise<void> => {
    if (await recording.start()) {
      setSummaryResult(null);
      setSummaryError(null);
      setLastTranscript("");
    }
  };

  const handleStopAndSummarize = async (): Promise<void> => {
    try {
      setSummaryError(null);
      setSummaryResult(null);
      setIsSummarizing(true);

      const stopResult = await recording.stop();

      setLastTranscript(stopResult.final_transcript);
      if (!stopResult.final_transcript.trim()) {
        setSummaryError("No speech was recognized. Try another recording.");
        return;
      }

      const summary = await summarizeChunks([stopResult.final_transcript], summaryTemplate);
      setSummaryResult(summary);
      setSummaryError(null);
    } catch (error) {
      const errorMsg = error instanceof Error ? error.message : "Failed to summarize";
      setSummaryError(errorMsg);
      toast.error(`Summary failed: ${errorMsg}. Transcript preserved.`);
    } finally {
      setIsSummarizing(false);
    }
  };

  const handleRetrySummary = async (): Promise<void> => {
    if (!lastTranscript) {
      setSummaryError("No transcript available");
      return;
    }

    try {
      setSummaryError(null);
      setIsSummarizing(true);

      const summary = await summarizeChunks([lastTranscript], summaryTemplate);
      setSummaryResult(summary);
      setSummaryError(null);
    } catch (error) {
      const errorMsg = error instanceof Error ? error.message : "Failed to summarize";
      setSummaryError(errorMsg);
      toast.error(`Retry failed: ${errorMsg}`);
    } finally {
      setIsSummarizing(false);
    }
  };

  const handleClear = (): void => {
    recording.clearTranscript();
    setSummaryResult(null);
    setSummaryError(null);
    setLastTranscript("");
  };

  return (
    <AppShell>
      <div className="mb-8">
        <h1 className="text-3xl font-semibold tracking-tight text-balance sm:text-4xl">
          Live conversation summaries
        </h1>
      </div>

      <Tabs className="gap-6" defaultValue="recording">
        <TabsList>
          <TabsTrigger value="recording">
            <MicIcon aria-hidden="true" />
            Recording
          </TabsTrigger>
          <TabsTrigger value="template">
            <FileTextIcon aria-hidden="true" />
            Summary template
          </TabsTrigger>
        </TabsList>

        <TabsContent value="recording">
          <RecordingPanel
            recordingState={recording.state}
            isSummarizing={isSummarizing}
            summaryResult={summaryResult}
            summaryError={summaryError}
            onStartRecording={handleStart}
            onStopAndSummarize={handleStopAndSummarize}
            onClear={handleClear}
            onRetry={
              summaryError && lastTranscript && !isOperating ? handleRetrySummary : undefined
            }
          />
        </TabsContent>

        <TabsContent value="template">
          <SummaryTemplatePanel
            template={template}
            onTemplateChange={setTemplate}
            isDisabled={isOperating}
          />
        </TabsContent>
      </Tabs>
    </AppShell>
  );
}
