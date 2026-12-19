"""Valida el YAML renderizado de KubeCafé, incluidas las pruebas de Helm."""
import re
import sys
import yaml


def exigir(condicion, recurso, requisito):
    if not condicion:
        raise ValueError(f"{recurso}: {requisito}")


def validar(documentos):
    cuentas = {d["metadata"]["name"]: d for d in documentos if d["kind"] == "ServiceAccount"}
    tipos = {d["kind"] for d in documentos}
    exigir({"ResourceQuota", "LimitRange"} <= tipos, "chart", "faltan cuotas o límites")
    total = 0
    for doc in documentos:
        tipo = doc["kind"]
        if tipo not in {"Pod", "Deployment", "StatefulSet", "DaemonSet", "Job", "CronJob", "ReplicaSet"}:
            continue
        total += 1
        nombre = f'{tipo}/{doc["metadata"]["name"]}'
        spec = doc["spec"]
        if tipo == "CronJob":
            spec = spec["jobTemplate"]["spec"]
        pod = spec if tipo == "Pod" else spec["template"]["spec"]
        cuenta = cuentas.get(pod.get("serviceAccountName", "default"), {})
        exigir(pod.get("automountServiceAccountToken", cuenta.get("automountServiceAccountToken")) is False,
               nombre, "no montar automáticamente el token de la cuenta")
        exigir(not any(pod.get(k) for k in ("hostNetwork", "hostPID", "hostIPC")), nombre, "aislar del host")
        exigir(not any("hostPath" in v for v in pod.get("volumes", [])), nombre, "hostPath prohibido")
        base = pod.get("securityContext", {})
        exigir(pod.get("containers"), nombre, "faltan contenedores")
        for clase in ("containers", "initContainers", "ephemeralContainers"):
            for cont in pod.get(clase, []):
                ref = f'{nombre}/{clase}/{cont["name"]}'
                ctx = cont.get("securityContext", {})
                efectivo = {**base, **ctx}
                uid = efectivo.get("runAsUser")
                exigir(efectivo.get("runAsNonRoot") is True and type(uid) is int and uid > 0, ref, "UID no root")
                exigir(efectivo.get("seccompProfile", {}).get("type") == "RuntimeDefault", ref, "seccomp")
                exigir(ctx.get("allowPrivilegeEscalation") is False and not ctx.get("privileged"), ref, "privilegios")
                exigir(ctx.get("readOnlyRootFilesystem") is True, ref, "raíz de solo lectura")
                caps = ctx.get("capabilities", {})
                exigir("ALL" in caps.get("drop", []) and not caps.get("add"), ref, "eliminar capabilities")
                imagen = cont.get("image", "").split("/")[-1]
                tag, _, digest = imagen.partition("@")
                exigir(not tag.endswith(":latest") and (
                    bool(re.fullmatch(r"sha256:[0-9a-f]{64}", digest)) if "@" in imagen
                    else bool(re.fullmatch(r"[^:]+:[A-Za-z0-9_][A-Za-z0-9_.-]*", tag))
                ), ref, "imagen sin versión o digest válido")
                for campo in ("requests", "limits"):
                    recursos = cont.get("resources", {}).get(campo, {})
                    exigir(all(recursos.get(k) for k in ("memory", "cpu")), ref, f"faltan {campo}")
    exigir(total >= 5, "chart", "faltan workloads")
    return total


if __name__ == "__main__":
    docs = [d for d in yaml.safe_load_all(sys.stdin) if d]
    print(f"{validar(docs)} workloads verificados")
