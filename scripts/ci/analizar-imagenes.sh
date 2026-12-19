#!/usr/bin/env bash
set -euo pipefail
# shellcheck source=.github/ci-images.env
source .github/ci-images.env
salida=${1:?Indica dónde guardar los informes}
tag=${2:-1.0.0}
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
mkdir -p "$salida" "$tmp/cache"
for app in caja barista mostrador; do
  img="kubecafe-$app:$tag"
  uid=$(docker run --rm --network none --entrypoint id "$img" -u)
  [[ $uid == 10001 ]] || { echo "$app usa UID $uid" >&2; exit 1; }
  docker save "$img" -o "$tmp/$app.tar"
  docker run --rm --network none -e SYFT_CHECK_FOR_APP_UPDATE=false \
    -v "$tmp/$app.tar:/imagen.tar:ro" "$SYFT" scan docker-archive:/imagen.tar \
    --source-name "kubecafe-$app" --source-version "$tag" -o spdx-json > "$salida/$app.spdx.json"
  jq -e '.spdxVersion and (.packages | length > 0)' "$salida/$app.spdx.json" >/dev/null
  echo "$app: $(jq '.packages | length' "$salida/$app.spdx.json") paquetes en el SBOM"
done
# Solo la descarga de la base de datos requiere red. Los escáneres no reciben el socket de Docker.
usuario="$(id -u):$(id -g)"
docker run --rm --user "$usuario" -e HOME=/tmp -v "$tmp/cache:/cache" "$TRIVY" image --cache-dir /cache --download-db-only
resultado=0
for app in caja barista mostrador; do
  docker run --rm --user "$usuario" -e HOME=/tmp --network none -v "$tmp/cache:/cache" -v "$tmp/$app.tar:/imagen.tar:ro" \
    "$TRIVY" image --cache-dir /cache --input /imagen.tar --skip-db-update --offline-scan \
    --scanners vuln --severity HIGH,CRITICAL --format json > "$salida/$app.trivy.json"
  jq -e '.SchemaVersion and (.Results | length > 0)' "$salida/$app.trivy.json" >/dev/null
  if jq -e 'any(.Results[]?.Vulnerabilities[]?; (.FixedVersion // "") != "")' "$salida/$app.trivy.json" >/dev/null; then
    jq -r --arg app "$app" '.Results[]?.Vulnerabilities[]? | select((.FixedVersion // "") != "") |
      "\($app) \(.VulnerabilityID) \(.PkgName) \(.InstalledVersion) -> \(.FixedVersion)"' "$salida/$app.trivy.json"
    resultado=1
  fi
done
exit "$resultado"
