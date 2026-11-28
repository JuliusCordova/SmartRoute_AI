#!/usr/bin/env bash
# SmartRoute staging only: retirar restricciones de UID y ruta QA.
# Conserva APP_ENV=staging, Firebase, Firestore, RBAC e IAM existentes.
set -euo pipefail
PROJECT=proyectopersonal-480420
REGION=us-central1
SERVICE=smartroute-api-staging
PREVIOUS="$(gcloud run services describe "$SERVICE" --project "$PROJECT" --region "$REGION" --format=json | python3 -c 'import json,sys; s=json.load(sys.stdin); xs=[x for x in s.get("status",{}).get("traffic",[]) if x.get("percent",0)==100]; print(xs[0].get("revisionName","") if len(xs)==1 else "")')"
test -n "$PREVIOUS" || { echo "ABORTADO: no hay revision unica con 100% trafico"; exit 1; }
echo "Revision previa para rollback: $PREVIOUS"
gcloud run services update "$SERVICE" --project "$PROJECT" --region "$REGION" \
 --no-traffic --remove-env-vars=SMARTROUTE_QA_WRITE_GUARD,SMARTROUTE_QA_DRIVER_UID,SMARTROUTE_QA_ROUTE_ID
NEXT="$(gcloud run services describe "$SERVICE" --project "$PROJECT" --region "$REGION" --format='value(status.latestCreatedRevisionName)')"
test -n "$NEXT" && test "$NEXT" != "$PREVIOUS" || { echo "No se identifico revision nueva"; exit 1; }
gcloud run revisions describe "$NEXT" --project "$PROJECT" --region "$REGION" --format=json | python3 -c '
import json,sys
j=json.load(sys.stdin)
e={x["name"]:x.get("value") for c in j.get("spec",{}).get("containers",[]) for x in c.get("env",[])}
for k in ("SMARTROUTE_QA_WRITE_GUARD","SMARTROUTE_QA_DRIVER_UID","SMARTROUTE_QA_ROUTE_ID"):
    assert k not in e, f"Guard aun presente: {k}"
assert e.get("APP_ENV")=="staging"
assert e.get("FIRESTORE_DATABASE_ID")=="smartroute"
assert e.get("FIREBASE_PROJECT_ID")=="proyectopersonal-480420"
print("PASS: whitelist QA ausente; identidad y entorno intactos.")
'
echo "Revision nueva verificada: $NEXT"
gcloud run services update-traffic "$SERVICE" --project "$PROJECT" --region "$REGION" --to-revisions="$NEXT=100"
SERVICE_URL="$(gcloud run services describe "$SERVICE" --project "$PROJECT" --region "$REGION" --format='value(status.url)')"
set +e
TOKEN="$(gcloud auth print-identity-token)"
HTTP="$(curl -sS -o /dev/null -w '%{http_code}' --max-time 15 -H "Authorization: Bearer $TOKEN" "$SERVICE_URL/health")"
set -e
unset TOKEN
if [[ "$HTTP" != "200" ]]; then
  echo "WARN: /health HTTP=$HTTP; rollback a $PREVIOUS..."
  gcloud run services update-traffic "$SERVICE" --project "$PROJECT" --region "$REGION" --to-revisions="$PREVIOUS=100"
  exit 1
fi
echo "PASS: /health HTTP 200. Nueva revision staging: $NEXT"
echo "PENDIENTE: E2E con nuevo DRIVER para acciones de ruta y GPS."
