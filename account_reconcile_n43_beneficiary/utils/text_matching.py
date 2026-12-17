"""Coincidencia de texto legible (empieza por, contiene, termina en, exacto y regex) ejecutada en Python, sin SQL."""
# Copyright 2026 Camarbax
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

import re

# Tipos de coincidencia legibles que ofrece el formulario (valor interno, etiqueta visible).
MATCH_TYPES = [
    ("starts_with", "Starts with"),
    ("contains", "Contains"),
    ("ends_with", "Ends with"),
    ("exact", "Exactly equals"),
    ("regex", "Advanced Python regular expression"),
]


def matches(kind, pattern, value, case_sensitive=False, legacy=None):
    """Execute readable rules in Python in both versions, never as SQL regexes.

    Advanced expressions retain Python re.match semantics. Only an explicit
    migration snapshot can request the old 19.0 port's re.search/IGNORECASE.
    """
    # Valores vacíos se tratan como cadena vacía.
    value = value or ""
    pattern = pattern or ""
    if kind == "regex":
        # Opciones de la versión anterior (search, ignore_case).
        legacy = legacy or {}
        # Por defecto re.match (ancla al inicio); re.search solo si la regla antigua lo pedía.
        method = re.search if legacy.get("search") else re.match
        # Sin distinguir mayúsculas solo si la regla antigua lo pedía.
        flags = re.IGNORECASE if legacy.get("ignore_case") else 0
        return bool(method(pattern, value, flags))
    # Opciones de texto (no regex).
    legacy = legacy or {}
    # Comparación con casefold (como 'contains' de 19.0): más amplia que lower().
    if not case_sensitive and legacy.get("casefold"):
        value, pattern = value.casefold(), pattern.casefold()
        case_sensitive = True
    if not case_sensitive and legacy.get("lower"):
        value, pattern = value.lower(), pattern.lower()
        case_sensitive = not legacy.get("ignore_case")
    # El texto se escapa: se compara literalmente, nunca como regex.
    literal = re.escape(pattern)
    # Anclar al inicio.
    if kind in ("starts_with", "exact"):
        literal = r"\A" + literal
    # Anclar al final.
    if kind in ("ends_with", "exact"):
        literal += r"\Z"
    if kind not in {"starts_with", "contains", "ends_with", "exact"}:
        raise ValueError("Unknown text matching operation")
    # Mayúsculas según la opción de la regla.
    flags = 0 if case_sensitive else re.IGNORECASE
    # Si la regla simplificada era ASCII, la comparación de tildes también lo es.
    if legacy.get("ascii_case"):
        flags |= re.ASCII
    return bool(re.search(literal, value, flags))


def simple_prefix(pattern):
    """Recognize only provably literal, anchored prefix expressions.

    No general regex rewriting: whitespace classes, alternatives, end anchors,
    mixed case sensitivity and other constructs stay advanced.
    """
    pattern = pattern or ""
    # Detecta el modificador (?i) de la regex original.
    ignore_case = pattern.startswith("(?i)")
    if ignore_case:
        pattern = pattern[4:]
    # Ancla de inicio: \A o ^.
    if pattern.startswith(r"\A"):
        pattern = pattern[2:]
    elif pattern.startswith("^"):
        pattern = pattern[1:]
    else:
        return None
    # Un '.*' final no cambia el resultado de 'empieza por'.
    if pattern.endswith(".*"):
        pattern = pattern[:-2]
    result = []
    sensitivity = set()
    # Recorre el patrón carácter a carácter (solo se aceptan literales).
    while pattern:
        # Clase de caracteres [Xx] que solo sirve si es una letra con sus dos casos.
        if pattern.startswith("["):
            pair = pattern[:4]
            if (
                len(pair) != 4
                or pair[-1] != "]"
                or not pair[1:3].isascii()
                or not pair[1:3].isalpha()
                or pair[1] == pair[2]
                or pair[1].lower() != pair[2].lower()
            ):
                return None
            result.append(pair[1].upper())
            sensitivity.add(False)
            pattern = pattern[4:]
        # Escape: solo se aceptan \. \- \/ espacio _ (literales).
        elif pattern.startswith("\\"):
            if len(pattern) < 2 or pattern[1] not in ".-/ _":
                return None
            result.append(pattern[1])
            pattern = pattern[2:]
        # Cualquier metacarácter de regex: el patrón no es simple.
        elif pattern[0] in ".^$*+?{}[]()|\\":
            return None
        else:
            char = pattern[0]
            if not char.isascii():
                return None
            result.append(char)
            if char.isalpha():
                sensitivity.add(not ignore_case)
            pattern = pattern[1:]
    # Si no hay nada que comparar, o mezcla sensibles e insensibles, no es simple.
    if not result or len(sensitivity) > 1:
        return None
    return "".join(result), (sensitivity == {True}), not ignore_case
