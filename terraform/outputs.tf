output "api_url" {
  description = "The public URL of the Cloud Run API"
  value       = google_cloud_run_v2_service.api.uri
}

output "artifact_registry_repo" {
  description = "The URL of the Artifact Registry Docker repository"
  value       = "${var.region}-docker.pkg.dev/${var.project_id}/${google_artifact_registry_repository.repo.repository_id}"
}

output "cloud_run_service_account" {
  description = "The service account email running the Cloud Run containers"
  value       = google_service_account.cloud_run_sa.email
}
