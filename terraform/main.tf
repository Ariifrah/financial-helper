locals {
  services = [
    "run.googleapis.com",
    "compute.googleapis.com",
    "artifactregistry.googleapis.com",
    "secretmanager.googleapis.com",
    "iam.googleapis.com",
    "iap.googleapis.com",
  ]
  repo_id = "${var.name_prefix}-repo"
  image   = "${var.region}-docker.pkg.dev/${var.project_id}/${local.repo_id}/app:${var.image_tag}"
  use_run = var.deploy_target == "cloud_run"
  use_vm  = var.deploy_target == "vm"
}

resource "google_project_service" "services" {
  for_each           = toset(local.services)
  service            = each.value
  disable_on_destroy = false
}

# Private Docker registry (same idea as Lab 4)
resource "google_artifact_registry_repository" "repo" {
  repository_id = local.repo_id
  location      = var.region
  format        = "DOCKER"
  depends_on    = [google_project_service.services]
}

# The secret *container* is managed here; the secret *value* is added with gcloud so the
# API key never appears in .tf files or terraform.tfstate.
resource "google_secret_manager_secret" "llm_key" {
  secret_id = "${var.name_prefix}-llm-api-key"
  replication {
    auto {}
  }
  depends_on = [google_project_service.services]
}

# Identity the app runs as: least privilege (pull image + read one secret)
resource "google_service_account" "app" {
  account_id   = "${var.name_prefix}-sa"
  display_name = "FinLit Helper runtime"
  depends_on   = [google_project_service.services]
}

resource "google_artifact_registry_repository_iam_member" "app_reader" {
  project    = var.project_id
  location   = var.region
  repository = google_artifact_registry_repository.repo.repository_id
  role       = "roles/artifactregistry.reader"
  member     = "serviceAccount:${google_service_account.app.email}"
}

resource "google_secret_manager_secret_iam_member" "app_secret_access" {
  secret_id = google_secret_manager_secret.llm_key.id
  role      = "roles/secretmanager.secretAccessor"
  member    = "serviceAccount:${google_service_account.app.email}"
}
