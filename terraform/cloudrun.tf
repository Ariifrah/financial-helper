resource "google_cloud_run_v2_service" "app" {
  count               = local.use_run ? 1 : 0
  name                = "${var.name_prefix}-api"
  location            = var.region
  deletion_protection = false # so `terraform destroy` works

  template {
    service_account = google_service_account.app.email

    scaling {
      min_instance_count = 0 # scale to zero = no cost while idle
      max_instance_count = var.max_instances
    }

    containers {
      image = local.image

      ports {
        container_port = 8080
      }

      resources {
        limits = {
          cpu    = "1"
          memory = "1Gi"
        }
      }

      env {
        name  = "LLM_MODEL"
        value = var.llm_model
      }

      env {
        name  = "LLM_BASE_URL"
        value = var.llm_base_url
      }

      env {
        name = "LLM_API_KEY"
        value_source {
          secret_key_ref {
            secret  = google_secret_manager_secret.llm_key.secret_id
            version = "latest"
          }
        }
      }

      startup_probe {
        http_get {
          path = "/healthz"
        }
        period_seconds    = 5
        failure_threshold = 12
      }
    }
  }

  depends_on = [
    google_project_service.services,
    google_artifact_registry_repository_iam_member.app_reader,
    google_secret_manager_secret_iam_member.app_secret_access,
  ]
}

resource "google_cloud_run_v2_service_iam_member" "public" {
  count    = local.use_run && var.allow_unauthenticated ? 1 : 0
  project  = var.project_id
  location = var.region
  name     = google_cloud_run_v2_service.app[0].name
  role     = "roles/run.invoker"
  member   = "allUsers"
}
