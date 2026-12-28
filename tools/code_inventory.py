"""Genera el inventario de piezas del código sin cargar Odoo.

Para qué sirve: borrar un campo, un método, una vista o una prueba no siempre
provoca un error. Este inventario convierte cualquier desaparición en una línea
visible. ``check_docs.py`` lo compara con ``docs/INVENTARIO_DEL_CODIGO.md`` y
GitHub Actions falla si no coinciden.

Solo lee archivos: analiza el Python con ``ast`` y el XML como texto. Nunca
importa ni ejecuta los módulos. No juzga si un cambio es correcto, solo avisa.
"""

import ast
import csv
import difflib
from pathlib import Path
from xml.etree import ElementTree

HEADER = """# Inventario del código

Generado con `python3 tools/check_docs.py --write`. No editar a mano.

Lista lo que existe en cada módulo: campos, métodos, restricciones, vistas,
permisos, datos y pruebas. Si un cambio borra una línea de aquí, ha retirado
esa pieza. Antes de aceptarlo, consulta el [código delicado](CODIGO_DELICADO.md).
El significado de cada archivo está en el [índice](INDICE_DEL_CODIGO.md).
"""

_FUNCTIONS = (ast.FunctionDef, ast.AsyncFunctionDef)


def _short(text, limit=160):
    """Deja un texto en una sola línea y lo recorta para que sea legible."""
    text = " ".join((text or "").split())
    return text if len(text) <= limit else text[: limit - 1] + "…"


def _function(node):
    """Describe un método con sus decoradores y si continúa con ``super()``.

    Los decoradores se incluyen porque quitar un ``@api.depends`` cambia el
    comportamiento aunque el cuerpo del método siga igual.
    """
    extends = any(
        isinstance(child, ast.Call)
        and isinstance(child.func, ast.Name)
        and child.func.id == "super"
        for child in ast.walk(node)
    )
    yield f"método {node.name}({_short(ast.unparse(node.args))})" + (
        " [llama a super]" if extends else ""
    )
    for decorator in node.decorator_list:
        # Un argumento por línea: así se ve qué dependencia desaparece.
        if isinstance(decorator, ast.Call):
            yield f"  @{ast.unparse(decorator.func)}"
            for argument in decorator.args:
                yield f"    {_short(ast.unparse(argument))}"
        else:
            yield f"  @{ast.unparse(decorator)}"


def _assignment(node):
    """Describe un campo, una restricción o un atributo de clase o de módulo."""
    names = ", ".join(ast.unparse(target) for target in node.targets)
    call = node.value
    if isinstance(call, ast.Call):
        kind = ast.unparse(call.func)
        options = [
            f"{item.arg}={_short(ast.unparse(item.value), 80)}"
            for item in call.keywords
            if item.arg in {"compute", "related", "groups", "ondelete", "required"}
        ]
        return f"{names} = {kind}({', '.join(options)})"
    if isinstance(call, ast.Constant):
        return f"{names} = {_short(ast.unparse(call))}"
    return names


def python_items(path):
    """Enumera clases, campos, métodos, funciones y constantes de un archivo."""
    for node in ast.parse(path.read_text(encoding="utf-8")).body:
        if isinstance(node, _FUNCTIONS):
            yield from _function(node)
        elif isinstance(node, ast.Assign):
            yield _assignment(node)
        elif isinstance(node, ast.ImportFrom) and path.name == "__init__.py":
            # En Odoo, quitar un import de __init__ desactiva el archivo entero.
            for alias in node.names:
                yield f"importa {'.' * node.level}{node.module or ''} {alias.name}"
        elif isinstance(node, ast.ClassDef):
            yield f"clase {node.name}"
            for child in node.body:
                if isinstance(child, _FUNCTIONS):
                    yield from (f"  {line}" for line in _function(child))
                elif isinstance(child, ast.Assign):
                    yield f"  {_assignment(child)}"


def _view_items(root):
    """Enumera lo que una vista cambia: xpath, atributos, campos y botones."""
    for node in root.iter():
        if node.tag == "xpath":
            yield f"  xpath {node.get('position')}: {_short(node.get('expr'))}"
        elif node.tag == "attribute":
            yield f"    atributo {node.get('name')} = {_short(node.text)}"
        elif node.tag in {"field", "button"} and node.get("name"):
            yield f"    {node.tag} {node.get('name')}"
        elif node.get("t-call"):
            yield f"    t-call {node.get('t-call')}"


def xml_items(path):
    """Enumera registros, plantillas, menús y llamadas de un archivo de datos."""
    for node in ElementTree.parse(path).getroot().iter():
        if node.tag == "template":
            yield f"plantilla {node.get('id')} (hereda: {node.get('inherit_id')})"
            yield from _view_items(node)
        elif node.tag == "record":
            yield f"registro {node.get('id')} ({node.get('model')})"
            for field in node.findall("field"):
                if field.get("name") == "arch":
                    yield from _view_items(field)
                else:
                    value = field.get("ref") or field.get("eval") or field.text
                    yield f"  {field.get('name')} = {_short(value)}"
        elif node.tag == "menuitem":
            yield f"menú {node.get('id')} → {node.get('action')}"
        elif node.tag == "function":
            yield f"llamada {node.get('model')}.{node.get('name')}"


def manifest_items(path):
    """Enumera archivos cargados y hooks: sin esa línea, Odoo no los usa."""
    data = ast.literal_eval(path.read_text(encoding="utf-8"))
    for name in data.get("data", []):
        yield f"carga {name}"
    for key in sorted(data):
        if key.endswith("_hook"):
            yield f"{key} = {data[key]}"


def csv_items(path):
    """Enumera cada permiso de acceso con sus cuatro marcas."""
    with path.open(encoding="utf-8", newline="") as source:
        yield from (", ".join(row) for row in csv.reader(source))


def file_items(path):
    """Elige el lector que corresponde a cada tipo de archivo."""
    if path.name == "__manifest__.py":
        return list(manifest_items(path))
    readers = {".py": python_items, ".xml": xml_items, ".csv": csv_items}
    return list(readers[path.suffix](path))


def code_inventory(root):
    """Devuelve el Markdown completo. El orden es fijo para comparar textos."""
    lines = [HEADER]
    for manifest in sorted(Path(root).glob("*/__manifest__.py")):
        module = manifest.parent
        lines.append(f"## {module.name}\n")
        for path in sorted(module.rglob("*")):
            if path.suffix not in {".py", ".xml", ".csv"} or not path.is_file():
                continue
            items = file_items(path)
            if items:
                name = path.relative_to(module).as_posix()
                lines += [f"### {name}\n", "```text", *items, "```\n"]
    return "\n".join(line.rstrip(" ") for line in lines).rstrip() + "\n"


def differences(saved, current):
    """Explica qué piezas desaparecen (-) o aparecen (+), con su archivo.

    Una línea modificada sale como retirada y añadida a la vez.
    """
    matcher = difflib.SequenceMatcher(
        None, _located(saved), _located(current), autojunk=False
    )
    for operation, start, end, new_start, new_end in matcher.get_opcodes():
        if operation == "equal":
            continue
        for place, item in matcher.a[start:end]:
            yield f"- {place}: {item}"
        for place, item in matcher.b[new_start:new_end]:
            yield f"+ {place}: {item}"


def _located(text):
    """Asocia cada pieza del inventario con su módulo y su archivo."""
    module = name = ""
    result = []
    inside = False
    for line in text.splitlines():
        if line.startswith("```"):
            inside = not inside
        elif inside:
            result.append((f"{module}/{name}", line.strip()))
        elif line.startswith("## "):
            module = line[3:]
        elif line.startswith("### "):
            name = line[4:]
    return result
