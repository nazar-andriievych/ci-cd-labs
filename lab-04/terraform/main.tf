# Lab 4 — the place, declared: a database, two web copies and a proxy.
#
# Adapted from catshop-examples/terraform/1-the-minimum. Nothing here is built
# and nothing is started by hand: public images, and `terraform apply` is the
# whole command. The order things are created in is not written anywhere — it
# falls out of which resource references which.

terraform {
  required_version = ">= 1.6"

  # A range, not a version: .terraform.lock.hcl beside this file pins the exact
  # one, so an empty second plan does not depend on the day it was run.
  required_providers {
    docker = {
      source  = "kreuzwerker/docker"
      version = "~> 3.0"
    }
    random = {
      source  = "hashicorp/random"
      version = "~> 3.6"
    }
  }
}

# The endpoint is a variable: in CI it is ssh://<me>@grizik.tech, set by the
# workflow as TF_VAR_docker_host. A default would only ever be right somewhere.
provider "docker" {
  host = var.docker_host
}

# Generated, never typed. It still ends up in the state in plaintext — which is
# why the state is a secret and *.tfstate is in .gitignore.
resource "random_password" "db" {
  length  = 24
  special = false
}

locals {
  # where the database container finds its password
  db_password_file = "/run/secrets/db_password"
}

# A user-defined network gives the containers DNS by container name. On the
# default bridge the proxy's upstream names would resolve to nothing.
resource "docker_network" "stack" {
  name = "${var.name}-net"
}

# Postgres keeps its data here, so replacing the container does not lose it.
resource "docker_volume" "db" {
  name = "${var.name}-db-data"
}

resource "docker_image" "postgres" {
  name         = "postgres:16-alpine"
  keep_locally = true
}

# keep_locally: destroy removes the containers, not a public image that other
# stacks on the same engine may share.
resource "docker_image" "nginx" {
  name         = "nginx:1.27-alpine"
  keep_locally = true
}

# The database. No `ports` block at all: it is reachable only by name on
# docker_network.stack, never from the host or the internet.
resource "docker_container" "db" {
  name  = "${var.name}-db"
  image = docker_image.postgres.image_id

  networks_advanced {
    name = docker_network.stack.name
  }

  volumes {
    volume_name    = docker_volume.db.name
    container_path = "/var/lib/postgresql/data"
  }

  env = [
    "POSTGRES_DB=catshop",
    "POSTGRES_USER=catshop",
    "POSTGRES_PASSWORD_FILE=${local.db_password_file}",
  ]

  # A file and not a variable: `docker inspect` prints every variable to anyone
  # who can reach the engine. Readable by all inside, because Postgres does not
  # run as root. It is still in the state.
  upload {
    file        = local.db_password_file
    content     = random_password.db.result
    permissions = "0444"
  }
}

# ONE resource, var.replicas copies. Two hand-written blocks would be two
# resources that happen to look alike, and the proxy's pool would not follow.
resource "docker_container" "web" {
  count = var.replicas

  name     = "${var.name}-web-${count.index}"
  hostname = "${var.name}-web-${count.index}"
  image    = docker_image.nginx.image_id

  networks_advanced {
    name = docker_network.stack.name
  }

  # Each copy answers /health and /whoami itself — no application code.
  upload {
    file    = "/etc/nginx/conf.d/default.conf"
    content = file("${path.module}/web.conf")
  }
}

# The proxy: the ONLY container with a ports block, bound to var.bind_ip
# (loopback on the course server — Caddy is what faces the internet).
resource "docker_container" "proxy" {
  name  = "${var.name}-proxy"
  image = docker_image.nginx.image_id

  networks_advanced {
    name = docker_network.stack.name
  }

  ports {
    internal = 80
    external = var.port
    ip       = var.bind_ip
  }

  # Referencing docker_container.web[*].name is what puts every web copy BEFORE
  # the proxy in the graph. Nothing here says "start them first".
  upload {
    file = "/etc/nginx/conf.d/default.conf"
    content = templatefile("${path.module}/nginx.conf.tftpl", {
      backends = docker_container.web[*].name
      web_port = 80
    })
  }
}
