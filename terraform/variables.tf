variable "project_id" {
  description = "The GCP project ID to deploy resources into"
  type        = string
}

variable "region" {
  description = "The GCP region to deploy resources into"
  type        = string
  default     = "us-central1"
}

variable "service_name" {
  description = "The name of the Cloud Run service"
  type        = string
  default     = "matrimony-match-api"
}

variable "firestore_database_id" {
  description = "The ID of the Firestore Database (use '(default)' for the default one)"
  type        = string
  default     = "(default)"
}
