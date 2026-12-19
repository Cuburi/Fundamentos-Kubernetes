"""Solicita una revisión individual y comprueba su historial en GitHub Actions."""
import html
import json
import os
import re
import subprocess
import sys
from pathlib import Path

import certificados as cert

REVISOR = 99342909  # edwinbermudez91
FLUJO = "aprobar-certificado.yml"
API = "repos/{owner}/{repo}/"
PATRON = r"[a-zA-Z0-9](?:[a-zA-Z0-9]|-(?=[a-zA-Z0-9])){0,38}"


def api(ruta, *opciones):
    return json.loads(subprocess.check_output(["gh", "api", API + ruta, *opciones]))


def emitidos():
    # Una revocación también impide nuevas solicitudes automáticas.
    return {json.loads(p.read_text())["usuario"].lower()
            for p in cert.DEST.glob("KCF-*/registro.json")}


def comprobar(usuario):
    if not re.fullmatch(PATRON, usuario) or usuario.lower() in emitidos():
        raise ValueError("Usuario inválido o certificado ya registrado")
    ficha = cert.participante(usuario)
    if not ficha or not ficha["cumple"]:
        raise ValueError("Se requieren registro y 32 retos completos")
    nombre = " ".join(ficha["nombre"].split())
    with open(os.environ["GITHUB_OUTPUT"], "a") as salida:
        print(f"nombre={nombre}", file=salida)
    with open(os.environ["GITHUB_STEP_SUMMARY"], "a") as resumen:
        print(f"### {html.escape(nombre)} · @{usuario}", file=resumen)
        print(f"32/32 retos · [Revisar portafolio]({cert.REPO}/tree/"
              f"{os.environ['GITHUB_SHA']}/aportes-comunidad/soluciones-retos/{ficha['carpeta']})",
              file=resumen)


def historial():
    paginas = api(f"actions/workflows/{FLUJO}/runs?branch=main&event=workflow_dispatch&per_page=100",
                  "--paginate", "--slurp")
    solicitudes = {}
    for pagina in paginas:
        for run in pagina["workflow_runs"]:
            usuario = re.fullmatch(f"Certificado para @({PATRON})", run["display_title"])
            if usuario and run["head_branch"] == "main" and run["event"] == "workflow_dispatch":
                clave = usuario[1].lower()
                if clave not in solicitudes or run["id"] > solicitudes[clave]["id"]:
                    solicitudes[clave] = run
    return solicitudes


def acreditar(run, ficha):
    if run["conclusion"] != "success":
        return None
    revisiones = api(f"actions/runs/{run['id']}/approvals")
    revisiones = [r for r in revisiones if any(e["name"] == "certificados" for e in r["environments"])]
    if (not revisiones or any(r["state"] != "approved" or r["user"]["id"] != REVISOR
                              for r in revisiones)):
        raise ValueError("No consta la aprobación del organizador en el entorno certificados")
    personas = api("contents/asistentes.json?ref=" + run["head_sha"],
                   "-H", "Accept: application/vnd.github.raw+json")
    if not any(p["github"].lower() == ficha["usuario"] and p["nombre"] == ficha["nombre"]
               for p in personas):
        print("Cambió la identidad del participante. Solicita otra revisión manual.")
        return None
    return {"revision": run["id"], "commit": run["head_sha"], "revisor": REVISOR}


def procesar():
    iniciales = cert.autorizados()
    anteriores = emitidos()
    solicitudes = historial()
    aprobados = {}
    personas = json.loads((cert.ROOT / "asistentes.json").read_text())
    usuarios = {p["github"].lower() for p in personas}
    for usuario in sorted(usuarios - anteriores - iniciales):
        ficha = cert.participante(usuario)
        if not ficha or not ficha["cumple"]:
            continue
        if usuario not in solicitudes:
            subprocess.run(["gh", "workflow", "run", FLUJO, "--ref", "main",
                            "-f", f"usuario={usuario}"], check=True)
            print(f"Revisión solicitada para @{usuario}")
        else:
            prueba = acreditar(solicitudes[usuario], ficha)
            if prueba:
                aprobados[usuario] = prueba
    print(f"{len(anteriores)} registros previos · {len(aprobados)} aprobaciones nuevas")
    cert.sincronizar(iniciales | aprobados.keys(), aprobaciones=aprobados)


if __name__ == "__main__":
    if sys.argv[1:] == ["comprobar"]:
        comprobar(os.environ["USUARIO"])
    elif sys.argv[1:] == ["procesar"]:
        procesar()
    else:
        raise SystemExit("Usa comprobar o procesar")
