import { useId, useState } from "react";
import { usePromptCatalog } from "@/application/hooks/use-prompt-catalog";
import type { LoadPromptCatalog } from "@/domain/models/prompt-catalog";
import { Alert, AlertDescription, AlertTitle } from "@/presentation/components/ui/alert";
import { Badge } from "@/presentation/components/ui/badge";
import {
  Card,
  CardAction,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/presentation/components/ui/card";
import { Label } from "@/presentation/components/ui/label";
import { Skeleton } from "@/presentation/components/ui/skeleton";
import { Switch } from "@/presentation/components/ui/switch";

const _SKELETON_ROW_COUNT = 3;
const _NUMERIC_VERSION = /^\d+$/;

function formatVersion(version: string): string {
  return _NUMERIC_VERSION.test(version) ? `v${version}` : version;
}

interface PromptCatalogPageProps {
  readonly loadCatalog: LoadPromptCatalog;
}

export function PromptCatalogPage({ loadCatalog }: PromptCatalogPageProps): React.JSX.Element {
  const [includeContent, setIncludeContent] = useState(false);
  const catalog = usePromptCatalog(loadCatalog, includeContent);
  const headingId = useId();
  const switchId = useId();

  return (
    <Card aria-busy={catalog.isPending} aria-labelledby={headingId} role="region">
      <CardHeader>
        <CardTitle>
          <h2 id={headingId}>Prompt catalog</h2>
        </CardTitle>
        <CardDescription className="flex flex-wrap items-center gap-2">
          Active prompt templates used by the application.
          {catalog.data && <Badge variant="secondary">Source: {catalog.data.selector}</Badge>}
        </CardDescription>
        <CardAction className="flex items-center gap-2">
          <Switch checked={includeContent} id={switchId} onCheckedChange={setIncludeContent} />
          <Label htmlFor={switchId}>Show content</Label>
        </CardAction>
      </CardHeader>
      <CardContent>
        {catalog.isPending && (
          <div className="space-y-3">
            <span className="sr-only" role="status">
              Loading prompt catalog…
            </span>
            {Array.from({ length: _SKELETON_ROW_COUNT }, (_, index) => (
              // biome-ignore lint/suspicious/noArrayIndexKey: static placeholder rows
              <Skeleton className="h-12 w-full" key={index} />
            ))}
          </div>
        )}
        {catalog.isError && (
          <Alert variant="destructive">
            <AlertTitle>Prompt catalog unavailable</AlertTitle>
            <AlertDescription>{catalog.error.message}</AlertDescription>
          </Alert>
        )}
        {catalog.data?.prompts.length === 0 && (
          <p className="rounded-lg border border-dashed p-8 text-center text-sm text-muted-foreground">
            No prompts are registered.
          </p>
        )}
        {catalog.data && catalog.data.prompts.length > 0 && (
          <ul aria-label="Prompts" className="divide-y rounded-lg border">
            {catalog.data.prompts.map((prompt) => (
              <li className="space-y-3 p-4" key={prompt.key}>
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <h3 className="font-mono text-sm font-medium">{prompt.key}</h3>
                  {prompt.version !== undefined && (
                    <Badge className="font-mono" variant="outline">
                      {formatVersion(prompt.version)}
                    </Badge>
                  )}
                </div>
                {prompt.content !== undefined && (
                  <pre className="max-h-72 overflow-auto rounded-md bg-muted p-4 font-mono text-xs leading-relaxed whitespace-pre-wrap">
                    {prompt.content}
                  </pre>
                )}
              </li>
            ))}
          </ul>
        )}
      </CardContent>
    </Card>
  );
}
