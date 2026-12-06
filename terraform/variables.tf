variable "project_id" {
  description = "GCP project ID (not the display name)"
  type        = string
}

variable "region" {
  type    = string
  default = "us-central1"
}

variable "zone" {
  description = "Only used when deploy_target = \"vm\""
  type        = string
  default     = "us-central1-a"
}

variable "name_prefix" {
  type    = string
  default = "fin-helper"
}

variable "image_tag" {
  type    = string
  default = "v1"
}

variable "deploy_target" {
  description = "cloud_run (managed, HTTPS) or vm (course Lab 4 style)"
  type        = string
  default     = "cloud_run"
  validation {
    condition     = contains(["cloud_run", "vm"], var.deploy_target)
    error_message = "deploy_target must be \"cloud_run\" or \"vm\"."
  }
}

variable "allow_unauthenticated" {
  description = "Cloud Run only: let anyone on the internet call the service. Some org policies block this."
  type        = bool
  default     = true
}

variable "enable_public_ip" {
  description = "VM only: false = no external IP, reach it through an IAP tunnel (a Cloud NAT is created)"
  type        = bool
  default     = true
}

variable "machine_type" {
  description = "VM only. CPU is enough: the LLM is a remote API."
  type        = string
  default     = "e2-medium"
}

variable "max_instances" {
  description = "Cloud Run only"
  type        = number
  default     = 2
}

variable "llm_model" {
  type    = string
  default = "gpt-4o-mini"
}

variable "llm_base_url" {
  description = "OpenAI-compatible API base URL (change it if your course key is for another provider)"
  type        = string
  default     = "https://api.openai.com/v1"
}
