#!/usr/bin/env bash
# Instant rollback: bring previous colour back and switch the Service selector.
set -euo pipefail
NS=devops-capstone
ACTIVE=$(kubectl -n $NS get svc taskapp -o jsonpath='{.spec.selector.slot}')
if [ "$ACTIVE" = "blue" ]; then PREV=green; else PREV=blue; fi
kubectl -n $NS scale deployment/taskapp-$PREV --replicas=2
kubectl -n $NS rollout status deployment/taskapp-$PREV --timeout=120s
kubectl -n $NS patch svc taskapp -p "{\"spec\":{\"selector\":{\"app\":\"taskapp\",\"slot\":\"$PREV\"}}}"
kubectl -n $NS patch hpa taskapp --type merge -p "{\"spec\":{\"scaleTargetRef\":{\"name\":\"taskapp-$PREV\"}}}"
kubectl -n $NS scale deployment/taskapp-$ACTIVE --replicas=0
echo "Rolled back: live colour is now $PREV"
