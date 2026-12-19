# The state lives on the course server, not on the runner. A runner is a fresh
# machine with an empty folder: with local state every run would start from
# nothing, try to create the network again, and fail on "already exists".
#
# No credential here, on purpose. The pipeline mints a GitHub OIDC token for
# this run (audience catshop-tfstate) and hands it to the backend as
# TF_HTTP_PASSWORD; it lives minutes and is never stored.
#
# No address either: the workflow passes address, lock_address and
# unlock_address to `terraform init`, so nothing in this file is mine alone.
terraform {
  backend "http" {
    # The http backend defaults to the LOCK/UNLOCK verbs; this server speaks
    # POST/DELETE. Without the lock_address from init there would be no locking.
    lock_method    = "POST"
    unlock_method  = "DELETE"
    retry_wait_min = 5
  }
}
