import type { LoadPromptCatalog, PromptCatalog, SummarizeChunks } from "@/domain/models";

/** In-memory API stand-ins so stories render every state without a backend. */
const _PROMPT_CATALOG: PromptCatalog = {
  selector: "filesystem",
  prompts: [
    {
      key: "summary_chunks",
      version: "3",
      content: "Summarize the following content:\n{{content}}",
    },
    { key: "summarizer_system", version: "2", content: "You are a concise summarizer." },
  ],
};

export const SAMPLE_TRANSCRIPT =
  "Anna opened the meeting and reviewed last quarter's numbers.\n\nThe team agreed to ship the redesign next sprint.";

export const loadCatalog: LoadPromptCatalog = async (includeContent) => ({
  selector: _PROMPT_CATALOG.selector,
  prompts: _PROMPT_CATALOG.prompts.map(({ key, version, content }) =>
    includeContent && version !== undefined && content !== undefined
      ? { key, version, content }
      : { key },
  ),
});

export const loadEmptyCatalog: LoadPromptCatalog = async () => ({
  selector: "langfuse",
  prompts: [],
});

export const summarize: SummarizeChunks = async (chunks) => ({
  summary: `Summarized ${chunks.length} paragraphs: the team reviewed results and agreed to ship the redesign next sprint.`,
});

export const fail = async (): Promise<never> => {
  throw new Error("The service is temporarily unavailable.");
};

export const neverResolve = (): Promise<never> => new Promise(() => undefined);
