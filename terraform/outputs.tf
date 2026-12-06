locals {
  vm_ip = try(google_compute_instance.app[0].network_interface[0].access_config[0].nat_ip, null)
}

output "app_url" {
  description = "Public URL of the app (submit this)"
  value = local.use_run ? one(google_cloud_run_v2_service.app[*].uri) : (
    local.vm_ip != null ? "http://${local.vm_ip}:8080" : "No public IP: use the iap_tunnel_command, then open http://localhost:8080"
  )
}

output "image" {
  description = "Image name Terraform expects to find in Artifact Registry"
  value       = local.image
}

output "secret_name" {
  value = google_secret_manager_secret.llm_key.secret_id
}

output "iap_tunnel_command" {
  value = local.use_vm ? "gcloud compute start-iap-tunnel ${var.name_prefix}-vm 8080 --local-host-port=localhost:8080 --zone=${var.zone} --project=${var.project_id}" : null
}
