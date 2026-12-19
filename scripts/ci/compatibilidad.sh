#!/usr/bin/env bash
# Instala herramientas en una carpeta aislada y deja los parámetros para Kind en GITHUB_ENV.
set -euo pipefail
perfil=${1:?Indica base o actual}
destino=${2:?Indica el directorio de instalación}
mkdir -p "$destino"
case "$perfil" in
  base)
    kind_version=0.30.0
    k8s=1.34.0
    node_digest=7416a61b42b1662ca6ca89f02028ac133a309a2a30ba309614e8ec94d976dc5a
    helm_version=3.22.2
    cilium=1.18.6
    ;;
  actual)
    kind_version=0.33.0
    k8s=1.36.4
    node_digest=099e049362a1526b2db71494e1947aae99bd16290d7c895f2b7ea312e3cbfaed
    helm_version=4.3.3
    cilium=1.20.5
    ;;
  *) exit 2 ;;
esac
os=$(go env GOOS)
arch=$(go env GOARCH)
case "$perfil-$os-$arch" in
  base-linux-amd64)
    helm_sha=ceb5ab7ba9f8e973a79c23fe68b5932dbf4f943cb2de0679aaf54e68794a9ffd
    kubectl_sha=cfda68cba5848bc3b6c6135ae2f20ba2c78de20059f68789c090166d6abc3e2c ;;
  base-linux-arm64)
    helm_sha=1206981b10ab2ec836a94c9b9041712baf465d58bf89841d57366d4e04c80e7d
    kubectl_sha=00b182d103a8a73da7a4d11e7526d0543dcf352f06cc63a1fde25ce9243f49a0 ;;
  base-darwin-arm64)
    helm_sha=b27f240a5dd58a5a13173b90427fcd6a231f99dc8f3a5ae0246bac3766d0f189
    kubectl_sha=d491f4c47c34856188d38e87a27866bd94a66a57b8db3093a82ae43baf3bb20d ;;
  actual-linux-amd64)
    helm_sha=6cdf79e68da335e67f615c89c9ff090ff4733dbfef5ee8fd5f93ffbdd7460656
    kubectl_sha=8b8f088da2dab964f853b38464033b1be15ede2839eca751482357c45abdd05a ;;
  actual-linux-arm64)
    helm_sha=4df87b2eb63600185b960efb3eb16524e4cc50a0165555943639fae4ca462637
    kubectl_sha=0ecf44450ee6063bf19dd166a103ee6df4a9034455c2abce626e6eea657d73fb ;;
  actual-darwin-arm64)
    helm_sha=f9159afca8952e25e7fd4f9b74b07cb402b11a6c38c5366f930cfd2ef27f5462
    kubectl_sha=c9e4f713d6fee0043a3d835cca13077cda2bc0973840eb9779360df0b5bdfc69 ;;
  *) echo "Plataforma sin hashes verificados: $os-$arch" >&2; exit 2 ;;
esac
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
curl -fsSL --retry 3 "https://get.helm.sh/helm-v$helm_version-$os-$arch.tar.gz" -o "$tmp/helm.tgz"
curl -fsSL --retry 3 "https://dl.k8s.io/release/v$k8s/bin/$os/$arch/kubectl" -o "$tmp/kubectl"
printf '%s  %s\n' "$helm_sha" "$tmp/helm.tgz" "$kubectl_sha" "$tmp/kubectl" | shasum -a 256 -c -
tar -xzf "$tmp/helm.tgz" -C "$tmp" "$os-$arch/helm"
install -m 755 "$tmp/$os-$arch/helm" "$destino/helm"
install -m 755 "$tmp/kubectl" "$destino/kubectl"
GOBIN="$destino" go install "sigs.k8s.io/kind@v$kind_version"
{
  echo "NODE_IMAGE=kindest/node:v$k8s@sha256:$node_digest"
  echo "CILIUM_VERSION=$cilium"
  echo "K8S_VERSION=$k8s"
} > "$destino/perfil.env"
if [[ -n ${GITHUB_ENV:-} ]]; then
  cat "$destino/perfil.env" >> "$GITHUB_ENV"
  echo "$destino" >> "$GITHUB_PATH"
fi
"$destino/helm" version --short
"$destino/kind" version
"$destino/kubectl" version --client
