# Three of these names are fixed by the lab, because one grader reads every
# configuration in the class: docker_host, port and bind_ip.

# No default, on purpose: a default that works on one machine is the reason a
# configuration breaks the first time it runs anywhere else.
variable "docker_host" {
  type        = string
  description = "Where the Docker engine listens. The workflow sets TF_VAR_docker_host (ssh://... on the course server)."
}

variable "port" {
  type        = number
  description = "The host port the proxy publishes on. The workflow sets TF_VAR_port."
  default     = 8080
}

variable "bind_ip" {
  type        = string
  description = "The host address the proxy's port binds to. Loopback on the shared server, so the proxy is not a second front door."
  default     = "127.0.0.1"
}

# Set by the course workflow as TF_VAR_public_url (https://grizik.tech/<login>/).
# Empty when run anywhere else, and then the url output falls back to bind_ip:port.
variable "public_url" {
  type        = string
  description = "The public address the course server's Caddy routes to this stack."
  default     = ""
}

variable "replicas" {
  type        = number
  description = "How many web copies sit behind the proxy."
  default     = 2

  validation {
    condition     = var.replicas >= 2
    error_message = "One copy is not redundancy: there is nothing to balance and nothing to fail over to."
  }
}

variable "name" {
  type        = string
  description = "Prefix for every resource this stack creates."
  default     = "catshop"
}
