# The integration root: a provider and one module call, with its own state. What an
# environment IS lives in ../../modules/stack; only what differs is here.

terraform {
  required_version = ">= 1.6"

  required_providers {
    docker = {
      source  = "kreuzwerker/docker"
      version = "~> 3.0"
    }
  }
}

provider "docker" {
  host = var.docker_host
}

module "stack" {
  source = "../../modules/stack"

  env          = "integration"
  image        = var.image
  edge_network = var.edge_network

  db_password  = var.db_password
  app_secret   = var.app_secret
  cat_greeting = var.cat_greeting

  log_level     = var.log_level
  cats_per_page = var.cats_per_page
}
