# Certificados de participación de Cloud Native Medellín

Abre la [consulta por ID](./index.html) en GitHub Pages o escanea el QR.
Comprueba que la dirección empieza por
`https://edwinbermudez91.github.io/Fundamentos-Kubernetes/certificados/`,
que el estado sea vigente y que coincidan el nombre y el ID. Usa la descarga
de esa página para obtener el PDF publicado. El QR enlaza al registro.
Una copia del QR puede aparecer en un PDF alterado.

## Emisión por el equipo organizador

Confirma la participación, el nombre y la autorización para publicar el PDF,
el usuario y sus habilidades. Trabaja desde una copia actualizada de main.
El registro en asistentes.json por sí solo no demuestra asistencia.
El equipo decide a quién emitir. El script incorpora las habilidades de
las semanas completas según el evaluador al momento de la emisión.

Desde la raíz, con Node.js y el entorno Python de los validadores activo,
sustituye USUARIO por el usuario de GitHub autorizado.

```bash
python -m pip install reportlab==4.4.10
python scripts/certificados.py --emitir USUARIO
```

Para usar el diseño de la comunidad añade `--plantilla fondo.png` con el
fondo 4:3 sin nombre, QR ni ID, con el año correcto y los espacios libres
del diseño original. Sin esa opción se usa el diseño tipográfico integrado.
Comprueba el PDF antes de publicar. La fuente admite nombres en Windows-1252.

Cada emisión crea un directorio KCF-… con certificado.pdf, registro.json
e index.html. Una segunda ejecución para el mismo usuario devuelve su ID
vigente. Revisa el cambio mediante PR y publica en main. Cuando GitHub Pages
despliegue la raíz de main, comprueba la URL impresa por el script y comparte
ese enlace. En un fork hay que adaptar PAGES y REPO antes de emitir.

## Correcciones y revocación

Ejecuta `python scripts/certificados.py --revocar ID` con el código completo.
Publica el cambio para retirar la descarga y mostrar el estado revocado.
El historial de Git y las copias ya descargadas conservan los datos publicados.
Una emisión posterior crea otro ID. Evita emitir en paralelo para el mismo usuario.

Protege la rama de publicación y revisa los cambios de certificados y del
generador. Una persona con acceso de escritura podría modificar el registro.
