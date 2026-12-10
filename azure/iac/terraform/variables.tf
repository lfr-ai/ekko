variable "project_name" {
  description = "Project name used for resource naming."
  type        = string
  default     = "ekko"
  nullable    = false

  validation {
    condition     = length(var.project_name) >= 2 && length(var.project_name) <= 12
    error_message = "project_name must be 2-12 characters."
  }
}

variable "environment" {
  description = "Deployment environment."
  type        = string
  default     = "dev"
  nullable    = false

  validation {
    condition     = contains(["dev", "prod"], var.environment)
    error_message = "environment must be dev or prod."
  }
}

variable "location" {
  description = "Azure region for all resources."
  type        = string
  default     = "swedencentral"
  nullable    = false
}

variable "resource_group_name" {
  description = "Optional resource group name override. Defaults to {project}-{env}-rg."
  type        = string
  default     = ""
  nullable    = false
}

variable "image_tag" {
  description = "Container image tag to deploy."
  type        = string
  default     = "latest"
  nullable    = false
}

variable "image_digest" {
  description = "Optional sha256 image digest; overrides image_tag."
  type        = string
  default     = ""
  nullable    = false

  validation {
    condition     = var.image_digest == "" || can(regex("^sha256:[a-f0-9]{64}$", var.image_digest))
    error_message = "image_digest must be empty or sha256:<64 hex characters>."
  }
}

variable "image_name" {
  description = "Container image name inside the ACR repository."
  type        = string
  default     = "ekko"
  nullable    = false
}

variable "enable_api_management" {
  description = "Enable the API Management gateway in front of the Container App."
  type        = bool
  default     = false
  nullable    = false
}

variable "publisher_email" {
  description = "Email for API Management system notifications (required if enable_api_management is true)."
  type        = string
  default     = ""
  nullable    = false

  validation {
    condition     = !var.enable_api_management || length(var.publisher_email) >= 5
    error_message = "publisher_email is required when enable_api_management is true."
  }
}

variable "requests_per_minute" {
  description = "Requests per minute per caller for API Management rate limiting."
  type        = number
  default     = 120
  nullable    = false

  validation {
    condition     = var.requests_per_minute >= 1
    error_message = "requests_per_minute must be at least 1."
  }
}

variable "entra_tenant_id" {
  description = "Entra tenant ID for API Management token validation."
  type        = string
  default     = ""
  nullable    = false

  validation {
    condition     = !var.enable_api_management || var.entra_tenant_id != ""
    error_message = "entra_tenant_id is required when enable_api_management is true."
  }
}

variable "entra_audience" {
  description = "Entra audience for API Management token validation."
  type        = string
  default     = ""
  nullable    = false

  validation {
    condition     = !var.enable_api_management || var.entra_audience != ""
    error_message = "entra_audience is required when enable_api_management is true."
  }
}

variable "alert_email" {
  description = "Email for HTTP 5xx alert notifications; leave empty to disable alerting."
  type        = string
  default     = ""
  nullable    = false
}

variable "langfuse_public_key" {
  description = "Langfuse public key for prompt management; leave empty to disable."
  type        = string
  default     = ""
  nullable    = false
  sensitive   = true
}

variable "langfuse_secret_key" {
  description = "Langfuse secret key for prompt management; leave empty to disable."
  type        = string
  default     = ""
  nullable    = false
  sensitive   = true
}

variable "langfuse_base_url" {
  description = "Langfuse base URL."
  type        = string
  default     = "https://cloud.langfuse.com"
  nullable    = false
}

variable "prompt_label" {
  description = "Prompt label for Langfuse (for example 'production' or 'development')."
  type        = string
  default     = "production"
  nullable    = false
}

variable "chat_model_name" {
  description = "Azure OpenAI chat model; also the deployment name."
  type        = string
  default     = "gpt-4.1-mini"
  nullable    = false
}

variable "chat_model_version" {
  description = "Azure OpenAI chat model version."
  type        = string
  default     = "2025-04-14"
  nullable    = false
}

variable "chat_model_capacity" {
  description = "Chat deployment capacity in thousands of tokens per minute."
  type        = number
  default     = 30
  nullable    = false

  validation {
    condition     = var.chat_model_capacity >= 1
    error_message = "chat_model_capacity must be at least 1."
  }
}
