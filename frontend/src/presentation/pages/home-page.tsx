import { FileTextIcon, ShieldCheckIcon, SparklesIcon } from "lucide-react";
import type { LoadPromptCatalog } from "@/domain/models/prompt-catalog";
import type { SummarizeChunks } from "@/domain/models/summary";
import { AppShell } from "@/presentation/components/app-shell";
import { Badge } from "@/presentation/components/ui/badge";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/presentation/components/ui/tabs";
import { PromptCatalogPage } from "@/presentation/pages/prompt-catalog-page";
import { SummarizePage } from "@/presentation/pages/summarize-page";

interface HomePageProps {
  readonly loadCatalog: LoadPromptCatalog;
  readonly summarize: SummarizeChunks;
}

export function HomePage({ loadCatalog, summarize }: HomePageProps): React.JSX.Element {
  return (
    <AppShell>
      <div className="mb-10 space-y-4">
        <Badge className="gap-1.5" variant="outline">
          <ShieldCheckIcon aria-hidden="true" />
          Personal data redacted before inference
        </Badge>
        <h1 className="text-3xl font-semibold tracking-tight text-balance sm:text-4xl">
          Conversation summaries
        </h1>
        <p className="max-w-2xl text-muted-foreground text-pretty sm:text-lg">
          Paste a meeting transcript and get a concise, readable summary in seconds.
        </p>
      </div>
      <Tabs className="gap-6" defaultValue="summarize">
        <TabsList>
          <TabsTrigger value="summarize">
            <SparklesIcon aria-hidden="true" />
            Summarize
          </TabsTrigger>
          <TabsTrigger value="prompts">
            <FileTextIcon aria-hidden="true" />
            Prompts
          </TabsTrigger>
        </TabsList>
        <TabsContent value="summarize">
          <SummarizePage summarize={summarize} />
        </TabsContent>
        <TabsContent value="prompts">
          <PromptCatalogPage loadCatalog={loadCatalog} />
        </TabsContent>
      </Tabs>
    </AppShell>
  );
}
