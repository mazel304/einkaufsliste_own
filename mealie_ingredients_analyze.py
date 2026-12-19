#!/usr/bin/env python3
"""Parse missing Mealie recipe ingredients and save them (Mealie 3.33 API)."""
import argparse
import os
import sys
import time
import requests

# --- KONFIGURATION: URL und Token wie im alten Skript direkt hier eintragen ---
MEALIE_URL = "http://192.168.178.201:9000"  # ohne Schraegstrich am Ende
API_TOKEN = "HIER_DEIN_MEALIE_TOKEN_EINFUEGEN"
# -----------------------------------------------------------------------------


def api_call(session, method, url, **kwargs):
    response = session.request(method, url, timeout=(10, 90), **kwargs)
    response.raise_for_status()
    return response


def parsed_rows(payload):
    if isinstance(payload, list):
        return payload
    if isinstance(payload, dict):
        for key in ("ingredients", "items", "results"):
            if isinstance(payload.get(key), list):
                return payload[key]
    raise ValueError(f"Unerwartete Parser-Antwort: {str(payload)[:500]}")


def ensure_food_id(session, base, food):
    """Resolve parser-created food objects to a persisted Mealie food ID."""
    if not isinstance(food, dict):
        return food
    if food.get("id"):
        return food
    name = str(food.get("name") or "").strip()
    if not name:
        return None
    # Reuse an existing group food by exact case-insensitive name.
    response = api_call(session, "GET", f"{base}/api/foods", params={"search": name, "perPage": 100})
    data = response.json()
    matches = data.get("items", []) if isinstance(data, dict) else data if isinstance(data, list) else []
    for candidate in matches:
        if str(candidate.get("name", "")).casefold() == name.casefold() and candidate.get("id"):
            food["id"] = candidate["id"]
            return food
    # Mealie recipe ingredient relations require an existing food ID.
    created = api_call(session, "POST", f"{base}/api/foods", json={"name": name}).json()
    food["id"] = created.get("id")
    if not food.get("id"):
        raise ValueError(f"Mealie hat für Food '{name}' keine ID zurückgegeben: {created}")
    return food


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dry-run", action="store_true", help="nur analysieren, nicht speichern")
    parser.add_argument("--delay", type=float, default=0.4, help="Pause zwischen Rezepten")
    parser.add_argument("--limit", type=int, default=0, help="maximale Rezeptanzahl; 0 = alle")
    parser.add_argument("--debug-payload", action="store_true", help="zeigt Parser-Antwort und Zutaten-Payload")
    args = parser.parse_args()
    # Umgebungsvariablen sind optional; die Werte oben reichen normalerweise.
    base = os.environ.get("MEALIE_URL", MEALIE_URL).rstrip("/")
    token = os.environ.get("MEALIE_TOKEN", API_TOKEN)
    if not base or token.startswith("HIER_"):
        print("Bitte oben im Skript MEALIE_URL und API_TOKEN eintragen.", file=sys.stderr)
        return 2

    session = requests.Session()
    session.headers.update({"Authorization": f"Bearer {token}", "Accept": "application/json"})
    slugs, page = [], 1
    while True:
        data = api_call(session, "GET", f"{base}/api/recipes", params={"page": page, "perPage": 100}).json()
        batch = data.get("items", [])
        if not batch:
            break
        slugs.extend(item["slug"] for item in batch if item.get("slug"))
        if args.limit and len(slugs) >= args.limit:
            slugs = slugs[:args.limit]
            break
        page += 1

    print(f"{len(slugs)} Rezepte gefunden" + (" (TESTLAUF)" if args.dry_run else ""))
    saved = skipped = errors = 0
    for slug in slugs:
        try:
            recipe = api_call(session, "GET", f"{base}/api/recipes/{slug}").json()
            ingredients = recipe.get("recipeIngredient") or []
            indexes = [i for i, ing in enumerate(ingredients)
                       if isinstance(ing, dict) and not ing.get("food")
                       and (ing.get("originalText") or ing.get("note"))]
            if not indexes:
                skipped += 1
                continue
            name = recipe.get("name", slug)
            print(f"[ANALYSIERE] '{name}' ({len(indexes)} ungeparst)")
            raw = [ingredients[i].get("originalText") or ingredients[i].get("note") for i in indexes]
            parser_url = f"{base}/api/parser/ingredients"
            # Mealie's NLP backend can raise a server-side ValueError on certain
            # ingredient text. Retry those rows with its regex-based parser.
            try:
                response = api_call(session, "POST", parser_url,
                                    json={"parser": "nlp", "ingredients": raw})
                parser_used = "nlp"
            except requests.HTTPError as nlp_error:
                if nlp_error.response is None or nlp_error.response.status_code < 500:
                    raise
                print("  [HINWEIS] NLP-Parser scheiterte (HTTP 500), versuche brute...")
                response = api_call(session, "POST", parser_url,
                                    json={"parser": "brute", "ingredients": raw})
                parser_used = "brute"
            print(f"  [PARSER] {parser_used}")
            rows = parsed_rows(response.json())
            if args.debug_payload:
                import json
                print("  [DEBUG PARSER] " + json.dumps(response.json(), ensure_ascii=False, default=str)[:8000])
            if len(rows) != len(indexes):
                raise ValueError(f"Parser lieferte {len(rows)} Ergebnisse für {len(indexes)} Zutaten")
            updated = [dict(ing) for ing in ingredients]
            for idx, row in zip(indexes, rows):
                detail = row.get("ingredient", row) if isinstance(row, dict) else {}
                for key in ("quantity", "unit", "food", "note", "display", "title", "substitutions"):
                    if key in detail:
                        updated[idx][key] = detail[key]
                if not updated[idx].get("originalText"):
                    updated[idx]["originalText"] = detail.get("originalText") or raw[indexes.index(idx)]
                if not updated[idx].get("food"):
                    print(f"  [HINWEIS] Nicht erkannt: {raw[indexes.index(idx)]!r}")
            if args.debug_payload:
                import json
                print("  [DEBUG ZUTATEN] " + json.dumps(updated, ensure_ascii=False, default=str)[:12000])
            if args.dry_run:
                print("  [TESTLAUF] Würde Änderungen speichern")
            else:
                # PATCH's partial recipe schema needs the parent recipe name and
                # Mealie's serializer expects the complete writable recipe body.
                # Start with GET's full payload, then replace only ingredients.
                # GET/parser objects contain many read-only fields (timestamps,
                # aliases, household counts, display projections). Strip those
                # before sending; v3.33's ingredient model may raise ValueError
                # while converting those expanded objects back into DB models.
                clean_ingredients = []
                for ing in updated:
                    clean = {k: ing.get(k) for k in
                             ("quantity", "note", "display", "title", "originalText", "referenceId", "substitutions")
                             if k in ing}
                    unit = ing.get("unit")
                    if isinstance(unit, dict):
                        clean["unit"] = {k: unit[k] for k in ("id", "name", "pluralName", "description", "extras") if k in unit}
                    else:
                        clean["unit"] = unit
                    food = ing.get("food")
                    if isinstance(food, dict):
                        resolved_food = ensure_food_id(session, base, dict(food))
                        clean["food"] = {k: resolved_food[k] for k in ("id", "name", "pluralName", "description", "extras") if k in resolved_food}
                    else:
                        clean["food"] = food
                    clean_ingredients.append(clean)
                patch_body = dict(recipe)
                patch_body["recipeIngredient"] = clean_ingredients
                try:
                    api_call(session, "PATCH", f"{base}/api/recipes/{slug}", json=patch_body)
                except requests.HTTPError as save_error:
                    # Do not let a save failure look like a parser failure.
                    raise RuntimeError(f"Speichern (PATCH) fehlgeschlagen: {save_error.response.text[:1000] if save_error.response is not None else save_error}") from save_error
                print("  [GESPEICHERT]")
                saved += 1
        except requests.HTTPError as exc:
            errors += 1
            body = exc.response.text[:1000] if exc.response is not None else str(exc)
            code = exc.response.status_code if exc.response is not None else "?"
            print(f"  [FEHLER] HTTP {code}: {body}")
        except RuntimeError as exc:
            errors += 1
            print(f"  [FEHLER] {exc}")
        except (requests.RequestException, ValueError, KeyError, TypeError) as exc:
            errors += 1
            print(f"  [FEHLER] {type(exc).__name__}: {exc}")
        if args.delay:
            time.sleep(args.delay)
    print(f"Fertig. gespeichert={saved}, übersprungen={skipped}, fehler={errors}")
    return 1 if errors else 0


if __name__ == "__main__":
    raise SystemExit(main())
