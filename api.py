# ============================================================
# API BOOKWORLD
# ============================================================
import sqlite3
import secrets
from pathlib import Path
from fastapi import FastAPI, Header, HTTPException

# ============================================================
# CONFIGURATION
# ============================================================

BASE_DIR = Path(__file__).resolve().parent
FINAL_DB_PATH = BASE_DIR / "data" / "bookworld_final.db"

# Token fixe pour la démonstration locale
# En production, utiliser une gestion sécurisée des secrets.
API_TOKEN = "BookWorld-Demo-RNCP"

# Initialisation de l'application
app = FastAPI(title="BookWorld API")

# ============================================================
# CONNEXION A LA BASE DE DONNEES
# ============================================================

def get_db_connection():
    
    conn = sqlite3.connect(
        f"{FINAL_DB_PATH.as_uri()}?mode=ro",
        uri=True)

    conn.row_factory = sqlite3.Row

    return conn

# ============================================================
# ENDPOINT DE VERIFICATION
# ============================================================

@app.get("/health")
def health():
    return {"status": "ok"}

# ============================================================
# ENDPOINT DES VENTES AGREGEES PAR PAYS
# ============================================================

@app.get("/sales-by-country")
def get_sales_by_country(x_api_token: str | None = Header(default=None)):
 #signifie que FastAPI récupère la valeur de l'en-tête HTTP X-API-Token envoyé par le client.
 #Si aucun token n'est transmis, la valeur est None.
    if x_api_token is None or not secrets.compare_digest(
        x_api_token.encode("utf-8"),
        API_TOKEN.encode("utf-8")
    ):
        raise HTTPException(status_code=401,detail="Token API absent ou invalide.")

    conn = get_db_connection()

    try:
        query = """
        SELECT *
        FROM sales_by_country
        ORDER BY country_code;
        """

        rows = conn.execute(query).fetchall()

        results = [dict(row) for row in rows]

        return results

    finally:
        conn.close()