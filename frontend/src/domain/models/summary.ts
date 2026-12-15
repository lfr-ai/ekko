/** Summary inference domain types */

export const DEFAULT_SUMMARY_TEMPLATE = `## Overview
Briefly describe the conversation and its main outcomes.

## Decisions
List confirmed decisions.

## Action items
List next steps, with owners and deadlines when stated.

## Open questions
List unresolved issues and follow-ups.

Use concise bullet points. Focus on outcomes and responsibilities.
Omit sections with no relevant information. Do not invent missing details.`;

export interface SummarizeResult {
  readonly summary: string;
}

/** Summarize chunks with optional format template. Backend expects: {chunks, summary_format_template} */
export type SummarizeChunks = (
  chunks: ReadonlyArray<string>,
  summaryFormatTemplate?: string,
) => Promise<SummarizeResult>;
