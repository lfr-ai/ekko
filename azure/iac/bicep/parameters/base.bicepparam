using none

param projectName = 'ekko'
param location = 'swedencentral'
param imageName = 'ekko'
param requestsPerMinute = 120

// HTTP 5xx alerts email this address; empty skips the action group and alert rule.
param alertEmail = readEnvironmentVariable('ALERT_EMAIL', '')

// Both keys enable managed prompts; otherwise bundled filesystem prompts are used.
param langfusePublicKey = readEnvironmentVariable('EKKO_LANGFUSE__PUBLIC_KEY', '')
param langfuseSecretKey = readEnvironmentVariable('EKKO_LANGFUSE__SECRET_KEY', '')
param langfuseBaseUrl = readEnvironmentVariable('EKKO_LANGFUSE__BASE_URL', 'https://cloud.langfuse.com')

// Keyless Azure OpenAI chat deployment; pick a model available in the region.
param chatModelName = readEnvironmentVariable('EKKO_CHAT__DEFAULT_DEPLOYMENT', 'gpt-4.1-mini')
param chatModelVersion = readEnvironmentVariable('AZURE_OPENAI_MODEL_VERSION', '2025-04-14')
