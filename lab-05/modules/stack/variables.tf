variable "env" {
  type        = string
  description = "integration or prod. Prefixes every name, because both environments share one engine."
}

variable "image" {
  type        = string
  description = "The app image, pinned by digest: ghcr.io/owner/repo@sha256:..."

  validation {
    condition     = can(regex("@sha256:[0-9a-f]{64}$", var.image))
    error_message = "Pin the image by digest. A tag can be moved, and then prod is not what integration tested."
  }
}

variable "edge_network" {
  type        = string
  description = "The front door's network, created by lab-05/edge. Only this environment's proxy joins it."
}

# An environment that was never given its secrets must fail the plan: an empty
# value is what a missing GitHub secret looks like by the time it gets here.
variable "db_password" {
  type        = string
  sensitive   = true
  description = "This environment's DB_PASSWORD secret."

  validation {
    condition     = length(var.db_password) > 0
    error_message = "db_password is empty: is DB_PASSWORD set on this GitHub Environment?"
  }
}

variable "app_secret" {
  type        = string
  sensitive   = true
  description = "This environment's APP_SECRET secret."

  validation {
    condition     = length(var.app_secret) > 0
    error_message = "app_secret is empty: is APP_SECRET set on this GitHub Environment?"
  }
}

variable "cat_greeting" {
  type        = string
  description = "This environment's CAT_GREETING variable. Not secret."

  validation {
    condition     = length(var.cat_greeting) > 0
    error_message = "cat_greeting is empty: is CAT_GREETING set on this GitHub Environment?"
  }
}

variable "log_level" {
  type    = string
  default = "info"
}

variable "cats_per_page" {
  type    = number
  default = 3
}

variable "replicas" {
  type        = number
  description = "How many copies of the app sit behind this environment's proxy."
  default     = 2

  validation {
    condition     = var.replicas >= 2
    error_message = "One copy is not redundancy: there is nothing to balance and nothing to fail over to."
  }
}
