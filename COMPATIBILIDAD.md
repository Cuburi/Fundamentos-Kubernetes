# Matriz de compatibilidad de KubeCafé Express

Para seguir el taller con las versiones de referencia, usa el perfil **base**.
El perfil **actual** permite probar Helm 4 y una versión posterior de Kubernetes.
Los nombres identifican combinaciones fijas. No cambian al publicarse una versión nueva.

| Perfil | Kubernetes y kubectl | Kind | Helm | Cilium |
| --- | --- | --- | --- | --- |
| base | 1.34.0 | 0.30.0 | 3.22.2 | 1.18.6 |
| actual | 1.36.4 | 0.33.0 | 4.3.3 | 1.20.5 |

El [instalador de perfiles](scripts/ci/compatibilidad.sh) fija las versiones y comprueba
los hashes de Helm y kubectl. Kind usa la imagen de nodo por digest.
El [workflow de integración](.github/workflows/integration-kind.yml) muestra las versiones
efectivas de Docker, Helm, kubectl y Kind en el resumen de cada ejecución.

## Alcance y resultados

| Plataforma | Base | Actual | Alcance |
| --- | --- | --- | --- |
| macOS ARM64 con Docker Desktop | Probado localmente | Probado localmente | Kind, Cilium, Helm Test, pedido, recuperación de Caja, persistencia y aislamiento de red |
| Ubuntu 24.04 AMD64 | CI en PR, push y matriz | CI en matriz | Integración completa |
| Ubuntu 24.04 ARM64 | CI en matriz | CI en matriz | Integración completa |
| macOS 15 ARM64 alojado | CI en matriz | CI en matriz | Instalación de herramientas, lint y renderizado de los dos charts, sin Docker |
| Windows con WSL2 | Pendiente | Pendiente | Validación manual en Ubuntu con integración de Docker Desktop |

La comprobación local se realizó con macOS 27.4 y Docker Engine 29.10.2.
Las filas de CI indican cobertura programada. Consulta [Actions](https://github.com/edwinbermudez91/Fundamentos-Kubernetes/actions/workflows/integration-kind.yml)
para confirmar qué combinaciones aprobaron en cada commit. El resultado funcional
es independiente del [análisis de seguridad](SECURITY.md) de las imágenes.
Los grupos avanzados de GitOps, observabilidad, registro y escalamiento conservan su
[propia configuración](.github/workflows/kubernetes-avanzado.yml).

## Ejecutar la matriz

En **Actions → KubeCafé en Kind → Run workflow** elige la rama que quieres validar.
También se ejecuta los miércoles a las 05:43 UTC. Los PR y push que afectan al
laboratorio ejecutan solo la integración base de Ubuntu AMD64. La matriz completa
comprueba cuatro combinaciones Linux y dos de herramientas en macOS. Si falla
una combinación, las demás continúan.

Para comprobar herramientas sin tocar el clúster activo, ejecuta desde la raíz
en Bash con Go, curl, shasum y tar instalados. En Windows usa una terminal de WSL2.

```bash
perfil=base
destino=$(mktemp -d)
scripts/ci/compatibilidad.sh "$perfil" "$destino"
(
  export PATH="$destino:$PATH"
  source "$destino/perfil.env"
  helm lint proyecto-final/chart/kubecafe-express
  helm template ci proyecto-final/chart/kubecafe-express --kube-version "$K8S_VERSION" >/dev/null
)
```

Repite con `perfil=actual`. Para acreditar WSL2, comprueba además el acceso a Docker
con `docker version` y reproduce los pasos del workflow en un clúster desechable.
Registra distribución, arquitectura, versiones y resultado de las pruebas. El
renderizado por sí solo no acredita la integración.
