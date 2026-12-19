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
- Figurar en la lista aprobada por el equipo para publicar el nombre, usuario, PDF y habilidades.

### Configuración para organizadores

El lote inicial usa [la lista de ocho participantes aprobada](https://github.com/edwinbermudez91/Fundamentos-Kubernetes/releases/tag/kcf-autorizaciones-001).
Actions comprueba que esa release sea inmutable y que el archivo coincida con el
SHA-256 fijado en el workflow. El contenido de la lista se pasa al generador
en la variable de entorno temporal `CERTIFICADOS_AUTORIZADOS`.

1. Para cambiar las autorizaciones, confirma el consentimiento y publica una nueva
   release inmutable con otro número. Adjunta `autorizados.json` con la lista
   completa de usuarios autorizados, sin @, por ejemplo `["ana","juan"]`.
2. Actualiza `KCF_AUTORIZACION` y `KCF_SHA256` en el workflow mediante revisión.
   Revisa también cualquier cambio al generador o a sus permisos.
3. Ejecuta **Actions → Emitir certificados de participación → Run workflow → main**.
   También se ejecuta tras una evaluación de gamificación exitosa en main y a diario
   a las 12:25 UTC (07:25 en Colombia).
4. El bot usa `GH_BOT_PAT` para publicar desde main y crear una release inmutable
   con los PDF del lote. Si el paso de publicación falla después del commit,
   reintenta la misma ejecución para conservar el identificador del lote.
5. El portafolio y la página del QR enlazan al adjunto original. El flujo compara
   los SHA-256 de los PDF vigentes de main con los adjuntos en cada ejecución.

Los originales se identifican por su etiqueta de release y su ID. El contenido de
main y las páginas de verificación pueden cambiar. GitHub bloquea la sustitución
de adjuntos de una release inmutable, aunque permite eliminar la release completa.
Consulta [las garantías de GitHub](https://docs.github.com/en/code-security/concepts/supply-chain-security/immutable-releases).

Retirar un usuario de la lista oculta el botón durante la próxima sincronización.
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
