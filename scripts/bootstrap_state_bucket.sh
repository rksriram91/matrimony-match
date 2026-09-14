#!/usr/bin/env bash

# Exit immediately if a command exits with a non-zero status
set -eo pipefail

# Print usage instructions
usage() {
    echo "Usage: $0 <project_id> [key_file_path]"
    echo "  <project_id>: The GCP Project ID"
    echo "  [key_file_path]: Optional. Path to the service account JSON key file."
    exit 1
}

if [ -z "$1" ]; then
    usage
fi

PROJECT_ID="$1"
KEY_FILE="$2"
REGION="us-central1"
BUCKET_NAME="${PROJECT_ID}-tf-state"

echo "=== Bootstrapping Terraform GCS State Bucket ==="
echo "Project ID: ${PROJECT_ID}"
echo "Bucket Name: gs://${BUCKET_NAME}"

# 1. Authenticate if key file is provided
if [ -n "${KEY_FILE}" ]; then
    if [ ! -f "${KEY_FILE}" ]; then
        echo "Error: Key file not found at ${KEY_FILE}"
        exit 1
    fi
    echo "Authenticating using service account key..."
    gcloud auth activate-service-account --key-file="${KEY_FILE}"
fi

# 2. Set the current project context
echo "Setting GCP project to ${PROJECT_ID}..."
gcloud config set project "${PROJECT_ID}"

# 3. Enable Cloud Storage API
echo "Enabling Storage API..."
gcloud services enable storage.googleapis.com

# 4. Create the GCS Bucket
if gsutil ls -b "gs://${BUCKET_NAME}" >/dev/null 2>&1; then
    echo "Bucket gs://${BUCKET_NAME} already exists."
else
    echo "Creating GCS bucket gs://${BUCKET_NAME} in region ${REGION}..."
    gsutil mb -c standard -l "${REGION}" "gs://${BUCKET_NAME}"
fi

# 5. Enable Object Versioning on the bucket
echo "Enabling object versioning on the state bucket..."
gsutil versioning set on "gs://${BUCKET_NAME}"

echo "=== Bootstrap Completed Successfully! ==="
echo "You can now configure your terraform backend to use:"
echo "bucket = \"${BUCKET_NAME}\""
