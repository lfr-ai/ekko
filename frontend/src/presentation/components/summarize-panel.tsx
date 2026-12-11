import { CheckIcon, CopyIcon, Loader2Icon, SparklesIcon, XIcon } from "lucide-react";
import { useEffect, useId, useState } from "react";
import { toast } from "sonner";
import { useSummarize } from "@/application/hooks";
import type { SummarizeChunks } from "@/domain/models";
import { Alert, AlertDescription, AlertTitle } from "@/presentation/components/ui/alert";
import { Button } from "@/presentation/components/ui/button";
import {
  Card,
  CardAction,
  CardContent,
  CardDescription,
  CardFooter,
  CardHeader,
  CardTitle,
} from "@/presentation/components/ui/card";
import { Kbd, KbdGroup } from "@/presentation/components/ui/kbd";
import { Label } from "@/presentation/components/ui/label";
import { Skeleton } from "@/presentation/components/ui/skeleton";
import { Textarea } from "@/presentation/components/ui/textarea";

const _CHUNK_SEPARATOR = /\n{2,}/;
const _SKELETON_LINE_WIDTHS = ["w-full", "w-11/12", "w-4/5", "w-2/3"];
const _COPIED_RESET_MS = 2000;
const _NUMBER_FORMAT = new Intl.NumberFormat();
const _MODIFIER_KEY = /mac|iphone|ipad/i.test(navigator.userAgent) ? "⌘" : "Ctrl";

interface SummarizePanelProps {
  readonly summarize: SummarizeChunks;
}

function _splitIntoChunks(transcript: string): string[] {
  return transcript
    .split(_CHUNK_SEPARATOR)
    .map((chunk) => chunk.trim())
    .filter((chunk) => chunk.length > 0);
}

function _pluralize(count: number, noun: string): string {
  return `${_NUMBER_FORMAT.format(count)} ${noun}${count === 1 ? "" : "s"}`;
}

async function _copyToClipboard(text: string): Promise<boolean> {
  try {
    await navigator.clipboard.writeText(text);
    toast.success("Summary copied to clipboard");
    return true;
  } catch {
    toast.error("Could not copy the summary");
    return false;
  }
}

export function SummarizePanel({ summarize }: SummarizePanelProps): React.JSX.Element {
  const [transcript, setTranscript] = useState("");
  const [copied, setCopied] = useState(false);
  const mutation = useSummarize(summarize);
  const transcriptId = useId();
  const summaryHeadingId = useId();

  const chunks = _splitIntoChunks(transcript);
  const canSubmit = chunks.length > 0 && !mutation.isPending;
  const hasInput = transcript.length > 0;

  useEffect(() => {
    if (!copied) {
      return;
    }
    const timer = window.setTimeout(() => setCopied(false), _COPIED_RESET_MS);
    return () => window.clearTimeout(timer);
  }, [copied]);

  function handleSubmit(event: React.FormEvent<HTMLFormElement>): void {
    event.preventDefault();
    if (canSubmit) {
      mutation.mutate(chunks);
    }
  }

  function handleKeyDown(event: React.KeyboardEvent<HTMLTextAreaElement>): void {
    const isSubmitShortcut = event.key === "Enter" && (event.ctrlKey || event.metaKey);
    if (isSubmitShortcut) {
      event.preventDefault();
      event.currentTarget.form?.requestSubmit();
    }
  }

  function handleClear(): void {
    setTranscript("");
    mutation.reset();
  }

  async function handleCopy(summary: string): Promise<void> {
    setCopied(await _copyToClipboard(summary));
  }

  return (
    <div className="grid gap-6 lg:grid-cols-2">
      <form className="flex" onSubmit={handleSubmit}>
        <Card className="flex-1">
          <CardHeader>
            <CardTitle>
              <h2>
                <Label htmlFor={transcriptId}>Transcript</Label>
              </h2>
            </CardTitle>
            <CardDescription>
              Separate topics with a blank line; each paragraph is summarized as one chunk.
            </CardDescription>
          </CardHeader>
          <CardContent className="flex-1">
            <Textarea
              className="min-h-64 resize-y"
              id={transcriptId}
              onChange={(event) => setTranscript(event.target.value)}
              onKeyDown={handleKeyDown}
              placeholder="Paste a meeting transcript…"
              value={transcript}
            />
          </CardContent>
          <CardFooter className="flex flex-wrap items-center justify-between gap-3">
            <p className="text-sm text-muted-foreground tabular-nums">
              {_pluralize(chunks.length, "paragraph")} ·{" "}
              {_pluralize(transcript.length, "character")}
            </p>
            <div className="flex items-center gap-2">
              <span className="hidden items-center gap-1.5 text-xs text-muted-foreground sm:inline-flex">
                <KbdGroup>
                  <Kbd>{_MODIFIER_KEY}</Kbd>
                  <Kbd>Enter</Kbd>
                </KbdGroup>
                to submit
              </span>
              {hasInput && (
                <Button
                  disabled={mutation.isPending}
                  onClick={handleClear}
                  type="button"
                  variant="ghost"
                >
                  <XIcon aria-hidden="true" />
                  Clear
                </Button>
              )}
              <Button disabled={!canSubmit} type="submit">
                {mutation.isPending ? (
                  <Loader2Icon aria-hidden="true" className="animate-spin" />
                ) : (
                  <SparklesIcon aria-hidden="true" />
                )}
                Summarize
              </Button>
            </div>
          </CardFooter>
        </Card>
      </form>

      <Card aria-busy={mutation.isPending} aria-labelledby={summaryHeadingId} role="region">
        <CardHeader>
          <CardTitle>
            <h2 id={summaryHeadingId}>Summary</h2>
          </CardTitle>
          <CardDescription>Generated from the anonymized transcript.</CardDescription>
          {mutation.isSuccess && (
            <CardAction>
              <Button
                aria-label="Copy summary"
                onClick={() => void handleCopy(mutation.data.summary)}
                size="icon"
                variant="ghost"
              >
                {copied ? <CheckIcon aria-hidden="true" /> : <CopyIcon aria-hidden="true" />}
              </Button>
            </CardAction>
          )}
        </CardHeader>
        <CardContent>
          {mutation.isIdle && (
            <p className="rounded-lg border border-dashed p-8 text-center text-sm text-muted-foreground">
              Your summary will appear here.
            </p>
          )}
          {mutation.isPending && (
            <div className="space-y-3">
              <span className="sr-only" role="status">
                Summarizing…
              </span>
              {_SKELETON_LINE_WIDTHS.map((width) => (
                <Skeleton className={`h-4 ${width}`} key={width} />
              ))}
            </div>
          )}
          {mutation.isError && (
            <Alert variant="destructive">
              <AlertTitle>Summary failed</AlertTitle>
              <AlertDescription>{mutation.error.message}</AlertDescription>
            </Alert>
          )}
          {mutation.isSuccess && (
            <p className="text-sm leading-relaxed whitespace-pre-wrap">{mutation.data.summary}</p>
          )}
        </CardContent>
      </Card>
    </div>
  );
}
