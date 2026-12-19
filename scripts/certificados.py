"""Emite certificados de participación aprobados desde la raíz del repositorio."""
import argparse
import json
import re
import subprocess
import uuid
from datetime import date
from html import escape
from pathlib import Path

from reportlab.graphics import renderPDF
from reportlab.graphics.barcode.qr import QrCodeWidget
from reportlab.graphics.shapes import Drawing
from reportlab.pdfgen.canvas import Canvas

ROOT = Path(__file__).resolve().parents[1]
DEST = ROOT / "certificados"
PAGES = "https://edwinbermudez91.github.io/Fundamentos-Kubernetes/certificados/"
REPO = "https://github.com/edwinbermudez91/Fundamentos-Kubernetes"
EVALUAR = """
const g = require('./scripts/generar-asistentes.js');
const usuario = process.argv[1].toLowerCase();
const persona = require('./asistentes.json').find(p =>
  g.cleanGithubUser(p.github).toLowerCase() === usuario);
if (!persona) throw Error('Participante sin registro');
const progreso = g.evaluateUserProgress(usuario, g.discoverOfficialChallenges());
const habilidades = progreso.detailedReport
  .filter(r => r.isComplete && g.WEEK_METADATA[r.weekKey])
  .map(r => ({semana:r.weekKey, temas:g.WEEK_METADATA[r.weekKey].skills,
              retos:r.solvedCount}));
console.log(JSON.stringify({nombre:persona.nombre, usuario, habilidades,
  carpeta:progreso.hasPortfolioDir ? progreso.userFolderName : null}));
"""


def participante(usuario):
    if not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9-]{0,38}", usuario):
        raise ValueError("Usuario de GitHub inválido")
    datos = subprocess.check_output(["node", "-e", EVALUAR, usuario], cwd=ROOT)
    return json.loads(datos)


def pdf(ruta, ficha, enlace, plantilla=None, muestra=False):
    c = Canvas(str(ruta), pagesize=(842, 631.5))
    c.setTitle("KubeCafé · " + ficha["id"])
    c.scale(842/1448, 842/1448)
    azul = "#006CB3"
    marino = "#07152F"

    def linea(texto, y, tam, color=marino, x=724, ancho=1200, fuente="Helvetica-Bold"):
        tam = min(tam, tam * ancho / max(1, c.stringWidth(texto, fuente, tam)))
        c.setFillColor(color)
        c.setFont(fuente, tam)
        c.drawCentredString(x, y, texto)

    if plantilla:
        c.drawImage(str(plantilla), 0, 0, width=1448, height=1086)
    else:
        c.setFillColor(marino)
        c.rect(0, 955, 1448, 131, fill=1, stroke=0)
        linea("CLOUD NATIVE MEDELLÍN     /     KUBECafé".upper(), 1005, 32, "#FFFFFF")
        linea("C E R T I F I C A D O", 825, 36, azul)
        linea("DE PARTICIPACIÓN", 736, 72)
        linea("Otorgado a", 612, 32, fuente="Helvetica")
        linea("Por su participación en el grupo de estudio", 421, 30, fuente="Helvetica")
        linea("Fundamentos de Docker y Kubernetes", 354, 50)
        linea("De Cero a Capitán", 285, 42, azul)
        linea("MEDELLÍN, COLOMBIA    /    " + ficha["fecha"], 155, 22)
    if not muestra:
        nombre = ficha["nombre"]
        nombre.encode("cp1252")  # Evita publicar caracteres que Helvetica no puede representar.
        linea(nombre, 522, 78, ancho=900)
    qr = QrCodeWidget(enlace, barWidth=168, barHeight=168, barLevel="M", barBorder=4)
    dibujo = Drawing(168, 168)
    dibujo.add(qr)
    c.setFillColorRGB(1, 1, 1)
    c.rect(52, 66, 168, 168, fill=1, stroke=0)
    renderPDF.draw(dibujo, c, 52, 66)
    linea("Ver portafolio" if muestra else "Verificar certificado", 45, 18, azul, 136, 199)
    linea("MUESTRA · SIN EMISIÓN" if muestra else "ID DE VERIFICACIÓN", 84, 17, azul)
    linea(ficha["id"], 50, 23, fuente="Courier-Bold", ancho=760)
    for area in [(52, 35, 220, 234), (334, 30, 1114, 110)]:
        c.linkURL(enlace, area, relative=1, thickness=0)
    c.save()


def pagina(ficha):
    vigente = ficha["estado"] == "vigente"
    estado = "Vigente" if vigente else "Revocado"
    enlaces = ""
    temas = ""
    if vigente:
        enlaces = '<a download href="./certificado.pdf">Descargar PDF</a>'
        if ficha["carpeta"]:
            url = REPO + "/tree/main/aportes-comunidad/soluciones-retos/" + ficha["carpeta"]
            enlaces += f' <a href="{escape(url)}">Ver portafolio</a>'
        if ficha["habilidades"]:
            lista = "".join(f'<li><b>{escape(h["semana"])} · {h["retos"]} retos</b><br>'
                            f'{escape(h["temas"])}</li>' for h in ficha["habilidades"])
            temas = f"<h2>Habilidades practicadas al emitir el certificado</h2><ul>{lista}</ul>"
    return f"""<!doctype html>
<html lang="es"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{estado} · Cloud Native Medellín</title>
<style>
body{{background:#edf5fc;color:#07152f;font:17px/1.5 system-ui;margin:0}}
main{{max-width:660px;margin:4vh auto;background:white;padding:5%;border-top:7px solid #006cb3}}
h1,h2{{line-height:1.2}} h2{{font-size:1.25em}}code{{overflow-wrap:anywhere}}
li{{margin-bottom:1em}}a{{display:inline-block;background:#064f88;color:white;padding:.7em;margin:.3em 0}}
strong{{color:{'#096249' if vigente else '#af1a30'}}}
</style><main>
Cloud Native Medellín · <strong>{estado}</strong>
<h1>Certificado de participación</h1>
<p>Fundamentos de Docker y Kubernetes · De Cero a Capitán</p>
<h2>{escape(ficha['nombre'])} · @{escape(ficha['usuario'])}</h2>
<p>Emisión · {ficha['fecha']}<br><code>{escape(ficha['id'])}</code></p>
<p>Compara el nombre y el identificador con los del PDF.</p>
{enlaces}{temas}
<p>Emitido por la comunidad Cloud Native Medellín.</p>
</main></html>
"""


def emitir(usuario, plantilla=None):
    ficha = participante(usuario)
    for registro in DEST.glob("KCF-*/registro.json"):
        anterior = json.loads(registro.read_text())
        if anterior["usuario"] == ficha["usuario"] and anterior["estado"] == "vigente":
            return anterior["id"]
    ficha.update(id="KCF-" + uuid.uuid4().hex.upper(), fecha=date.today().isoformat(),
                 estado="vigente")
    destino = DEST / ficha["id"]
    temporal = DEST / ("." + ficha["id"])
    temporal.mkdir()
    pdf(temporal / "certificado.pdf", ficha, PAGES + ficha["id"] + "/", plantilla)
    guardar(temporal, ficha)
    temporal.rename(destino)
    return ficha["id"]


def guardar(destino, ficha):
    (destino / "registro.json").write_text(json.dumps(ficha, ensure_ascii=False, indent=2) + "\n")
    (destino / "index.html").write_text(pagina(ficha))


def revocar(codigo):
    if not re.fullmatch(r"KCF-[A-F0-9]{32}", codigo):
        raise ValueError("ID inválido")
    destino = DEST / codigo
    ficha = json.loads((destino / "registro.json").read_text())
    ficha["estado"] = "revocado"
    guardar(destino, ficha)
    (destino / "certificado.pdf").unlink(missing_ok=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    accion = parser.add_mutually_exclusive_group(required=True)
    accion.add_argument("--emitir", metavar="USUARIO")
    accion.add_argument("--revocar", metavar="ID")
    parser.add_argument("--plantilla", type=Path, help="Fondo 4:3 sin nombre y con el año correcto")
    args = parser.parse_args()
    if args.emitir:
        codigo = emitir(args.emitir, args.plantilla)
    else:
        codigo = args.revocar
        revocar(codigo)
    print(PAGES + codigo + "/")
