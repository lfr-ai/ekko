import { FileTextIcon, ShieldCheckIcon, SparklesIcon } from "lucide-react";
import { loadPromptCatalog } from "@/infrastructure/api/prompt-catalog-client";
import { summarizeChunks } from "@/infrastructure/api/summarize-client";
import { AppShell } from "@/presentation/components/app-shell";
import { Badge } from "@/presentation/components/ui/badge";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/presentation/components/ui/tabs";
import { PromptCatalogPage } from "@/presentation/pages/prompt-catalog-page";
import { SummarizePage } from "@/presentation/pages/summarize-page";

export function App(): React.JSX.Element {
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
          Paste a transcript and get a concise summary. Personal data is anonymized before the text
          reaches the language model.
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
          <SummarizePage summarize={summarizeChunks} />
        </TabsContent>
        <TabsContent value="prompts">
          <PromptCatalogPage loadCatalog={loadPromptCatalog} />
        </TabsContent>
      </Tabs>
    </AppShell>
  );
}
