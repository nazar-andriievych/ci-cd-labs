# ── the same for both environments, from the pipeline ────────────────────────
variable "docker_host" {
  type        = string
  description = "Where the Docker engine listens. The workflow sets TF_VAR_docker_host."
}

variable "image" {
  type        = string
  description = "The app image by digest, decided once by the workflow's resolve job."
}

variable "public_url" {
  type        = string
  description = "The public address Caddy routes here. The workflow sets TF_VAR_public_url."
  default     = ""
}

# A plain name instead of reading edge's state: that would couple the states.
variable "edge_network" {
  type        = string
  description = "The front door's network. lab-05/edge has the same default."
  default     = "catshop-edge"
}

# ── different per environment, from the GitHub Environment ───────────────────
variable "db_password" {
  type      = string
  sensitive = true
}

variable "app_secret" {
  type      = string
  sensitive = true
}

variable "cat_greeting" {
  type = string
}

# ── different per environment, from terraform.tfvars ─────────────────────────
variable "log_level" {
  type = string
}

variable "cats_per_page" {
  type = number
}
