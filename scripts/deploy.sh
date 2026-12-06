#!/usr/bin/env bash
# One-command deploy, following the Lab 4 order: registry first -> push image -> full apply.
# Usage: PROJECT_ID=ieor4577 ./scripts/deploy.sh      (needs: gcloud, docker, terraform; terraform.tfvars filled in)
set -euo pipefail

PROJECT_ID="${PROJECT_ID:-ieor4577}"
REGION="${REGION:-us-central1}"
TAG="${TAG:-v1}"
NAME="${NAME:-fin-helper}"
IMAGE="${REGION}-docker.pkg.dev/${PROJECT_ID}/${NAME}-repo/app:${TAG}"

gcloud config set project "$PROJECT_ID"
cd "$(dirname "$0")/../terraform"
terraform init

echo "== 1/4 APIs, registry and the (empty) secret"
terraform apply -target=google_project_service.services \
  -target=google_artifact_registry_repository.repo \
  -target=google_secret_manager_secret.llm_key

echo "== 2/4 Secret value (kept out of Terraform state)"
if ! gcloud secrets versions list "${NAME}-llm-api-key" --limit=1 --format='value(name)' | grep -q .; then
  read -rsp "Paste your LLM API key (input hidden): " KEY; echo
  printf %s "$KEY" | gcloud secrets versions add "${NAME}-llm-api-key" --data-file=-
fi

echo "== 3/4 Build and push image (linux/amd64: required on Apple Silicon Macs)"
cd ..
gcloud auth configure-docker "${REGION}-docker.pkg.dev" --quiet
docker build --platform linux/amd64 -t "$IMAGE" .
docker push "$IMAGE"

echo "== 4/4 Deploy"
cd terraform
terraform apply -var="image_tag=${TAG}"
terraform output
echo "Done. When finished (and after grading): terraform destroy"
