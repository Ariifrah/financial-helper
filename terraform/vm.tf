resource "google_compute_firewall" "app" {
  count         = local.use_vm && var.enable_public_ip ? 1 : 0
  name          = "${var.name_prefix}-allow-8080"
  network       = "default"
  source_ranges = ["0.0.0.0/0"]
  target_tags   = ["${var.name_prefix}-app"]

  allow {
    protocol = "tcp"
    ports    = ["8080"]
  }
  depends_on = [google_project_service.services]
}

# Google's IAP range: lets `gcloud compute start-iap-tunnel` reach the VM without a public IP
resource "google_compute_firewall" "iap" {
  count         = local.use_vm ? 1 : 0
  name          = "${var.name_prefix}-allow-iap"
  network       = "default"
  source_ranges = ["35.235.240.0/20"]
  target_tags   = ["${var.name_prefix}-app"]

  allow {
    protocol = "tcp"
    ports    = ["22", "8080"]
  }
  depends_on = [google_project_service.services]
}

# A VM without an external IP needs Cloud NAT to apt-get Docker and reach the LLM API
resource "google_compute_router" "nat" {
  count      = local.use_vm && !var.enable_public_ip ? 1 : 0
  name       = "${var.name_prefix}-router"
  network    = "default"
  region     = var.region
  depends_on = [google_project_service.services]
}

resource "google_compute_router_nat" "nat" {
  count                              = local.use_vm && !var.enable_public_ip ? 1 : 0
  name                               = "${var.name_prefix}-nat"
  router                             = google_compute_router.nat[0].name
  region                             = var.region
  nat_ip_allocate_option             = "AUTO_ONLY"
  source_subnetwork_ip_ranges_to_nat = "ALL_SUBNETWORKS_ALL_IP_RANGES"
}

resource "google_compute_instance" "app" {
  count                     = local.use_vm ? 1 : 0
  name                      = "${var.name_prefix}-vm"
  machine_type              = var.machine_type
  zone                      = var.zone
  tags                      = ["${var.name_prefix}-app"]
  allow_stopping_for_update = true

  boot_disk {
    initialize_params {
      image = "debian-cloud/debian-12"
      size  = 20
    }
  }

  network_interface {
    network = "default"
    dynamic "access_config" {
      for_each = var.enable_public_ip ? [1] : []
      content {}
    }
  }

  service_account {
    email  = google_service_account.app.email
    scopes = ["cloud-platform"]
  }

  metadata_startup_script = templatefile("${path.module}/startup.sh.tftpl", {
    region     = var.region
    project_id = var.project_id
    image      = local.image
    secret_id  = google_secret_manager_secret.llm_key.secret_id
    llm_model  = var.llm_model
    llm_base   = var.llm_base_url
  })

  depends_on = [
    google_project_service.services,
    google_artifact_registry_repository_iam_member.app_reader,
    google_secret_manager_secret_iam_member.app_secret_access,
  ]
}
