"""Emite certificados de participación aprobados desde la raíz del repositorio."""
import argparse
import json
import os
import re
import subprocess
import uuid
from datetime import date, datetime
from zoneinfo import ZoneInfo
from html import escape
from pathlib import Path

from reportlab.graphics import renderPDF
from reportlab.graphics.barcode.qr import QrCodeWidget
from reportlab.graphics.shapes import Drawing
from reportlab.pdfgen.canvas import Canvas

ROOT = Path(__file__).resolve().parents[1]
DEST = ROOT / "certificados"
PLANTILLA = DEST / "plantilla.png"
MESES = ("enero", "febrero", "marzo", "abril", "mayo", "junio",
         "julio", "agosto", "septiembre", "octubre", "noviembre", "diciembre")
PAGES = "https://edwinbermudez91.github.io/Fundamentos-Kubernetes/certificados/"
REPO = "https://github.com/edwinbermudez91/Fundamentos-Kubernetes"
EVALUAR = """
const g = require('./scripts/generar-asistentes.js');
const usuario = process.argv[1].toLowerCase();
const persona = require('./asistentes.json').find(p =>
  g.cleanGithubUser(p.github).toLowerCase() === usuario);
if (!persona || g.INSTRUCTORS.includes(usuario)) {
  console.log('null');
  process.exit(0);
}
const progreso = g.evaluateUserProgress(usuario, g.discoverOfficialChallenges());
if (process.argv[2] === 'portafolio' && progreso.hasPortfolioDir) {
  g.generateStudentPortfolioReadme(persona, progreso);
}
const habilidades = progreso.detailedReport
  .filter(r => r.isComplete && g.WEEK_METADATA[r.weekKey])
  .map(r => ({semana:r.weekKey, temas:g.WEEK_METADATA[r.weekKey].skills,
              retos:r.solvedCount}));
console.log(JSON.stringify({nombre:persona.nombre, usuario, habilidades,
  cumple:g.cumpleRetosCertificado(progreso),
  proyectoFinal:Boolean(progreso.hasProyectoFinal),
  carpeta:progreso.hasPortfolioDir ? progreso.userFolderName : null}));
"""


def fecha_actual():
    return datetime.now(ZoneInfo("America/Bogota")).date().isoformat()


def fecha_legible(iso):
    dia = date.fromisoformat(iso)
    return f"{dia.day} de {MESES[dia.month - 1]} de {dia.year}"


def participante(usuario, actualizar=False):
    if not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9-]{0,38}", usuario):
        raise ValueError("Usuario de GitHub inválido")
    modo = "portafolio" if actualizar else "evaluar"
    datos = subprocess.check_output(["node", "-e", EVALUAR, usuario, modo], cwd=ROOT)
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

    c.drawImage(str(plantilla or PLANTILLA), 0, 0, width=1448, height=1086)
    nombre = ficha["nombre"].strip()
    nombre.encode("cp1252")  # Helvetica usa WinAnsi.
    linea(nombre, 522, 78, ancho=900)
    duracion = ("Duración: 7 semanas + Proyecto Final"
                if ficha.get("proyectoFinal")
                else "Duración: 7 semanas")
    dur_tam = min(23, 23 * 760 / max(1, c.stringWidth(duracion, "Helvetica-Bold", 23)))
    pill_w = c.stringWidth(duracion, "Helvetica-Bold", dur_tam) + 64
    pill_h = 36
    pill_x = 724 - pill_w / 2
    pill_y = 268
    c.setFillColor("#E8F3FC")
    c.setStrokeColor(azul)
    c.setLineWidth(1.8)
    c.roundRect(pill_x, pill_y, pill_w, pill_h, pill_h / 2, fill=1, stroke=1)
    c.setFillColor(marino)
    c.setFont("Helvetica-Bold", dur_tam)
    c.drawCentredString(724, pill_y + 10.5, duracion)
    linea("MEDELLÍN, COLOMBIA", 151, 21)
    linea("Fecha de emisión · " + fecha_legible(ficha["fecha"]), 120, 22,
          ancho=500, fuente="Helvetica")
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
        descarga = "./certificado.pdf"
        if ficha.get("release"):
            descarga = f"{REPO}/releases/download/{ficha['release']}/{ficha['id']}.pdf"
        enlaces = f'<a download href="{escape(descarga)}">Descargar PDF</a>'
        if ficha["carpeta"]:
            url = REPO + "/tree/main/aportes-comunidad/soluciones-retos/" + ficha["carpeta"]
            enlaces += f' <a href="{escape(url)}">Ver portafolio</a>'
        if ficha["habilidades"]:
            lista = "".join(f'<li><b>{escape(h["semana"])} · {h["retos"]} retos</b><br>'
                            f'{escape(h["temas"])}</li>' for h in ficha["habilidades"])
            temas = f"<h2>Habilidades practicadas al emitir el certificado</h2><ul>{lista}</ul>"
    duracion = ("Duración: 7 semanas + Proyecto Final"
                if ficha.get("proyectoFinal")
                else "Duración: 7 semanas")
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
<p>{duracion}<br>Emisión · {fecha_legible(ficha['fecha'])}<br><code>{escape(ficha['id'])}</code></p>
<p>Compara el nombre y el identificador con los del PDF.</p>
{enlaces}{temas}
<p>Emitido por la comunidad Cloud Native Medellín.</p>
</main></html>
"""


def autorizados():
    valor = os.environ.get("CERTIFICADOS_AUTORIZADOS", "").strip()
    if not valor:
        raise ValueError("Configura CERTIFICADOS_AUTORIZADOS con una lista JSON de usuarios")
    usuarios = json.loads(valor)
    if not isinstance(usuarios, list) or not all(
        isinstance(u, str) and re.fullmatch(r"[a-zA-Z0-9](?:[a-zA-Z0-9]|-(?=[a-zA-Z0-9])){0,38}", u)
        for u in usuarios
    ):
        raise ValueError("Se esperaba una lista JSON de usuarios de GitHub sin @")
    return {u.lower() for u in usuarios}


def sincronizar(permitidos, solo=None, plantilla=None, aprobaciones=None):
    registros = {}
    for archivo in DEST.glob("KCF-*/registro.json"):
        ficha = json.loads(archivo.read_text())
        if ficha["id"] != archivo.parent.name or not re.fullmatch(r"KCF-[A-F0-9]{32}", ficha["id"]):
            raise ValueError(f"Registro incoherente en {archivo}")
        registros.setdefault(ficha["usuario"], []).append(ficha)

    usuarios = permitidos | set(registros)
    if solo:
        if solo.lower() not in permitidos:
            raise ValueError("Participante sin autorización")
        usuarios = {solo.lower()}

    for usuario in sorted(usuarios):
        historial = registros.get(usuario, [])
        vigentes = [r for r in historial if r["estado"] == "vigente"]
        if len(vigentes) > 1:
            raise ValueError(f"Hay certificados vigentes duplicados para {usuario}")
        if vigentes:
            ficha = vigentes[0]
            destino = DEST / ficha["id"]
            if not (destino / "certificado.pdf").is_file():
                raise FileNotFoundError(f"PDF ausente en {destino}")
            visible = usuario in permitidos or bool(ficha.get("aprobacion"))
            if ficha.get("publicarBoton") != visible:
                ficha["publicarBoton"] = visible
                guardar(destino, ficha)
            participante(usuario, actualizar=True)
            print(f"{usuario} · registro existente · {ficha['id']}")
            continue
        if usuario not in permitidos or (historial and not solo):
            continue  # La reemisión tras revocación requiere una orden explícita.
        ficha = participante(usuario)
        if not ficha or not ficha.pop("cumple"):
            print(f"{usuario} · pendiente de registro o de los 32 retos")
            if solo:
                raise ValueError("Faltan requisitos para la emisión")
            continue
        if aprobaciones and usuario in aprobaciones:
            ficha["aprobacion"] = aprobaciones[usuario]
        codigo = emitir(ficha, plantilla)
        participante(usuario, actualizar=True)
        print(f"{usuario} · {PAGES}{codigo}/")


def emitir(ficha, plantilla):
    if os.environ.get("KCF_RELEASE"):
        etiqueta = os.environ["KCF_RELEASE"]
        if not re.fullmatch(r"kcf-certificados-[0-9]+", etiqueta):
            raise ValueError("Etiqueta de emisión inválida")
        ficha["release"] = etiqueta
        if "aprobacion" in ficha:
            ficha["autorizacion"] = f"{REPO}/actions/runs/{ficha['aprobacion']['revision']}"
        else:
            ficha["autorizacion"] = os.environ["KCF_AUTORIZACION"]
    ficha["publicarBoton"] = True
    ficha.update(id="KCF-" + uuid.uuid4().hex.upper(), fecha=fecha_actual(),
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
    ficha["publicarBoton"] = False
    guardar(destino, ficha)
    (destino / "certificado.pdf").unlink(missing_ok=True)
    participante(ficha["usuario"], actualizar=True)


def regenerar(permitidos, plantilla=None):
    """Regenera los PDF y páginas de los certificados vigentes conservando ID y fecha."""
    for archivo in sorted(DEST.glob("KCF-*/registro.json")):
        ficha = json.loads(archivo.read_text())
        if ficha.get("estado") != "vigente":
            continue
        usuario = ficha["usuario"]
        datos = participante(usuario)
        if datos:
            ficha["proyectoFinal"] = bool(datos.get("proyectoFinal"))
            ficha["habilidades"] = datos.get("habilidades", ficha.get("habilidades", []))
            ficha["carpeta"] = datos.get("carpeta", ficha.get("carpeta"))
        if os.environ.get("KCF_RELEASE"):
            etiqueta = os.environ["KCF_RELEASE"]
            if not re.fullmatch(r"kcf-certificados-[0-9]+", etiqueta):
                raise ValueError("Etiqueta de emisión inválida")
            ficha["release"] = etiqueta
        destino = DEST / ficha["id"]
        pdf(destino / "certificado.pdf", ficha, PAGES + ficha["id"] + "/", plantilla)
        guardar(destino, ficha)
        participante(usuario, actualizar=True)
        print(f"{usuario} · regenerado · {ficha['id']} · pf={ficha.get('proyectoFinal', False)}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    accion = parser.add_mutually_exclusive_group(required=True)
    accion.add_argument("--automatico", action="store_true")
    accion.add_argument("--emitir", metavar="USUARIO")
    accion.add_argument("--regenerar", action="store_true")
    accion.add_argument("--revocar", metavar="ID")
    parser.add_argument("--plantilla", type=Path, help="Fondo 4:3 sin nombre, fecha, QR ni ID")
    args = parser.parse_args()
    if args.revocar:
        revocar(args.revocar)
        print(PAGES + args.revocar + "/")
    elif args.regenerar:
        regenerar(autorizados(), args.plantilla)
    else:
        sincronizar(autorizados(), args.emitir, args.plantilla)
