#!/usr/bin/env bash
set -euo pipefail

# Usage:
#   export AWS_REGION=ap-south-1
#   ./deploy-eks.sh

AWS_REGION="${AWS_REGION:-ap-south-1}"
AWS_ACCOUNT_ID="$(aws sts get-caller-identity --query Account --output text)"
ECR_REGISTRY="${AWS_ACCOUNT_ID}.dkr.ecr.${AWS_REGION}.amazonaws.com"
TAG="1.0"

SERVICES=(
  "auth-service"
  "user-service"
  "profile-service"
  "catalog-service"
  "search-service"
  "watchlist-service"
  "history-service"
  "subscription-service"
  "payment-service"
  "recommendation-service"
  "review-service"
  "notification-service"
)

echo "=== 1. Logging in to Amazon ECR ($ECR_REGISTRY) ==="
aws ecr get-login-password --region "$AWS_REGION" | docker login --username AWS --password-stdin "$ECR_REGISTRY"

echo "=== 2. Building & Pushing 12 Microservices + Frontend ==="
for svc in "${SERVICES[@]}"; do
  repo="ott/${svc}"
  aws ecr describe-repositories --repository-names "$repo" --region "$AWS_REGION" >/dev/null 2>&1 || \
    aws ecr create-repository --repository-name "$repo" --region "$AWS_REGION" >/dev/null

  image="${ECR_REGISTRY}/${repo}:${TAG}"
  echo "--> Building $image"
  docker build -t "$image" "./services/${svc}"
  docker push "$image"
done

aws ecr describe-repositories --repository-names "ott/frontend" --region "$AWS_REGION" >/dev/null 2>&1 || \
  aws ecr create-repository --repository-name "ott/frontend" --region "$AWS_REGION" >/dev/null
docker build -t "${ECR_REGISTRY}/ott/frontend:${TAG}" "./frontend"
docker push "${ECR_REGISTRY}/ott/frontend:${TAG}"

echo "=== 3. Installing NGINX Ingress Controller (if not present) ==="
if ! kubectl get namespace ingress-nginx >/dev/null 2>&1; then
  kubectl apply -f https://raw.githubusercontent.com/kubernetes/ingress-nginx/main/deploy/static/provider/cloud/deploy.yaml
  echo "Waiting for ingress-nginx controller..."
  kubectl wait --namespace ingress-nginx \
    --for=condition=ready pod \
    --selector=app.kubernetes.io/component=controller \
    --timeout=180s
fi

echo "=== 4. Updating ECR Registry in k8s manifests & Deploying ==="
find ./k8s -name "deployment.yaml" -exec sed -i "s|ECR_REGISTRY_PLACEHOLDER|${ECR_REGISTRY}|g" {} +

kubectl apply -f ./k8s/namespace.yaml
kubectl apply -f ./k8s/ -R

echo "=== 5. Deployment Status ==="
kubectl get pods,svc,ingress -n ott

echo ""
echo "Once the Ingress ADDRESS appears below, open http://<ADDRESS> in your browser:"
kubectl get ingress -n ott
