# The state lives on the course server, not on the runner. A runner is a fresh
# machine with an empty folder: with local state every run would start from
# nothing, try to create the network again, and fail on "already exists".
#
# No credential here, on purpose. The pipeline mints a GitHub OIDC token for
# this run (audience catshop-tfstate) and hands it to the backend as
# TF_HTTP_PASSWORD; it lives minutes and is never stored.
terraform {
  backend "http" {
    address        = "https://grizik.tech/tfstate/nazar-andriievych/lab-04"
    lock_address   = "https://grizik.tech/tfstate/nazar-andriievych/lab-04/lock"
    unlock_address = "https://grizik.tech/tfstate/nazar-andriievych/lab-04/lock"

    # The http backend defaults to the LOCK/UNLOCK verbs; this server speaks
    # POST/DELETE. Without lock_address there would be no locking at all.
    lock_method    = "POST"
    unlock_method  = "DELETE"
    retry_wait_min = 5
  }
}
