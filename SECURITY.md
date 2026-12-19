# 🛡️ Política de Seguridad (`SECURITY.md`)

## Alcance del Repositorio

Este repositorio contiene material educativo, manifiestos de laboratorio, scripts de aprovisionamiento (`setup-lab.sh`), automatizaciones de GitHub Actions y aportes de estudiantes para el workshop **De Cero a Capitán en Kubernetes — Cloud Native Medellín (CNCF)**.

> ⚠️ **Importante para estudiantes:** Nunca subas credenciales reales, tokens, llaves SSH, archivos `.env` con secretos productivos ni datos personales sensibles en tus Pull Requests dentro de `aportes-comunidad/`. Los ejemplos de `Secrets` y `.env` del workshop son estrictamente ficticios para entornos locales de aprendizaje.

---

## Versiones Soportadas

| Rama / Entorno | Estado |
| :--- | :--- |
| `main` | ✅ Mantenida activamente |
| Forks desactualizados | ⚠️ Sincronizar con `upstream/main` |

---

## 🚨 ¿Cómo reportar una vulnerabilidad o exposición de secretos?

**Por favor, NO abras un Issue público** si detectas:
- Un secreto, token o credencial expuesta accidentalmente en el repositorio o en un historial de commits.
- Una vulnerabilidad en alguno de los workflows de GitHub Actions (`.github/workflows/`), scripts (`scripts/` o `setup-lab.sh`) o aplicaciones web estáticas (`recursos/*.html`).

En su lugar, repórtalo de forma privada mediante:

1. **GitHub Security Advisories (Recomendado):**  
   👉 [**Reportar una vulnerabilidad de forma privada**](https://github.com/edwinbermudez91/Fundamentos-Kubernetes/security/advisories/new)
2. **Contacto directo con el mantenedor:**  
   Si no puedes usar Security Advisories, contacta en privado a [`@edwinbermudez91`](https://www.linkedin.com/in/edwin-bermudez-cuervo) indicando los detalles para reproducirlo.

Nos comprometemos a revisar y responder los reportes de seguridad en el menor tiempo posible.

## Seguridad de la cadena de suministro

El [workflow del proyecto final](.github/workflows/validar-proyecto-final.yml) comprueba
los cambios en PR y en main sobre Linux AMD64. Los jueves a las 05:13 UTC y bajo
demanda incluye también Linux ARM64. Cada arquitectura produce su propio artefacto
`kubecafe-sbom-trivy-<runner>`, disponible siete días incluso si el análisis falla.

- **Syft** genera un inventario SPDX JSON por imagen de Caja, Barista y Mostrador.
- **Trivy** informa vulnerabilidades HIGH y CRITICAL. El job falla cuando hay
  una versión corregida indicada en su base. Si el paquete tarda en llegar al
  repositorio de una arquitectura, conserva la alerta y repite el análisis cuando
  el parche esté disponible. Un resultado de AMD64 no acredita ARM64.
- **Checkov** aplica controles de Kubernetes seleccionados al chart renderizado.
  El validador de Python comprueba cada contenedor y las excepciones a la
  configuración heredada del Pod, incluidos los contenedores de inicio.
- **CodeQL** usa la configuración predeterminada de GitHub para Actions,
  JavaScript/TypeScript y Python. En un fork comprueba que esté habilitada
  en la configuración de seguridad del repositorio.
- **OpenSSF Scorecard** se ejecuta los martes y bajo demanda en
  [Seguridad del repositorio](.github/workflows/seguridad.yml). Su informe JSON se
  conserva 14 días en Actions. La publicación externa está desactivada.

Las bases Docker y las [herramientas de análisis](.github/ci-images.env) usan digests.
Al actualizar una imagen, revisa el digest del índice para ambas arquitecturas.
Actualiza también los hashes de los wheels de Caja cuando cambien sus dependencias.
Los escáneres reciben archivos de imagen de solo lectura, sin acceso al socket Docker.

### Reproducir los análisis

Usa Docker, Bash, jq, Helm y Python con PyYAML. Los informes quedan en una carpeta temporal.

```bash
for app in caja barista mostrador; do
  docker build --no-cache -t "kubecafe-${app}:1.0.0" "proyecto-final/app/$app"
done
informes=$(mktemp -d)
echo "$informes"
scripts/ci/analizar-imagenes.sh "$informes"
python3 scripts/ci/test_workloads.py
```

### Firma manual de imágenes

El [workflow de Cosign](.github/workflows/firmar-imagen.yml) solo acepta ejecuciones
manuales desde main. Revisa el origen y el digest de la imagen publicada y sus
informes de seguridad antes de autorizar una firma. Selecciona el componente y
proporciona el digest completo `sha256:…` del manifiesto en GHCR. El paquete debe
permitir escritura al workflow del repositorio.

El destino es `ghcr.io/<propietario>/<repositorio>/kubecafe-<componente>@<digest>`
en minúsculas. El flujo usa OIDC, publica la firma y comprueba la identidad exacta
del workflow y el emisor de GitHub. Sigstore registra la operación en su log
público de transparencia. No construye imágenes ni publica automáticamente
firmas en PR o push.
