# Certificados de participación de Cloud Native Medellín

Abre la [consulta por ID](./index.html) en GitHub Pages o escanea el QR.
Comprueba que la dirección empieza por
`https://edwinbermudez91.github.io/Fundamentos-Kubernetes/certificados/`,
que el estado sea vigente y que coincidan el nombre y el ID. Usa la descarga
de esa página para obtener el PDF publicado. El QR enlaza al registro.
Una copia del QR puede aparecer en un PDF alterado.

## Emisión automática

El [flujo de certificados](../.github/workflows/certificados.yml) usa el mismo
evaluador que el ranking. Para emitir se requieren las tres condiciones siguientes.

- Estar en `asistentes.json` como estudiante y tener carpeta de soluciones.
- Completar los **32 retos oficiales** de las semanas 00 a 06. El proyecto final,
  las bitácoras y los XP adicionales son opcionales.
- Tener aprobación individual del organizador para publicar el nombre, usuario,
  PDF y habilidades. Los ocho certificados iniciales conservan su
  [lista de autorizaciones inmutable](https://github.com/edwinbermudez91/Fundamentos-Kubernetes/releases/tag/kcf-autorizaciones-001).

### Cómo aprobar a una persona

1. En [Actions → Aprobar certificado](https://github.com/edwinbermudez91/Fundamentos-Kubernetes/actions/workflows/aprobar-certificado.yml)
   abre **Certificado para @usuario** en estado **Waiting**.
2. Revisa el nombre, el portafolio y el consentimiento para publicación.
   Selecciona **Review deployments**, marca **certificados** y pulsa
   **Approve and deploy** o **Reject**.
3. Tras la aprobación, el [emisor](https://github.com/edwinbermudez91/Fundamentos-Kubernetes/actions/workflows/certificados.yml)
   comprueba en la API que la revisión pertenece al entorno y a la cuenta
   `edwinbermudez91`. Vuelve a evaluar los 32 retos y compara el nombre con
   el registro del commit revisado. Publica el PDF y el acta `aprobaciones.json`
   en una release inmutable y enlaza el certificado desde el portafolio.

El entorno `certificados` acepta únicamente la rama `main`, requiere la
revisión de `edwinbermudez91` y desactiva la omisión administrativa.
La [solicitud](../.github/workflows/aprobar-certificado.yml) se crea al finalizar
la gamificación y durante la comprobación diaria a las 07:25 de Colombia.
También puedes iniciar la detección desde **Emitir certificados de participación**
con **Run workflow** en main.

Mientras la solicitud figure en el historial se evita repetirla. Si fue rechazada,
cancelada, caducó o cambió el nombre, usa **Aprobar certificado → Run workflow**
en main con el usuario sin @ para iniciar una nueva revisión. Solo cuenta la más
reciente. Los certificados revocados quedan excluidos. El bot usa `GH_BOT_PAT`
para publicar los originales. Si falla tras el commit de emisión, reintenta
la misma ejecución para conservar el identificador del lote.

Los originales se identifican por su etiqueta de release y su ID. El contenido de
main y las páginas de verificación pueden cambiar. GitHub bloquea la sustitución
de adjuntos de una release inmutable, aunque permite eliminar la release completa.
Consulta [las garantías de GitHub](https://docs.github.com/en/code-security/concepts/supply-chain-security/immutable-releases).

La revocación marca la ficha y retira la copia de main. El original permanece
en la release. Comprueba siempre el estado vigente en la página del QR.

## Uso local del equipo organizador

Desde la raíz, con Node.js, Helm y el entorno Python de los validadores activo,
sustituye el usuario de ejemplo y usa la misma lista autorizada que en Actions.

```bash
python -m pip install reportlab==4.4.10
export CERTIFICADOS_AUTORIZADOS='["usuario-ejemplo"]'
python scripts/certificados.py --automatico
```

Para procesar solo una persona usa `--emitir usuario-ejemplo` en lugar de
`--automatico`. Este modo permite reemitir tras una revocación explícita.

El generador usa [la plantilla de la comunidad](./plantilla.png) por defecto.
Ajusta el nombre al espacio disponible y añade Medellín, la fecha de emisión,
el QR y el ID. El PDF y la página muestran la fecha en español según la zona
horaria de Colombia (`America/Bogota`). El registro conserva el formato ISO.
Si el entorno no tiene datos de zonas horarias, instala `tzdata`.

Para sustituir el diseño usa `--plantilla fondo.png` con la misma distribución
4:3 y los espacios de nombre, ciudad, fecha, QR e ID vacíos.
Comprueba el PDF antes de publicar. La fuente admite nombres en Windows-1252.

Cada emisión crea un directorio KCF-… con certificado.pdf, registro.json
e index.html. Una segunda ejecución para el mismo usuario devuelve su ID
vigente. Usa una copia temporal para pruebas locales. Publica las emisiones oficiales únicamente desde Actions. En un fork hay que adaptar PAGES y REPO antes de emitir.

## Correcciones y revocación

Ejecuta `python scripts/certificados.py --revocar ID` con el código completo.
Publica el cambio para retirar la descarga y mostrar el estado revocado.
El historial de Git y las copias ya descargadas conservan los datos publicados.
El flujo automático omite las credenciales revocadas. Una reemisión manual crea otro ID.

Protege la rama de publicación y revisa los cambios de certificados y del
generador. Una persona con acceso de escritura podría modificar el registro.
