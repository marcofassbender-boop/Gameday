"""Prüft terms.js: Format, eindeutige ids, gültige Kategorien, Pflichtfelder.

    python3 tests/check_terms.py          # Fehler + Übersicht
    python3 tests/check_terms.py --strict # fehlende Quellen zählen als Fehler

Beendet sich mit Code 1, wenn etwas nicht stimmt.
"""
import json, pathlib, re, sys
from collections import Counter

ROOT = pathlib.Path(__file__).resolve().parent.parent
CATS = {
    "Seltenes Wort": "w", "Geschichte": "g", "Ereignis": "e", "Brauch": "b",
    "Vergessener Beruf": "p", "Fachbegriff": "f", "Erfindung": "x",
}
MAX_ERFINDUNG = 12
MIN_TERMS = 100   # darunter reicht es nicht für einen Abend mit Duell-Lockvögeln


def load():
    src = (ROOT / "terms.js").read_text(encoding="utf-8")
    m = re.search(r"window\.TERMS\s*=\s*(\[.*\])\s*;?\s*$", src, re.S)
    if not m:
        sys.exit("terms.js: 'window.TERMS = [ … ];' nicht gefunden")
    try:
        return json.loads(m.group(1))
    except json.JSONDecodeError as e:
        sys.exit(f"terms.js ist kein gültiges JSON-Array: {e}")


def main():
    strict = "--strict" in sys.argv
    terms = load()
    errors, warnings = [], []
    ids = Counter(t.get("id") for t in terms)
    for d, n in ids.items():
        if n > 1:
            errors.append(f"id '{d}' kommt {n}-mal vor")
    seen_q, seen_a = {}, {}
    for i, t in enumerate(terms, 1):
        tag = f"#{i} ({t.get('id', '?')})"
        for f in ("id", "cat", "q", "a"):
            if not str(t.get(f, "")).strip():
                errors.append(f"{tag}: Feld '{f}' fehlt oder ist leer")
        extra = set(t) - {"id", "cat", "q", "a", "src"}
        if extra:
            errors.append(f"{tag}: unbekannte Felder {sorted(extra)}")
        cat = t.get("cat")
        if cat not in CATS:
            errors.append(f"{tag}: unbekannte Kategorie '{cat}'")
        elif not re.fullmatch(CATS[cat] + r"\d+", str(t.get("id", ""))):
            errors.append(f"{tag}: id sollte '{CATS[cat]}<Zahl>' sein")
        q = re.sub(r"\W+", " ", str(t.get("q", "")).lower()).strip()
        if q in seen_q:
            errors.append(f"{tag}: gleiche Frage wie {seen_q[q]}")
        seen_q[q] = tag
        a = re.sub(r"\W+", " ", str(t.get("a", "")).lower()).strip()
        if a and a in seen_a:
            errors.append(f"{tag}: gleiche Antwort wie {seen_a[a]}")
        seen_a[a] = tag
        src = str(t.get("src", "")).strip()
        if src and not src.startswith("https://"):
            errors.append(f"{tag}: Quelle muss mit https:// beginnen")
        if not str(t.get("q", "")).strip().endswith("?"):
            warnings.append(f"{tag}: Frage endet nicht mit '?'")
        if not str(t.get("src", "")).strip():
            (errors if strict else warnings).append(f"{tag}: keine Quelle (src)")
        if len(str(t.get("a", ""))) > 260:
            warnings.append(f"{tag}: Antwort ist lang ({len(t['a'])} Zeichen) – noch vorlesbar?")

    if len(terms) < MIN_TERMS:
        errors.append(f"nur {len(terms)} Begriffe, mindestens {MIN_TERMS} nötig")
    cats = Counter(t.get("cat") for t in terms)
    if cats.get("Erfindung", 0) > MAX_ERFINDUNG:
        warnings.append(f"{cats['Erfindung']} Erfindungen – geplant sind höchstens {MAX_ERFINDUNG}")

    print(f"{len(terms)} Begriffe (Ziel: 500)")
    for c in CATS:
        print(f"  {c:<18} {cats.get(c, 0):>4}")
    for w in warnings:
        print("Hinweis:", w)
    for e in errors:
        print("FEHLER:", e)
    sys.exit(1 if errors else 0)


if __name__ == "__main__":
    main()
