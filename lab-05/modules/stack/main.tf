# What an environment IS: its own network, its own Postgres, N copies of the
# app and a proxy. Written once, called by envs/integration and envs/prod.
#
# Adapted from lab-04/terraform/main.tf. Anything that differs between the two
# environments is a variable, and its value belongs in the root that calls this.

terraform {
  required_version = ">= 1.6"

  required_providers {
    docker = {
      source  = "kreuzwerker/docker"
      version = "~> 3.0"
    }
  }
}

locals {
  # The host is "db" in both environments, so the URLs differ only by password.
  # With the environment's name in it, /ready would report two different
  # databases even if both environments were handed the same secret.
  # urlencode: a password with @ or / in it would otherwise break the URL.
  database_url = "postgresql://catshop:${urlencode(var.db_password)}@db:5432/catshop"
}

# This environment's private network. The database and the app copies are on
# this one only, so the other environment cannot even resolve their names.
resource "docker_network" "stack" {
  name = "${var.env}-net"
}

# Postgres keeps its data here, so replacing the container does not lose it.
# It also keeps the password it was first started with: changing DB_PASSWORD
# later does not change it inside an existing volume.
resource "docker_volume" "db" {
  name = "${var.env}-db-data"
}

# keep_locally on all three: both environments share one engine, and removing an
# image the other one is still running fails the apply.
resource "docker_image" "postgres" {
  name         = "postgres:16-alpine"
  keep_locally = true
}

resource "docker_image" "nginx" {
  name         = "nginx:1.27-alpine"
  keep_locally = true
}

resource "docker_image" "app" {
  name         = var.image
  keep_locally = true
}

# No published port: reachable only as "db", and only on this network.
resource "docker_container" "db" {
  name    = "${var.env}-db"
  image   = docker_image.postgres.image_id
  restart = "unless-stopped"

  networks_advanced {
    name    = docker_network.stack.name
    aliases = ["db"]
  }

  volumes {
    volume_name    = docker_volume.db.name
    container_path = "/var/lib/postgresql/data"
  }

  env = [
    "POSTGRES_DB=catshop",
    "POSTGRES_USER=catshop",
    "POSTGRES_PASSWORD=${var.db_password}",
  ]
}

# ONE resource, var.replicas copies, all from the same digest.
resource "docker_container" "app" {
  count = var.replicas

  name     = "${var.env}-app-${count.index}"
  hostname = "${var.env}-app-${count.index}"
  image    = docker_image.app.image_id
  restart  = "unless-stopped"

  # The image carries a HEALTHCHECK. The apply is not finished until it passes,
  # so a copy that cannot start is a red apply and not a surprise later.
  wait         = true
  wait_timeout = 90

  networks_advanced {
    name = docker_network.stack.name
  }

  env = [
    "APP_ENV=${var.env}",
    "INSTANCE_ID=${var.env}-app-${count.index}",
    "DATABASE_URL=${local.database_url}",
    "APP_SECRET=${var.app_secret}",
    "CAT_GREETING=${var.cat_greeting}",
    "LOG_LEVEL=${var.log_level}",
    "CATS_PER_PAGE=${var.cats_per_page}",
    # the image cannot know its own digest, so the deployment tells it
    "IMAGE_DIGEST=${split("@", var.image)[1]}",
  ]

  # The app retries the database by itself; this only keeps the order sensible.
  depends_on = [docker_container.db]
}

# The environment's proxy. It publishes nothing. It stands on two networks: its
# own, to reach the copies, and the front door's, to be reached by it.
resource "docker_container" "proxy" {
  name    = "${var.env}-proxy"
  image   = docker_image.nginx.image_id
  restart = "unless-stopped"

  networks_advanced {
    name = docker_network.stack.name
  }

  networks_advanced {
    name = var.edge_network
  }

  upload {
    file = "/etc/nginx/conf.d/default.conf"
    content = templatefile("${path.module}/nginx.conf.tftpl", {
      backends = docker_container.app[*].name
      app_port = 8080
    })
  }
}
