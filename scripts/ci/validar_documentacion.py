"""Comprueba la guía del proyecto y la estructura de los módulos desde la raíz."""
import re
from pathlib import Path

import yaml


def comprobar(texto, esperado, archivo):
    if esperado not in texto:
        raise SystemExit(f"{archivo}: falta o está desactualizado {esperado!r}")


def proyecto():
    ruta = Path("proyecto-final")
    guia = ruta / "README.md"
    filas = [linea.split("|") for linea in guia.read_text().splitlines()
             if linea.startswith("| **")]
    valores = yaml.safe_load((ruta / "chart/kubecafe-express/values.yaml").read_text())
    compose = yaml.safe_load((ruta / "docker-compose.yml").read_text())
    imagenes = {"Bodega DB": valores["database"]["image"]}
    if imagenes["Bodega DB"] != compose["services"]["postgres"]["image"]:
        raise SystemExit("PostgreSQL usa imágenes distintas en Compose y Helm")
    for nombre in ("Caja", "Barista", "Mostrador"):
        dockerfile = ruta / "app" / nombre.lower() / "Dockerfile"
        # La última etapa define la imagen de ejecución de Caja.
        imagenes[nombre] = re.findall(r"^FROM\s+(\S+)", dockerfile.read_text(), re.M)[-1]

    for nombre, imagen in imagenes.items():
        fila = next((f for f in filas if len(f) == 8 and nombre in f[2]), None)
        if not fila:
            raise SystemExit(f"{guia}: falta la fila de {nombre}")
        comprobar(fila[4], "`" + imagen.split("@")[0] + "`", f"{guia} ({nombre})")
        if nombre == "Barista":
            hpa = valores["hpa"]
            comprobar(fila[3], f"{hpa['minReplicas']}–{hpa['maxReplicas']} réplicas", guia)


def semanas():
    for numero in range(7):
        clave = f"semana-{numero:02}"
        carpeta, = Path(".").glob(f"{clave}-*")
        guia = carpeta / "README.md"
        texto = guia.read_text()
        retos = len(list((carpeta / "2.reto-roto").glob("[0-9][0-9]-*")))
        for titulo in ("## 🧭 Antes de empezar", "## 🎯 Objetivos de Aprendizaje",
                       "## Cierre de la semana", "### Resultado esperado",
                       "### Autoevaluación", "### Criterios de aprobación",
                       "### Limpieza del laboratorio"):
            comprobar(texto, titulo + "\n", guia)
        comprobar(texto, f"**{retos} retos** (+{10 * retos} XP en total)", guia)
        comprobar(texto, f"./scripts/verificar-reto.sh TU_USUARIO {clave}", guia)


if __name__ == "__main__":
    proyecto()
    semanas()
    print("Documentación verificada para KubeCafé y las semanas 00–06.")
