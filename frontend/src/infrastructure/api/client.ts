/** Same-origin HTTP API client for Ekko. */

import { z } from "zod/mini";
import type { PromptCatalog, SummarizeResult } from "@/domain/models";

const _REQUEST_TIMEOUT_MS = 30_000;
const _SUMMARIZE_TIMEOUT_MS = 120_000;

const _ErrorResponseSchema = z.object({ detail: z.string().check(z.minLength(1)) });
const _SummarizeResponseSchema = z.object({ summary: z.string() });
const _PromptsResponseSchema = z.object({
  selector: z.string(),
  prompts: z.array(
    z.object({
      key: z.string(),
      content: z.nullish(z.string()),
      version: z.nullish(z.string()),
    }),
  ),
});

export class ApiClientError extends Error {
  constructor(
    message: string,
    public readonly status: number,
  ) {
    super(message);
    this.name = "ApiClientError";
  }
}

type RequestOptions = RequestInit & { timeoutMs?: number };

async function _request<T>(
  url: string,
  schema: z.ZodMiniType<T>,
  { timeoutMs = _REQUEST_TIMEOUT_MS, ...init }: RequestOptions,
): Promise<T> {
  const response = await fetch(url, { ...init, signal: AbortSignal.timeout(timeoutMs) });
  const body: unknown = await response.json().catch(() => null);
  if (!response.ok) {
    const error = _ErrorResponseSchema.safeParse(body);
    const message = error.success
      ? error.data.detail
      : `Request to ${url} failed with status ${response.status}.`;
    throw new ApiClientError(message, response.status);
  }
  const parsed = schema.safeParse(body);
  if (!parsed.success) throw new ApiClientError(`Invalid response from ${url}.`, response.status);
  return parsed.data;
}

export const apiClient = {
  async summarize(chunks: ReadonlyArray<string>): Promise<SummarizeResult> {
    return _request("/summarize", _SummarizeResponseSchema, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ chunks }),
      timeoutMs: _SUMMARIZE_TIMEOUT_MS,
    });
  },

  async loadPromptCatalog(includeContent: boolean): Promise<PromptCatalog> {
    const query = new URLSearchParams({ include_content: String(includeContent) });
    const data = await _request(`/prompts?${query}`, _PromptsResponseSchema, {
      method: "GET",
      headers: { Accept: "application/json" },
    });
    return {
      selector: data.selector,
      prompts: data.prompts.map(({ key, content, version }) => ({
        key,
        ...(content != null ? { content } : {}),
        ...(version != null ? { version } : {}),
      })),
    };
  },
};
