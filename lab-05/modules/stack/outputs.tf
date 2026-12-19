output "proxy" {
  description = "The name the front door routes to."
  value       = docker_container.proxy.name
}
