#!/usr/bin/env bash
# Construye frontend de PR #88 y crea revision Cloud Run sin trafico.
# No toca main, backend, Gateway, Firestore, IAM ni variables de entorno.
set -euo pipefail

PROJECT="proyectopersonal-480420"
REGION="us-central1"
SERVICE="smartroute-web-staging"
BRANCH="feat/operator-web-claude-ui-20261128"
EXPECTED_COMMIT="a3219b98493570e57d1de9d319cd480000725f14"
IMAGE="$REGION-docker.pkg.dev/$PROJECT/smartroute-staging/smartroute-operator-web"
TAG="ui-claude-1128"

command -v git >/dev/null
command -v gcloud >/dev/null
git fetch origin "$BRANCH"
ACTUAL="$(git rev-parse "origin/$BRANCH")"
# La rama puede tener commits posteriores de scripts; construir SOLO el arbol
# del commit del frontend que paso CI.
if ! git merge-base --is-ancestor "$EXPECTED_COMMIT" "$ACTUAL"; then
  echo "ABORTADO: el commit validado $EXPECTED_COMMIT no pertenece a la rama actual $ACTUAL"
  exit 1
fi
echo "Rama actual: $ACTUAL; codigo de frontend fijado al commit aprobado: $EXPECTED_COMMIT"
ACTUAL="$EXPECTED_COMMIT"

# Confirmar que revision actual tiene 100% del trafico.
PREV="$(gcloud run services describe "$SERVICE" --project "$PROJECT" --region "$REGION" --format=json | python3 -c 'import json,sys; j=json.load(sys.stdin); v=[x for x in j["status"].get("traffic",[]) if x.get("percent")==100]; print(v[0].get("revisionName","") if len(v)==1 else "")')"
if [[ -z "$PREV" ]]; then
  echo "ABORTADO: el servicio web no tiene una unica revision al 100%."
  exit 1
fi
echo "Revision de operador actual, preservada al 100%: $PREV"

TMPDIR="$(mktemp -d)"
trap 'rm -rf "$TMPDIR"' EXIT
git archive "$ACTUAL" apps/operator-web | tar -x -C "$TMPDIR"
test -f "$TMPDIR/apps/operator-web/Dockerfile"
test -f "$TMPDIR/apps/operator-web/server.mjs"

echo "Construyendo imagen del frontend con Cloud Build (commit $ACTUAL)..."
gcloud builds submit "$TMPDIR/apps/operator-web" \
  --project "$PROJECT" \
  --tag "$IMAGE:$ACTUAL" \
  --quiet

echo "Creando revision sin trafico..."
gcloud run deploy "$SERVICE" \
  --project "$PROJECT" \
  --region "$REGION" \
  --image "$IMAGE:$ACTUAL" \
  --no-traffic \
  --tag "$TAG" \
  --quiet

echo "Comprobando trafico y nueva revision..."
gcloud run services describe "$SERVICE" --project "$PROJECT" --region "$REGION" --format=json | python3 -c '
import json,sys
j=json.load(sys.stdin)
traffic=j["status"]["traffic"]
current=[t for t in traffic if t.get("percent")==100]
tags=[t for t in traffic if t.get("tag")=="ui-claude-1128"]
assert len(current)==1, "No hay revision unica con 100%"
assert len(tags)==1, "No se encuentra URL etiquetada de QA"
assert tags[0].get("percent",0)==0, "La revision QA recibio trafico inesperado"
print("PASS: la revision actual mantiene 100% del trafico.")
print("Revision de QA:", tags[0].get("revisionName"))
print("URL de revision de QA:", tags[0].get("url"))
'
echo "Siguiente gate: smoke de /health, /config.js y login/CORS antes de promover trafico."
