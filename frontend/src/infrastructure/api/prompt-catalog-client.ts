import type { LoadPromptCatalog, PromptCatalog } from "@/domain/models/prompt-catalog";

const _PROMPTS_ENDPOINT = "/prompts";

interface PromptCatalogResponse {
  readonly selector: string;
  readonly prompts: ReadonlyArray<{
    readonly key: string;
    readonly content: string | null;
    readonly version: string | null;
  }>;
}

function isPromptCatalogResponse(value: unknown): value is PromptCatalogResponse {
  return (
    typeof value === "object" &&
    value !== null &&
    "selector" in value &&
    typeof value.selector === "string" &&
    "prompts" in value &&
    Array.isArray(value.prompts) &&
    value.prompts.every(
      (prompt: unknown) =>
        typeof prompt === "object" &&
        prompt !== null &&
        "key" in prompt &&
        typeof prompt.key === "string" &&
        "content" in prompt &&
        (prompt.content === null || typeof prompt.content === "string") &&
        "version" in prompt &&
        (prompt.version === null || typeof prompt.version === "string"),
    )
  );
}

export const loadPromptCatalog: LoadPromptCatalog = async (includeContent) => {
  const query = new URLSearchParams({ include_content: String(includeContent) });

  const response = await fetch(`${_PROMPTS_ENDPOINT}?${query}`, {
    headers: { Accept: "application/json" },
    method: "GET",
  });

  if (!response.ok) {
    const body: unknown = await response.json().catch(() => null);
    const detail =
      typeof body === "object" &&
      body !== null &&
      "detail" in body &&
      typeof body.detail === "string"
        ? body.detail
        : undefined;
    throw new Error(detail ?? `Prompt catalog request failed with status ${response.status}.`);
  }

  const data: unknown = await response.json();
  if (!isPromptCatalogResponse(data)) {
    throw new Error("Prompt catalog response is invalid.");
  }

  const catalog: PromptCatalog = {
    prompts: data.prompts.map((prompt) => ({
      key: prompt.key,
      ...(prompt.content !== null ? { content: prompt.content } : {}),
      ...(prompt.version !== null ? { version: prompt.version } : {}),
    })),
    selector: data.selector,
  };
  return catalog;
};
