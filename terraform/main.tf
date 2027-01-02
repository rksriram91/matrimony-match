terraform {
  required_version = ">= 1.3.0"
  required_providers {
    google = {
      source  = "hashicorp/google"
      version = "~> 5.0"
    }
  }
}

provider "google" {
  project = var.project_id
  region  = var.region
}

# --------------------------------------------------------------------------
# 1. Enable Required GCP APIs
# --------------------------------------------------------------------------
resource "google_project_service" "apis" {
  for_each = toset([
    "run.googleapis.com",
    "artifactregistry.googleapis.com",
    "secretmanager.googleapis.com",
    "firestore.googleapis.com",
    "iam.googleapis.com",
    "cloudresourcemanager.googleapis.com"
  ])
  service            = each.key
  disable_on_destroy = false
}

# --------------------------------------------------------------------------
# 2. Artifact Registry for Docker Images
# --------------------------------------------------------------------------
resource "google_artifact_registry_repository" "repo" {
  depends_on    = [google_project_service.apis]
  location      = var.region
  repository_id = "matrimony-match-repo"
  description   = "Docker repository for Matrimony Match API"
  format        = "DOCKER"

  cleanup_policies {
    id     = "keep-recent-versions"
    action = "KEEP"
    most_recent_versions {
      keep_count = 3
    }
  }
}

# --------------------------------------------------------------------------
# 3. Dedicated Service Account for Cloud Run
# --------------------------------------------------------------------------
resource "google_service_account" "cloud_run_sa" {
  depends_on   = [google_project_service.apis]
  account_id   = "matrimony-match-run-sa"
  display_name = "Cloud Run Service Account for Matrimony Match"
}

# --------------------------------------------------------------------------
# 4. Firestore Database
# --------------------------------------------------------------------------
resource "google_firestore_database" "database" {
  depends_on  = [google_project_service.apis]
  name        = var.firestore_database_id
  location_id = "nam5" # Multi-region US (or you can use var.region for single-region)
  type        = "FIRESTORE_NATIVE"
}

# --------------------------------------------------------------------------
# 5. Secret Manager for LLM API Keys
# --------------------------------------------------------------------------
resource "google_secret_manager_secret" "llm_key" {
  depends_on = [google_project_service.apis]
  secret_id  = "LLM_API_KEY"
  replication {
    auto {}
  }
}

# Ensure at least one secret version exists so Cloud Run startup never fails.
# Add a real Groq/Gemini API key as a new version in Secret Manager anytime.
resource "google_secret_manager_secret_version" "llm_key_init" {
  secret      = google_secret_manager_secret.llm_key.id
  secret_data = "unset"

  lifecycle {
    ignore_changes = [secret_data]
  }
}

# Grant Cloud Run SA read access to the Secret
resource "google_secret_manager_secret_iam_member" "secret_accessor" {
  secret_id = google_secret_manager_secret.llm_key.id
  role      = "roles/secretmanager.secretAccessor"
  member    = "serviceAccount:${google_service_account.cloud_run_sa.email}"
}

# --------------------------------------------------------------------------
# 6. Cloud Run Service (Serverless Container Runner)
# --------------------------------------------------------------------------
resource "google_cloud_run_v2_service" "api" {
  depends_on = [
    google_project_service.apis,
    google_secret_manager_secret_version.llm_key_init,
    google_secret_manager_secret_iam_member.secret_accessor,
    google_firestore_database.database,
  ]
  name     = var.service_name
  location = var.region
  ingress  = "INGRESS_TRAFFIC_ALL"

  lifecycle {
    ignore_changes = [
      template[0].containers[0].image,
      client,
      client_version,
    ]
  }

  template {
    service_account = google_service_account.cloud_run_sa.email

    scaling {
      min_instance_count = 0
      max_instance_count = 20
    }

    max_instance_request_concurrency = 80

    containers {
      # Bootstrap with a standard public hello image to ensure terraform succeeds initial run.
      # The CI/CD pipeline will overwrite this with your real image.
      image = "gcr.io/cloudrun/hello"

      ports {
        container_port = 8080
      }

      resources {
        limits = {
          cpu    = "1"
          memory = "512Mi"
        }
      }

      env {
        name  = "STORAGE_BACKEND"
        value = "firestore"
      }

      env {
        name  = "FIRESTORE_DATABASE_ID"
        value = var.firestore_database_id
      }

      env {
        name  = "REQUIRE_CHAT_LOGIN"
        value = "true"
      }

      env {
        name  = "PUBLIC_BASE_URL"
        value = "https://jadhagamlab.com"
      }

      # Inject Secret from Secret Manager as Env Var
      env {
        name = "LLM_API_KEY"
        value_source {
          secret_key_ref {
            secret  = google_secret_manager_secret.llm_key.secret_id
            version = "latest"
          }
        }
      }
    }
  }
}

# Allow public unauthenticated access to the API (so your mobile app can reach it)
resource "google_cloud_run_v2_service_iam_member" "public_access" {
  location = google_cloud_run_v2_service.api.location
  name     = google_cloud_run_v2_service.api.name
  role     = "roles/run.invoker"
  member   = "allUsers"
}

# Grant Cloud Run SA access to write/read to Firestore
resource "google_project_iam_member" "firestore_access" {
  project = var.project_id
  role    = "roles/datastore.user"
  member  = "serviceAccount:${google_service_account.cloud_run_sa.email}"
}
