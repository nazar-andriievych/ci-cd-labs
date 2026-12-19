# No default, on purpose: a default that works on one machine is the reason a
# configuration breaks the first time it runs anywhere else.
variable "docker_host" {
  type        = string
  description = "Where the Docker engine listens. The workflow sets TF_VAR_docker_host."
}

variable "port" {
  type        = number
  description = "The one host port this space was given. The workflow sets TF_VAR_port."
}

# Caddy is what faces the internet, so nothing else may.
variable "bind_ip" {
  type        = string
  description = "The host address the port binds to."
  default     = "127.0.0.1"

  validation {
    condition     = var.bind_ip == "127.0.0.1"
    error_message = "The front door binds loopback only; Caddy is the one facing the internet."
  }
}

variable "public_url" {
  type        = string
  description = "The public address Caddy routes here. The workflow sets TF_VAR_public_url."
  default     = ""
}

variable "edge_network" {
  type        = string
  description = "The shared network. The environment roots have the same default."
  default     = "catshop-edge"
}

variable "envs" {
  type        = list(string)
  description = "The environments to route to. Their containers are created by envs/<name>, in their own states."
  default     = ["integration", "prod"]
}
