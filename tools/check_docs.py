"""Comprueba la documentación sin cargar Odoo ni ejecutar manifiestos."""

import argparse
import ast
import re
from pathlib import Path

from code_inventory import code_inventory, differences

ROOT = Path(__file__).resolve().parents[1]
DOCS = ROOT / "docs"
MATRIX = DOCS / "TRACEABILITY.md"
CATALOG = DOCS / "DEPENDENCIES.md"
CODE = DOCS / "INVENTARIO_DEL_CODIGO.md"
LINK = re.compile(r"\[([^\]\n]+)\]\(([^)\n]+)\)")


def inventory():
    """Incluye los complementos de validación, fuera del addons-path normal."""
    lines = [
        "# Dependencias directas de la rama",
        "",
        "Generado con `python3 tools/check_docs.py --write`. Cada enlace abre",
        "el manifiesto con los datos, el orden de carga y los hooks.",
        "Consultar también [integraciones opcionales](ARCHITECTURE.md).",
        "",
        "| Módulo | Versión | Uso | Depends | Python externo |",
        "| --- | --- | --- | --- | --- |",
    ]
    manifests = sorted(ROOT.glob("*/__manifest__.py"))
    manifests += sorted(ROOT.glob("*/validation/*/__manifest__.py"))
    for path in manifests:
        data = ast.literal_eval(path.read_text(encoding="utf-8"))
        role = "Instalable" if data.get("installable", True) else "Desactivado"
        if path.parent.parent.name == "validation":
            role = "Solo pruebas"
        packages = data.get("external_dependencies", {}).get("python", [])
        link = f"[{path.parent.name}](../{path.relative_to(ROOT).as_posix()})"
        lines.append(
            f"| {link} | {data['version']} | {role} | "
            f"{', '.join(data['depends'])} | {', '.join(packages) or '—'} |"
        )
    return "\n".join(lines) + "\n"


def check_links():
    """Revisa destinos locales y, en las fichas, funciones Python enlazadas."""
    pages = [*ROOT.glob("*.md"), *DOCS.rglob("*.md"), *ROOT.glob("*/README.md")]
    for page in pages:
        for label, href in LINK.findall(page.read_text(encoding="utf-8")):
            if href.startswith(("http:", "https:", "mailto:")):
                continue
            path, _, anchor = href.partition("#")
            target = (page.parent / path).resolve() if path else page
            if not target.is_relative_to(ROOT) or not target.exists():
                yield f"{page.name}: destino inválido {href}"
                continue
            if anchor and target.suffix == ".md":
                headings = re.findall(
                    r"^#+ (.+)$", target.read_text(encoding="utf-8"), re.M
                )
                if anchor not in {
                    re.sub(r"[^\w -]", "", h.lower()).replace(" ", "-")
                    for h in headings
                }:
                    yield f"{page.name}: sección inexistente {href}"
            if page != MATRIX or target.suffix != ".py" or label == "__manifest__":
                continue
            tree = ast.parse(target.read_text(encoding="utf-8"))
            if not any(
                isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
                and node.name == label
                for node in ast.walk(tree)
            ):
                yield f"{href}: símbolo ausente {label}"


def check_index():
    """Detecta código nuevo sin descripción y rutas retiradas del proyecto."""
    page = (DOCS / "INDICE_DEL_CODIGO.md").read_text(encoding="utf-8")
    indexed = set(re.findall(r"^\|\s*`([^`]+)`\s*\|", page, re.M))
    for name in sorted(indexed):
        if not (ROOT / name).is_file():
            yield f"Ruta obsoleta en el índice: {name}"
    folders = [p.parent for p in ROOT.glob("*/__manifest__.py")]
    for folder in [*folders, ROOT / "tools"]:
        for path in sorted(folder.rglob("*")):
            if path.suffix not in {".py", ".xml", ".csv", ".js"} or not path.is_file():
                continue
            name = path.relative_to(ROOT).as_posix()
            if name not in indexed:
                yield f"Falta describir {name} en INDICE_DEL_CODIGO.md"


def check_matrix():
    """Cada ficha asocia regla, invariante, código y prueba o brecha."""
    text = MATRIX.read_text(encoding="utf-8")
    for path in ROOT.glob("*/__manifest__.py"):
        if f"](../{path.parent.name}/)" not in text:
            yield f"Falta el módulo {path.parent.name} en {MATRIX.name}"
    seen = set()
    for block in text.split("\n### ")[1:]:
        key = block.split()[0].removeprefix("FUNC-")
        if not re.match(r"^FUNC-[A-Z0-9]+-\d+ ", block) or key in seen:
            yield f"Identificador inválido o repetido: {key}"
        seen.add(key)
        for prefix in ("BR", "INV"):
            if block.count(f"**{prefix}-{key}**") != 1:
                yield f"Revisar {prefix}-{key}"
        if "- Código en [" not in block:
            yield f"Falta implementación de {key}"
        if "- Pruebas en [test_" not in block and "- Brecha documentada:" not in block:
            yield f"Falta prueba o brecha de {key}"
    if not seen:
        yield "No hay fichas funcionales"


def check_code():
    """Avisa de cada pieza retirada, añadida o modificada sin regenerar."""
    current = code_inventory(ROOT)
    saved = CODE.read_text(encoding="utf-8") if CODE.exists() else ""
    if saved != current:
        yield (
            "El inventario del código no coincide. Si falta alguna pieza (-), "
            "comprueba en docs/CODIGO_DELICADO.md que se puede retirar. Si todo "
            "es intencionado, ejecuta python3 tools/check_docs.py --write"
        )
        yield from differences(saved, current)


def main():
    """Comprueba la documentación y sale con error si algo no coincide."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true", help="Regenerar inventarios")
    args = parser.parse_args()
    expected = inventory()
    if args.write:
        CATALOG.write_text(expected, encoding="utf-8")
        CODE.write_text(code_inventory(ROOT), encoding="utf-8")
    errors = [*check_links(), *check_index(), *check_matrix(), *check_code()]
    if not CATALOG.exists() or CATALOG.read_text(encoding="utf-8") != expected:
        errors.append("Regenerar el inventario con python3 tools/check_docs.py --write")
    if errors:
        raise SystemExit("\n".join(errors))


if __name__ == "__main__":
    main()
