"""
Crea / actualiza el Genie Space "Audience Intelligence · Banca MX"
desde notebooks/genie_space_config.yaml.

Usa el endpoint /api/2.0/data-rooms (alias actual de Genie Spaces).
Si el endpoint no está disponible en tu workspace, imprime las
instrucciones para crear manualmente desde la UI.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

CONFIG = Path(__file__).parent.parent / "notebooks" / "genie_space_config.yaml"
PROFILE = os.environ.get("DATABRICKS_PROFILE", "fe-vm-serverless-stable-rtpa")
WAREHOUSE = os.environ.get("WAREHOUSE_ID", "960301858d2768fd")


def parse_yaml_simple(path):
    """Mini parser para no depender de PyYAML."""
    # Para mantenerlo robusto, usa yaml si está disponible
    try:
        import yaml
        return yaml.safe_load(path.read_text())
    except ImportError:
        pass
    raise RuntimeError("Instala PyYAML: uv pip install pyyaml")


def call_api(method, path, payload=None):
    cmd = ["databricks", "--profile", PROFILE, "api", method, path]
    if payload is not None:
        cmd.extend(["--json", json.dumps(payload)])
    r = subprocess.run(cmd, capture_output=True, text=True)
    return r.returncode, r.stdout, r.stderr


def main():
    cfg = parse_yaml_simple(CONFIG)
    print(f"Configurando Genie Space: {cfg['title']}")
    print(f"  Tablas: {len(cfg['tables'])}")
    print(f"  Funciones: {len(cfg['functions'])}")
    print(f"  Ejemplos: {len(cfg['example_queries'])}")

    # Endpoint Genie Spaces: /api/2.0/data-rooms (en workspaces nuevos)
    # Si falla, intentamos /api/2.0/genie/spaces
    payload = {
        "title": cfg["title"],
        "description": cfg["description"],
        "warehouse_id": WAREHOUSE,
        "table_identifiers": [
            f"{t['catalog']}.{t['schema']}.{t['name']}" for t in cfg["tables"]
        ],
    }
    print("\nIntentando crear Space via API...")
    rc, out, err = call_api("post", "/api/2.0/data-rooms", payload)
    if rc != 0:
        # Fallback
        rc, out, err = call_api("post", "/api/2.0/genie/spaces", payload)
    if rc != 0:
        print("\nLa API de Genie Spaces no está disponible o requiere otro shape.")
        print("Stderr:", err[:500])
        print("\n=== INSTRUCCIONES MANUALES ===")
        print("1. Abre https://fevm-serverless-stable-rtpa.cloud.databricks.com")
        print("2. Genie (icono lateral) > New space")
        print(f"3. Nombre: {cfg['title']}")
        print(f"4. Warehouse: Serverless Starter Warehouse ({WAREHOUSE})")
        print("5. Agrega tablas:")
        for t in cfg["tables"]:
            print(f"   - {t['catalog']}.{t['schema']}.{t['name']}")
        print("6. Settings > Instructions: pegar contenido de 'general_instructions' del YAML")
        print(f"7. Sample Queries: agregar los {len(cfg['example_queries'])} ejemplos del YAML")
        print("\nLos archivos siguientes están listos para copy-paste:")
        write_paste_files(cfg)
        return
    print("OK Genie Space creado:")
    print(out[:500])


def write_paste_files(cfg):
    out_dir = CONFIG.parent / "genie_paste"
    out_dir.mkdir(exist_ok=True)
    (out_dir / "instructions.md").write_text(cfg["general_instructions"])
    examples_md = []
    for ex in cfg["example_queries"]:
        examples_md.append(f"### {ex['question']}\n\n```sql\n{ex['sql'].strip()}\n```\n")
    (out_dir / "example_queries.md").write_text("\n".join(examples_md))
    synonyms_md = "\n".join(
        f"- **{s['canonical']}**: {', '.join(s['aliases'])}" for s in cfg.get("synonyms", [])
    )
    (out_dir / "synonyms.md").write_text(synonyms_md)
    print(f"  Generado: {out_dir}/")


if __name__ == "__main__":
    sys.exit(main() or 0)
