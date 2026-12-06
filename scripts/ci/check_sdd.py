#!/usr/bin/env python3
"""Validate SDD evidence and catalog integrity without network or model access."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import shutil
import sys
import tempfile


SHA256_RE = re.compile(r"[0-9a-f]{64}")
REVISION_RE = re.compile(r"/resolve/([0-9a-f]{40})/")
ID_RE = re.compile(r"[a-z0-9][a-z0-9.-]*")


def validate_catalog(catalog, plan):
    ids = [entry.get("id") for entry in catalog]
    if len(set(ids)) != len(ids):
        raise ValueError("IDs duplicados en el catálogo")
    hashes = [entry.get("sha256") for entry in catalog]
    if len(set(hashes)) != len(hashes):
        raise ValueError("SHA-256 duplicados en el catálogo")
    urls = [entry.get("url") for entry in catalog]
    if len(set(urls)) != len(urls):
        raise ValueError("URLs duplicadas en el catálogo")
    for entry in catalog:
        model_id = entry.get("id")
        if not isinstance(model_id, str) or not ID_RE.fullmatch(model_id):
            raise ValueError(f"ID de catálogo inválido: {model_id!r}")
        for field in ("name", "url", "description", "sha256", "chat_template"):
            if not isinstance(entry.get(field), str) or not entry[field].strip():
                raise ValueError(f"Campo {field} ausente en {model_id}")
        if not isinstance(entry.get("size_mb"), int) or entry["size_mb"] <= 0:
            raise ValueError(f"size_mb inválido en {model_id}")
        context = entry.get("n_ctx_recommended")
        if not isinstance(context, int) or not 128 <= context <= 1048576:
            raise ValueError(f"n_ctx_recommended inválido en {model_id}")
        if entry["chat_template"] != "auto":
            raise ValueError(f"chat_template distinto de auto en {model_id}")
        if not entry["url"].startswith("https://huggingface.co/"):
            raise ValueError(f"Proveedor no admitido en {model_id}")
        if not REVISION_RE.search(entry["url"]):
            raise ValueError(f"URL sin revisión fija en {model_id}")
        if not entry["url"].split("?", 1)[0].endswith(".gguf"):
            raise ValueError(f"URL sin archivo GGUF en {model_id}")
        if not SHA256_RE.fullmatch(entry["sha256"]):
            raise ValueError(f"SHA-256 inválido en {model_id}")
        if f"| `{model_id}` | `{entry['sha256'][:12]}` |" not in plan:
            raise ValueError(f"Matriz SDD desactualizada: {model_id}")
    for number in range(1, 12):
        if f"RF-{number:02}" not in plan:
            raise ValueError(f"Falta trazabilidad de RF-{number:02}")
    return len(ids)


def validate(root):
    evidence = root / "JULIA/docs/evidencias"
    manifest = json.loads((evidence / "continuacion-sdd-verificacion.json").read_text())
    checks = manifest["checks"]
    if not checks or not manifest["passed"]:
        raise ValueError("El informe de verificación no está aprobado")
    for check in checks:
        path = (evidence / check["log"]).resolve()
        if not path.is_relative_to(evidence.resolve()):
            raise ValueError("Log fuera del directorio de evidencias")
        if check["exit_code"] != 0:
            raise ValueError(f"Comprobación fallida: {check['name']}")
        if hashlib.sha256(path.read_bytes()).hexdigest() != check["log_sha256"]:
            raise ValueError(f"Log modificado: {check['name']}")
    integration = json.loads((evidence / "integracion-sdd-checks.json").read_text())
    cases = integration.get("checks") or []
    if not cases or not all(case.get("passed") for case in cases):
        raise ValueError("Las pruebas de integración del validador SDD no están aprobadas")
    catalog = json.loads(
        (root / "memvid-agent-core/src/models_catalog.json").read_text()
    )
    plan = (root / "JULIA/docs/PLAN-PRUEBAS-Y-TRAZABILIDAD.md").read_text()
    models = validate_catalog(catalog, plan)
    return {
        "logs": len(checks),
        "models": models,
        "integration_cases": len(cases),
    }


def _expect_failure(root, name, needle, mutate, restore):
    try:
        mutate()
        try:
            validate(root)
        except ValueError as error:
            passed = needle in str(error)
            detail = str(error)
        else:
            passed = False
            detail = "El validador aceptó una evidencia inválida"
    finally:
        restore()
    return {"case": name, "kind": "injected", "passed": passed, "detail": detail}


def self_test(root):
    """Inject failures into a temporary copy and check the validator rejects them."""
    with tempfile.TemporaryDirectory(prefix="sdd-selftest-") as tmp_name:
        tmp = Path(tmp_name)
        evidence = tmp / "JULIA/docs/evidencias"
        shutil.copytree(root / "JULIA/docs/evidencias", evidence)
        (tmp / "memvid-agent-core/src").mkdir(parents=True)
        (tmp / "JULIA/docs").mkdir(parents=True, exist_ok=True)
        catalog_path = tmp / "memvid-agent-core/src/models_catalog.json"
        plan_path = tmp / "JULIA/docs/PLAN-PRUEBAS-Y-TRAZABILIDAD.md"
        shutil.copyfile(root / "memvid-agent-core/src/models_catalog.json", catalog_path)
        shutil.copyfile(
            root / "JULIA/docs/PLAN-PRUEBAS-Y-TRAZABILIDAD.md", plan_path
        )
        catalog_text = catalog_path.read_text()
        plan_text = plan_path.read_text()
        cases = [
            {
                "case": "evidencia válida",
                "kind": "valid",
                "passed": bool(validate(tmp)),
                "detail": "El validador acepta el estado actual",
            }
        ]

        log_path = evidence / "continuacion-sdd/diff-check.log"
        log_bytes = log_path.read_bytes()

        def tamper_log():
            log_path.write_bytes(log_bytes + b"alterado\n")

        cases.append(
            _expect_failure(
                tmp,
                "log alterado rechazado",
                "Log modificado: diff-check",
                tamper_log,
                lambda: log_path.write_bytes(log_bytes),
            )
        )

        def stale_matrix():
            plan_path.write_text(
                plan_text.replace("| `gemma3-4b` | `499603024258` |",
                                  "| `gemma3-4b` | `000000000000` |")
            )

        cases.append(
            _expect_failure(
                tmp,
                "matriz obsoleta rechazada",
                "Matriz SDD desactualizada: gemma3-4b",
                stale_matrix,
                lambda: plan_path.write_text(plan_text),
            )
        )

        catalog = json.loads(catalog_text)
        first = catalog[0]

        def unpinned_url():
            broken = json.loads(catalog_text)
            broken[0]["url"] = first["url"].replace(
                REVISION_RE.search(first["url"]).group(1), "main"
            )
            catalog_path.write_text(json.dumps(broken))

        cases.append(
            _expect_failure(
                tmp,
                "URL sin revisión rechazada",
                "URL sin revisión fija",
                unpinned_url,
                lambda: catalog_path.write_text(catalog_text),
            )
        )

        def duplicate_id():
            broken = json.loads(catalog_text)
            broken[1]["id"] = broken[0]["id"]
            catalog_path.write_text(json.dumps(broken))

        cases.append(
            _expect_failure(
                tmp,
                "ID duplicado rechazado",
                "IDs duplicados",
                duplicate_id,
                lambda: catalog_path.write_text(catalog_text),
            )
        )

        def missing_requirement():
            plan_path.write_text(plan_text.replace("RF-11", "RF-XX"))

        cases.append(
            _expect_failure(
                tmp,
                "requisito ausente rechazado",
                "Falta trazabilidad de RF-11",
                missing_requirement,
                lambda: plan_path.write_text(plan_text),
            )
        )
    return cases


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--self-test", action="store_true",
                        help="prueba el validador con fallos inyectados")
    parser.add_argument("--json", action="store_true",
                        help="emite el resultado en JSON")
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[2]
    if args.self_test:
        try:
            cases = self_test(root)
        except (OSError, ValueError, KeyError) as error:
            print(f"SDD: ERROR: {error}", file=sys.stderr)
            return 1
        passed = all(case["passed"] for case in cases)
        if args.json:
            print(json.dumps({
                "checks": cases,
                "scope": ("Validador SDD y fallos inyectados en una copia temporal; "
                          "no repite la suite completa ni ejecuta CI remota"),
            }, indent=2, ensure_ascii=False))
        else:
            for case in cases:
                status = "ok" if case["passed"] else "FAIL"
                print(f"SDD self-test: {status} {case['case']}: {case['detail']}")
        return 0 if passed else 1
    try:
        summary = validate(root)
    except (OSError, ValueError, KeyError) as error:
        print(f"SDD: ERROR: {error}", file=sys.stderr)
        return 1
    print(f"SDD: {summary['logs']} logs íntegros, {summary['models']} modelos "
          f"validados y trazados, {summary['integration_cases']} casos de "
          f"integración aprobados")
    print("La evidencia histórica no certifica el código actual ni todos los modelos.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
