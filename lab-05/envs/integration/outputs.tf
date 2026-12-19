output "url" {
  description = "Where this environment answers, through the front door."
  value       = "${trimsuffix(var.public_url, "/")}/integration/"
}
