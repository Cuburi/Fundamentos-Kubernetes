"""Pruebas de emisión en un registro temporal sin credenciales reales."""
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import certificados as cert


class Emision(unittest.TestCase):
    def setUp(self):
        temporal = tempfile.TemporaryDirectory()
        self.addCleanup(temporal.cleanup)
        self.destino = Path(temporal.name)
        self.sustituir("DEST", self.destino)
        self.evaluar = self.sustituir("participante")
        self.evaluar.side_effect = lambda usuario, actualizar=False: {
            "nombre": "Estudiante de Prueba", "usuario": usuario,
            "cumple": usuario == "aprobado", "habilidades": [], "carpeta": usuario
        }

    def sustituir(self, campo, *valor):
        cambio = patch.object(cert, campo, *valor)
        self.addCleanup(cambio.stop)
        return cambio.start()

    def test_lista(self):
        for valor in ("", "null", "{}", '["../ruta"]', '[""]', '["@usuario"]'):
            with self.subTest(valor=valor), patch.dict(os.environ, CERTIFICADOS_AUTORIZADOS=valor):
                with self.assertRaises(ValueError):
                    cert.autorizados()
        with patch.dict(os.environ, CERTIFICADOS_AUTORIZADOS='["Ana","ana"]'):
            self.assertEqual(cert.autorizados(), {"ana"})

    def test_sin_permiso_o_sin_retos(self):
        with self.assertRaises(ValueError):
            cert.sincronizar(set(), "aprobado")
        cert.sincronizar({"pendiente"})
        self.assertFalse(list(self.destino.iterdir()))

    def test_emision_y_revocacion(self):
        lista = {"aprobado"}
        cert.sincronizar(lista)
        carpeta, = self.destino.iterdir()
        pdf = carpeta / "certificado.pdf"
        contenido = pdf.read_bytes()
        self.assertTrue(contenido.startswith(b"%PDF"))
        self.assertIn(carpeta.name, (carpeta / "index.html").read_text())
        cert.sincronizar(lista)
        self.assertEqual(list(self.destino.iterdir()), [carpeta])
        self.assertEqual(pdf.read_bytes(), contenido)
        cert.sincronizar(set())
        self.assertIn('"publicarBoton": false', (carpeta / "registro.json").read_text())
        cert.revocar(carpeta.name)
        cert.sincronizar(lista)
        self.assertEqual(list(self.destino.iterdir()), [carpeta])
        self.assertFalse(pdf.exists())
        self.assertIn("Revocado", (carpeta / "index.html").read_text())


if __name__ == "__main__":
    unittest.main()
