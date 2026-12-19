"""Regresiones sobre recursos reales del chart renderizado en memoria."""
import copy
import subprocess
import unittest

import yaml

from validar_workloads import validar


class SeguridadKubeCafe(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        salida = subprocess.check_output([
            "helm", "template", "ci", "proyecto-final/chart/kubecafe-express"
        ], text=True)
        cls.docs = [doc for doc in yaml.safe_load_all(salida) if doc]

    def setUp(self):
        self.recursos = copy.deepcopy(self.docs)
        caja = next(d for d in self.recursos if d["kind"] == "Deployment"
                    and d["metadata"]["name"] == "kubecafe-caja")
        self.pod = caja["spec"]["template"]["spec"]
        self.init = self.pod["initContainers"][0]

    def test_chart_real(self):
        self.assertGreaterEqual(validar(self.recursos), 5)

    def test_privilegios_del_init(self):
        self.init["securityContext"]["allowPrivilegeEscalation"] = True
        with self.assertRaisesRegex(ValueError, "initContainers/wait-for-db: privilegios"):
            validar(self.recursos)

    def test_segundo_contenedor_no_hereda_la_proteccion_del_primero(self):
        auxiliar = copy.deepcopy(self.pod["containers"][0])
        auxiliar["name"] = "auxiliar"
        auxiliar["securityContext"]["readOnlyRootFilesystem"] = False
        self.pod["containers"].append(auxiliar)
        with self.assertRaisesRegex(ValueError, "containers/auxiliar: raíz"):
            validar(self.recursos)

    def test_uid_del_contenedor_prevalece_sobre_el_pod(self):
        self.init["securityContext"]["runAsUser"] = 0
        with self.assertRaisesRegex(ValueError, "UID no root"):
            validar(self.recursos)

    def test_etiqueta_implicita_y_latest(self):
        for image in ("busybox", "busybox:latest", "registry:5000/busybox", "busybox@sha256:abcd"):
            with self.subTest(image=image), self.assertRaisesRegex(ValueError, "imagen sin versión"):
                self.init["image"] = image
                validar(self.recursos)

    def test_token_explicito_del_pod(self):
        self.pod["automountServiceAccountToken"] = True
        with self.assertRaisesRegex(ValueError, "token"):
            validar(self.recursos)

    def test_consumo_sin_limites(self):
        del self.init["resources"]["limits"]
        with self.assertRaisesRegex(ValueError, "faltan limits"):
            validar(self.recursos)


if __name__ == "__main__":
    unittest.main()
