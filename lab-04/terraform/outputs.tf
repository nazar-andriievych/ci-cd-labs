# `url` is a fixed name: the pipeline's probe reads it, never a hard-coded port.
output "url" {
  description = "Where the stack answers."
  value       = var.public_url != "" ? trimsuffix(var.public_url, "/") : "http://${var.bind_ip}:${var.port}"
}

