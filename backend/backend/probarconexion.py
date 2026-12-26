import os
from pathlib import Path

import psycopg2
from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parent.parent / ".env")

try:
    conn = psycopg2.connect(
        dbname=os.getenv("DB_NAME", "terrax_db"),
        user=os.getenv("DB_USER", "postgres"),
        password=os.getenv("DB_PASSWORD"),
        host=os.getenv("DB_HOST", "localhost"),
        port=os.getenv("DB_PORT", "5432")
    )
    print("Conexión exitosa")
    conn.close()
except Exception as e:
    print("Error en la conexión:", e)