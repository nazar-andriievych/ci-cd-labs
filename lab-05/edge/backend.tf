# Remote state on the course server, with no address and no credential here: the
# pipeline supplies both at init, so this same block serves all three states.
terraform {
  backend "http" {
    # The http backend defaults to the LOCK/UNLOCK verbs; this server speaks
    # POST/DELETE.
    lock_method    = "POST"
    unlock_method  = "DELETE"
    retry_wait_min = 5
  }
}
