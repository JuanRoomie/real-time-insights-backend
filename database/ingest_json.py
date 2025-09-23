#!/usr/bin/env python3
import os
import json
from pathlib import Path
import psycopg2
from psycopg2.extras import Json

# === Config ===
DB_URL = os.getenv("DATABASE_URL", "postgresql://roomie:roomie@192.168.1.72:5432/lossprev")
JSON_DIR = Path("/home/roomie-ws3/Documents/retail-ai-agent/backend/database/jsons/hermanos_garnica")

def main():
    if not JSON_DIR.exists():
        print(f"❌ Carpeta no existe: {JSON_DIR}")
        return

    # Conexión con autocommit para no perder inserts si algo falla después
    conn = psycopg2.connect(DB_URL)
    conn.autocommit = True
    cur = conn.cursor()

    inserted = 0
    skipped  = 0
    errors   = 0

    # Solo archivos .json, ordenados por nombre
    files = sorted([p for p in JSON_DIR.glob("*.json") if p.is_file()])

    if not files:
        print(f"⚠️  No se encontraron .json en {JSON_DIR}")
        cur.close(); conn.close(); return

    for fpath in files:
        fname = fpath.name
        try:
            # Ignorar archivos vacíos
            if fpath.stat().st_size == 0:
                print(f"⚠️  {fname} vacío, saltando")
                skipped += 1
                continue

            # Cargar JSON
            with fpath.open("r", encoding="utf-8") as f:
                data = json.load(f)

            # Insertar (cada insert se autocommitea)
            cur.execute(
                """
                INSERT INTO retail.raw_event (source, payload)
                VALUES (%s, %s)
                RETURNING id;
                """,
                ("batch-script", Json(data)),
            )
            row = cur.fetchone()
            if row:
                print(f"✅ Insertado {fname} con id={row[0]}")
                inserted += 1
            else:
                print(f"⚠️  {fname} no devolvió id (posible DO NOTHING o regla)")
                skipped += 1

        except json.JSONDecodeError as e:
            print(f"❌ JSON inválido {fname}: {e}")
            errors += 1
        except Exception as e:
            print(f"❌ Error insertando {fname}: {e}")
            errors += 1

    cur.close()
    conn.close()
    print(f"\nResumen: ✅ {inserted}  ⚠️ {skipped}  ❌ {errors}")

if __name__ == "__main__":
    main()
