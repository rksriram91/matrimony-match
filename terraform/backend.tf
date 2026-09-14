terraform {
  backend "gcs" {
    bucket = "porutham-tf-state"
    prefix = "terraform/state"
  }
}
