#!/usr/bin/env bash
# Blue-green release: deploy to idle colour -> smoke test -> switch traffic -> scale old to 0.
# Usage: ./scripts/deploy-bluegreen.sh ghcr.io/<user>/devops-capstone:<tag>
set -euo pipefail
IMAGE="${1:?usage: $0 <image:tag>}"
NS=devops-capstone

ACTIVE=$(kubectl -n $NS get svc taskapp -o jsonpath='{.spec.selector.slot}')
if [ "$ACTIVE" = "blue" ]; then IDLE=green; else IDLE=blue; fi
echo ">> active=$ACTIVE  idle=$IDLE  image=$IMAGE"

echo ">> 1/5 deploying new version to $IDLE"
kubectl -n $NS set image deployment/taskapp-$IDLE app="$IMAGE"
kubectl -n $NS set env deployment/taskapp-$IDLE APP_VERSION="${IMAGE##*:}"
kubectl -n $NS scale deployment/taskapp-$IDLE --replicas=2

echo ">> 2/5 waiting for rollout"
if ! kubectl -n $NS rollout status deployment/taskapp-$IDLE --timeout=120s; then
  echo "!! rollout failed - keeping $ACTIVE live, scaling $IDLE down"
  kubectl -n $NS scale deployment/taskapp-$IDLE --replicas=0
  exit 1
fi

echo ">> 3/5 smoke test on preview service"
kubectl -n $NS run smoke-$RANDOM --rm -i --restart=Never --image=curlimages/curl:8.8.0 -- \
  curl -fsS "http://taskapp-$IDLE-preview/health" || {
    echo "!! smoke test failed - aborting, $ACTIVE still live"
    kubectl -n $NS scale deployment/taskapp-$IDLE --replicas=0
    exit 1
  }

echo ">> 4/5 switching traffic to $IDLE"
kubectl -n $NS patch svc taskapp -p "{\"spec\":{\"selector\":{\"app\":\"taskapp\",\"slot\":\"$IDLE\"}}}"
kubectl -n $NS patch hpa taskapp --type merge -p "{\"spec\":{\"scaleTargetRef\":{\"name\":\"taskapp-$IDLE\"}}}"

echo ">> 5/5 scaling old colour ($ACTIVE) to 0 (kept for instant rollback via rollback.sh)"
kubectl -n $NS scale deployment/taskapp-$ACTIVE --replicas=0
echo "Done. Live colour: $IDLE"
