# Main flows

## Audio to transcript

Audio adapter → STT port → transcript queue → REST SSE `/transcripts/stream`
→ frontend client.

## PII

REST `/pii/anonymize` → Core PII policy → anonymizer port → rendered result.
Text is anonymized before crossing an AI boundary.

## Prompt sources

Application service → prompt client port → bundled templates or Langfuse.

## Summarization

REST `/summarize` → anonymize every chunk → prompt template → LiteLLM chat
client (Azure OpenAI uses Entra ID when no key is set). No state is persisted.
