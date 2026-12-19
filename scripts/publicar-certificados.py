"""Publica el lote de esta ejecución y compara cada PDF vigente con GitHub."""
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile


def salida(*cmd):
    return subprocess.check_output(cmd, text=True).strip()


def publicar():
    actual = os.environ["KCF_RELEASE"]
    lotes = {}
    for ruta in sorted(Path("certificados").glob("KCF-*/registro.json")):
        ficha = json.loads(ruta.read_text())
        if ficha["estado"] != "vigente":
            continue
        etiqueta = ficha["release"]
        if not re.fullmatch(r"kcf-certificados-[0-9]+", etiqueta):
            raise ValueError(f"Etiqueta inválida en {ruta}")
        if not re.fullmatch(r"KCF-[0-9A-F]{32}", ruta.parent.name) or ruta.parent.name != ficha["id"]:
            raise ValueError(f"ID inválido en {ruta}")
        lotes.setdefault(etiqueta, []).append(ruta.parent)

    for etiqueta, carpetas in lotes.items():
        if etiqueta == actual and not salida("git", "ls-remote", "https://github.com/" + os.environ["GITHUB_REPOSITORY"] + ".git", "refs/tags/" + actual):
            with tempfile.TemporaryDirectory() as tmp:
                archivos = []
                for carpeta in carpetas:
                    destino = Path(tmp) / (carpeta.name + ".pdf")
                    shutil.copyfile(carpeta / "certificado.pdf", destino)
                    archivos.append(str(destino))
                subprocess.run([
                    "gh", "release", "create", actual, *archivos, "--latest=false",
                    "--target", salida("git", "rev-parse", "HEAD"),
                    "--title", f"KubeCafé · {len(archivos)} certificados de participación",
                    "--notes", "Autorización del lote · " + os.environ["KCF_AUTORIZACION"]
                ], check=True)
        release = json.loads(salida("gh", "api", f"repos/{{owner}}/{{repo}}/releases/tags/{etiqueta}"))
        if release.get("immutable") is not True:
            raise RuntimeError(f"Release sin protección · {etiqueta}")
        firmas = {a["name"]: a["digest"] for a in release["assets"]}
        for carpeta in carpetas:
            digest = hashlib.sha256((carpeta / "certificado.pdf").read_bytes()).hexdigest()
            if firmas.get(carpeta.name + ".pdf") != "sha256:" + digest:
                raise RuntimeError(f"PDF diferente del original · {carpeta}")
        print(f"{etiqueta} · {len(carpetas)} PDF vigentes verificados")


if __name__ == "__main__":
    publicar()
