#!/usr/bin/env bash
# SmartRoute AI Web V2.1: despliegue de revision aislada (0% de trafico).
# NO modifica API, Gateway, IAM, Firestore, Android, main ni variables de entorno.
set -euo pipefail
PROJECT="proyectopersonal-480420"
REGION="us-central1"
SERVICE="smartroute-web-staging"
BRANCH="feat/operator-web-date-time-filters-20261128"
CODE_SHA="28bc5ae94e97f5f82bf98af982e9c127ae07b34b"
IMAGE="$REGION-docker.pkg.dev/$PROJECT/smartroute-staging/smartroute-operator-web"
TAG="filters-v21-presets"

command -v git >/dev/null
command -v gcloud >/dev/null
git fetch origin "$BRANCH"
git cat-file -e "$CODE_SHA^{commit}"
git merge-base --is-ancestor "$CODE_SHA" "origin/$BRANCH" || { echo "ABORT: revision no pertenece a rama V2.1"; exit 1; }

PREVIOUS="$(gcloud run services describe "$SERVICE" --project "$PROJECT" --region "$REGION" --format=json | python3 -c 'import json,sys; j=json.load(sys.stdin); xs=[r.get("revisionName") for r in j["status"].get("traffic",[]) if r.get("percent")==100]; assert len(xs)==1; print(xs[0])')"
echo "Revision principal preservada: $PREVIOUS"
TMP="$(mktemp -d)"
trap 'rm -rf "$TMP"' EXIT
git archive "$CODE_SHA" apps/operator-web | tar -x -C "$TMP"
echo "Build de frontend V2.1 fijado a $CODE_SHA"
gcloud builds submit "$TMP/apps/operator-web" --project "$PROJECT" --tag "$IMAGE:$CODE_SHA" --quiet
gcloud run deploy "$SERVICE" --project "$PROJECT" --region "$REGION" --image "$IMAGE:$CODE_SHA" --no-traffic --tag "$TAG" --quiet

gcloud run services describe "$SERVICE" --project "$PROJECT" --region "$REGION" --format=json | python3 -c '
import json,sys
j=json.load(sys.stdin); t=j["status"].get("traffic",[])
main=[r for r in t if r.get("percent")==100]
tag=[r for r in t if r.get("tag")=="filters-v21-presets"]
assert len(main)==1 and len(tag)==1
assert main[0].get("revisionName")=="'"$PREVIOUS"'", "Se modifico el trafico principal"
assert tag[0].get("percent",0)==0, "Revision QA con trafico inesperado"
print("PASS: frontend principal mantiene 100% y QA filtros tiene 0%.")
print("QA revision:", tag[0].get("revisionName"))
print("QA URL:", tag[0].get("url"))
'
echo "IMPORTANTE: el URL etiquetado no tendra acceso autenticado a Gateway hasta que el dominio exacto sea autorizado en CORS y Firebase. Este script NO cambia esos servicios."
