"""Export des uplinks en CSV ou JSON.

CSV au séparateur « ; » avec BOM UTF-8 : il s'ouvre tel quel, accents compris,
dans un Excel français.
"""

import csv
import io
import json

UTF8_BOM = "\ufeff"  # signale à Excel un fichier UTF-8
FORMULA_PREFIXES = ("=", "+", "-", "@")  # début de formule pour un tableur


def build_records(rows: list) -> list[dict]:
    """Lignes de la base → enregistrements (sans ``id``, avec ``decoded_payload`` en objet)."""
    records = []
    for row in rows:
        # .keys() est nécessaire : parcourir un sqlite3.Row donne ses valeurs.
        columns = [key for key in row.keys() if key not in ("id", "decoded_json")]  # noqa: SIM118
        record = {column: row[column] for column in columns}
        record["decoded_payload"] = json.loads(row["decoded_json"]) if row["decoded_json"] else None
        records.append(record)
    return records


def to_json(records: list[dict], start: str, end: str) -> str:
    document = {"start": start, "end": end, "uplinks": records}
    return json.dumps(document, ensure_ascii=False, indent=2)


def to_csv(records: list[dict]) -> str:
    """Colonnes : métadonnées, puis une par grandeur du decoded_payload."""
    if not records:
        return UTF8_BOM
    metadata_columns = [key for key in records[0] if key != "decoded_payload"]
    measure_columns = sorted(
        {key for record in records for key in (record["decoded_payload"] or {})}
    )

    buffer = io.StringIO()
    writer = csv.writer(buffer, delimiter=";")
    writer.writerow(metadata_columns + measure_columns)
    for record in records:
        decoded = record["decoded_payload"] or {}
        cells = [record[column] for column in metadata_columns]
        cells += [decoded.get(column) for column in measure_columns]
        writer.writerow([safe_cell(cell) for cell in cells])
    return UTF8_BOM + buffer.getvalue()


def safe_cell(value: object) -> object:
    """Valeur de cellule CSV, protégée contre l'injection de formule.

    Un texte commençant par ``= + - @`` serait exécuté par le tableur :
    une apostrophe devant le garde en texte.
    """
    if value is None:
        return ""
    if isinstance(value, str) and value.startswith(FORMULA_PREFIXES):
        return "'" + value
    if isinstance(value, (dict, list)):
        return json.dumps(value, ensure_ascii=False)
    return value
