"""Pruebas sin API, publicaciones ni datos de participantes reales."""
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import aprobaciones as app


class Aprobacion(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.raiz = Path(tmp.name)
        self.personas = [{"github": "Ana", "nombre": "Ana Pérez"}]
        (self.raiz / "asistentes.json").write_text(json.dumps(self.personas))
        self.ficha = dict(usuario="ana", nombre="Ana Pérez", cumple=True,
                          habilidades=[], carpeta="Ana")
        self.run = dict(id=123, conclusion="success", head_sha="f" * 40,
                        head_branch="main", event="workflow_dispatch",
                        display_title="Certificado para @ana")
        self.revision = dict(state="approved", user={"id": app.REVISOR},
                             environments=[{"name": "certificados"}])
        self.runs = [self.run]
        self.mock(patch.dict(os.environ, CERTIFICADOS_AUTORIZADOS="[]",
                             KCF_RELEASE="kcf-certificados-123"))
        self.mock(patch.object(app.cert, "ROOT", self.raiz))
        self.mock(patch.object(app.cert, "DEST", self.raiz))
        self.mock(patch.object(app.cert, "participante", side_effect=lambda *a, **kw: self.ficha.copy()))
        self.mock(patch.object(app, "api", side_effect=self.api))
        self.enviar = self.mock(patch.object(app.subprocess, "run"))

    def mock(self, cambio):
        self.addCleanup(cambio.stop)
        return cambio.start()

    def api(self, ruta, *args):
        if "workflows/" in ruta:
            return [{"workflow_runs": self.runs}]
        if ruta.endswith("/approvals"):
            return [self.revision]
        if ruta.startswith("contents/"):
            return self.personas
        self.fail(ruta)

    def test_solicitar_solo_al_completar(self):
        self.runs.clear()
        self.ficha["cumple"] = False
        app.procesar()
        self.enviar.assert_not_called()
        self.ficha["cumple"] = True
        app.procesar()
        self.enviar.assert_called_once()
        self.assertIn("usuario=ana", self.enviar.call_args.args[0])
        self.assertFalse(app.emitidos())

    def test_no_duplicar_ni_emitir_tras_rechazo(self):
        self.runs.append(dict(self.run, id=124, conclusion=None))
        for estado in (None, "failure", "cancelled"):
            self.runs[-1]["conclusion"] = estado
            app.procesar()
        self.enviar.assert_not_called()
        self.assertFalse(app.emitidos())

    def test_revisor_y_entorno_obligatorios(self):
        for cambio in ({"state": "rejected"}, {"user": {"id": 1}}, {"environments": []}):
            with patch.dict(self.revision, cambio), self.assertRaises(ValueError):
                app.procesar()
        self.assertFalse(app.emitidos())

    def test_cambio_de_identidad_o_progreso(self):
        self.ficha["nombre"] = "Otra persona"
        app.procesar()
        self.ficha["nombre"] = "Ana Pérez"
        self.ficha["cumple"] = False
        app.procesar()
        self.assertFalse(app.emitidos())

    def test_aprobar_conservar_y_revocar(self):
        app.procesar()
        registro, = self.raiz.glob("KCF-*/registro.json")
        antes = registro.read_bytes()
        self.assertEqual(json.loads(antes)["aprobacion"]["revision"], 123)
        self.runs.clear()
        app.procesar()
        self.assertEqual(antes, registro.read_bytes())
        app.cert.revocar(registro.parent.name)
        app.procesar()
        self.enviar.assert_not_called()
        self.assertFalse((registro.parent / "certificado.pdf").exists())


if __name__ == "__main__":
    unittest.main()
