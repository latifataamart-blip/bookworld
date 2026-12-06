# ==========================================
# BOOKWORLD - PIPELINE ETL
# ==========================================

# Importations
import sqlite3
import math
from pathlib import Path

import pandas as pd
import requests
from bs4 import BeautifulSoup
# ==========================================
# CONFIGURATION
# ==========================================

BASE_DIR = Path(__file__).resolve().parent

DATA_DIR = BASE_DIR / "data"

SALES_PATH = DATA_DIR / "sales_raw.csv"

REFERENCE_DB_PATH = DATA_DIR / "bookworld_reference.db"

BOOKS_URL = "https://books.toscrape.com/"

API_URL = "https://api.frankfurter.dev/v1/latest"

FINAL_DB_PATH = DATA_DIR / "bookworld_final.db"

SCHEMA_PATH = BASE_DIR / "schema_final.sql"

# ==========================================
# 1. EXTRACTION DES DONNEES
# ==========================================


def extract_sales(file_path):
    try:
        df = pd.read_csv(file_path)
        return df

    except FileNotFoundError:
        print(f"Erreur : fichier introuvable - {file_path}")
        raise


# Extraction des données de référence SQLite
def extract_reference(db_path):

    conn = None

    try:
        if not Path(db_path).is_file():
            raise FileNotFoundError(db_path)

        conn = sqlite3.connect(db_path)

        # Extraction des pays actifs
        active_countries = pd.read_sql_query(
            """
            SELECT country_code, country_name
            FROM countries
            WHERE is_active = 1;
            """,
            conn)

        # Extraction de tous les pays
        countries = pd.read_sql_query(
            """
            SELECT country_code, country_name
            FROM countries;
            """,
            conn)

        return countries, active_countries

    except Exception as e:
        print(f"Erreur d'extraction SQLite : {e}")
        raise

    finally:
        if conn is not None:
            conn.close()


def extract_books(url):

    try:
        # Envoyer une requête HTTP
        response = requests.get(url, timeout=30)

        # Vérifier le succès de la requête
        response.raise_for_status()

        # Corriger l'encodage
        response.encoding = "utf-8"

        # Analyser le contenu HTML
        soup = BeautifulSoup(response.text, "html.parser")

        # Identifier les livres
        books = soup.find_all("article", class_="product_pod")

        # Vérifier la présence de livres
        if not books: #permet donc de détecter une liste vide.
            raise ValueError("Aucun livre trouvé sur la page.")

        books_data = []

        # Extraction du titre et du prix de chaque livre
        for book in books:

            book_title = book.h3.a["title"]

            book_price_raw = book.find(
                "p", class_="price_color").get_text(strip=True)

            book_price_clean = book_price_raw.replace("£", "")

            book_price_gbp = float(book_price_clean)

            book_data = {
                "book_name": book_title,
                "price_gbp": book_price_gbp}

            books_data.append(book_data)

        df = pd.DataFrame(books_data)

        return df

    except Exception as e:
        print(f"Erreur de web scraping : {e}")
        raise


def extract_exchange_rate(api_url, base="GBP", target="EUR"):

    try:
        # Définir les paramètres
        params = {
            "base": base,
            "symbols": target}

        # Envoyer la requête HTTP
        response = requests.get(
            api_url,
            params=params,
            timeout=30)

        response.raise_for_status()

        # Convertir la réponse JSON
        exchange_data = response.json()

        # Extraire les informations
        base_currency = exchange_data["base"]
        exchange_date = exchange_data["date"]
        exchange_rate = exchange_data["rates"][target]
        amount = exchange_data["amount"]

        # Vérifier la devise de départ
        if base_currency != base:
            raise ValueError("Devise de départ incorrecte.")

        # Vérifier le montant de référence
        if amount != 1.0:
            raise ValueError("Montant de référence incorrect.")

        # Vérifier le taux de change
        if not math.isfinite(exchange_rate) or exchange_rate <= 0:
            raise ValueError("Taux de change invalide.")
#La méthode math.isfinite() vérifie qu'un nombre n'est ni infini ni NaN.

        # Construire le dictionnaire des données de change
        exchange_record = {
            "base_currency": base_currency,
            "target_currency": target,
            "exchange_rate": exchange_rate,
            "exchange_date": exchange_date }

        # Créer le DataFrame
        df = pd.DataFrame([exchange_record])

        # Convertir la date
        df["exchange_date"] = pd.to_datetime(
            df["exchange_date"],
            format="%Y-%m-%d")

        # Vérifier les valeurs manquantes
        if df.isna().any().any():
            raise ValueError("Données de change manquantes.")

        return df
#Contrairement à .all(), qui vérifie que toutes les conditions sont vraies, .any() vérifie qu'au moins une condition est vraie.

    except requests.exceptions.RequestException as e:
        print(f"Erreur API Frankfurter : {e}")
        raise


# ==========================================
# PHASE 2 : TRANSFORMATION DES DONNEES
# ==========================================

# Nettoyage et validation des données de ventes. la fonction prend en entrée un DataFrame et retourne un nouveau DataFrame nettoyé.
def clean_sales(df):
    df_clean = df.copy()

    # Vérifier que le DataFrame n'est pas vide
    if df_clean.empty:
        raise ValueError("Le fichier de ventes est vide.")

    # Conversion des dates
    df_clean["order_date"] = pd.to_datetime(
        df_clean["order_date"],
        format="%Y-%m-%d",
        errors="coerce")

    # Suppression des espaces inutiles
    columns_to_strip = [
        "order_id",
        "book_id",
        "country_code",
        "channel_code",
        "book_name"]

    for column in columns_to_strip:
        df_clean[column] = df_clean[column].str.strip()

   # Normalisation des codes
    df_clean["country_code"] = df_clean["country_code"].str.upper()
    df_clean["channel_code"] = df_clean["channel_code"].str.upper()

    # Contrôle des valeurs manquantes
    if df_clean.isna().any().any():
        raise ValueError("Valeurs manquantes ou dates invalides.")

    # Contrôle des identifiants de commandes
    if df_clean["order_id"].duplicated().any():
        raise ValueError("Identifiants de commandes dupliqués.")

    # Contrôle des quantités
    if (df_clean["quantity"] <= 0).any():
        raise ValueError("Quantités négatives ou nulles.")

    if (df_clean["quantity"] % 1 != 0).any():
        raise ValueError("Quantités non entières.")

    # Contrôle des taux de remise
    if not df_clean["discount_rate"].between(0, 1).all():
        raise ValueError("Taux de remise invalides.")

    # Contrôle des chaînes de caractères vides
    for column in columns_to_strip:
        if (df_clean[column] == "").any():
            raise ValueError(f"Valeurs vides dans {column}.")

    return df_clean


# Suppression des données personnelles (RGPD)def remove_personal_data(df):
def remove_personal_data(df):
    personal_columns = [
        "customer_first_name",
        "customer_last_name"]
    df_rgpd = df.drop(columns=personal_columns)

    return df_rgpd


# Préparation du référentiel pays et ajout des Pays-Bas si nécessairedef prepare_countries(df_countries, df_sales):
def prepare_countries(df_countries, df_sales):

    # Sélectionner les colonnes utiles
    df_clean = df_countries[
        ["country_code", "country_name"]].copy()

    # Identifier les pays absents du référentiel
    sales_countries = set(df_sales["country_code"])
    reference_countries = set(df_clean["country_code"])

    missing_countries = sales_countries - reference_countries

    # Ajouter les Pays-Bas si nécessaire
    if "NL" in missing_countries:
        missing_country_data = pd.DataFrame([
            {
                "country_code": "NL",
                "country_name": "Netherlands"
            }])

        df_clean = pd.concat(
            [df_clean, missing_country_data],
            ignore_index=True)

    # Vérifier les doublons
    if df_clean["country_code"].duplicated().any():
        raise ValueError("Codes pays dupliqués.")

    # Vérifier les valeurs manquantes
    if df_clean.isna().any().any():
        raise ValueError("Valeurs manquantes dans le référentiel pays.")

    # Vérifier la couverture finale
    remaining_missing = (
        sales_countries - set(df_clean["country_code"]))

    if remaining_missing:
        raise ValueError(
            f"Pays non référencés : {remaining_missing}")

    return df_clean


# Enrichissement des ventes avec les prix et les noms des pays
def enrich_sales(df_sales, df_books, df_countries):

    # Jointure avec le catalogue
    df_enriched = df_sales.merge(
        df_books,
        on="book_name",
        how="left",
        validate="many_to_one")

    # Jointure avec le référentiel pays
    df_enriched = df_enriched.merge(
        df_countries,
        on="country_code",
        how="left",
        validate="many_to_one") #Plusieurs commandes peuvent concerner le même livre, mais chaque livre doit correspondre à une seule ligne du catalogue.

    # Vérification des prix
    if df_enriched["price_gbp"].isna().any():
        raise ValueError("Prix unitaires manquants.")

    if (df_enriched["price_gbp"] <= 0).any():
        raise ValueError("Prix unitaires invalides.")

    # Vérification des noms de pays
    if df_enriched["country_name"].isna().any():
        raise ValueError("Noms de pays manquants.")

    return df_enriched


# Calcul du chiffre d'affaires en GBP et en EUR
def calculate_revenue(df_sales, df_exchange_rate):

    df_revenue = df_sales.copy()

    exchange_rate = df_exchange_rate.loc[0, "exchange_rate"]

    # Calcul du chiffre d'affaires en GBP
    df_revenue["revenue_gbp"] = (
        df_revenue["quantity"]
        * df_revenue["price_gbp"]
        * (1 - df_revenue["discount_rate"]))

    # Conversion en EUR
    df_revenue["revenue_eur"] = (
        df_revenue["revenue_gbp"] * exchange_rate)

    return df_revenue

# Agrégation des ventes par pays
def aggregate_sales_by_country(df_sales):

    df_aggregated = df_sales.groupby(
        ["country_code", "country_name"],
        as_index=False).agg(
        total_orders=("order_id", "nunique"),
        total_quantity=("quantity", "sum"),
        total_revenue_gbp=("revenue_gbp", "sum"),
        total_revenue_eur=("revenue_eur", "sum"))

    return df_aggregated


# ==========================================
# 3. CHARGEMENT DES DONNEES
# ==========================================

# Chargement des données dans la base SQLite finale
def load_data(
    df_countries,
    df_exchange_rate,
    df_sales_by_country,
    db_path,
    schema_path):

    conn = None

    try:
        # Création de la base finale
        schema_sql = Path(schema_path).read_text(encoding="utf-8")

        conn = sqlite3.connect(db_path)
        conn.execute("PRAGMA foreign_keys = ON;")
        conn.executescript(schema_sql)

        # Remplacement des anciennes données
        conn.execute("BEGIN;")
        conn.execute("DELETE FROM sales_by_country;")
        conn.execute("DELETE FROM exchange_rates;")
        conn.execute("DELETE FROM countries;")

        # Insertion des pays
        countries_data = list(
            df_countries.itertuples(index=False, name=None))

        conn.executemany(
            """
            INSERT INTO countries (country_code, country_name)
            VALUES (?, ?);
            """,
            countries_data)

        # Insertion du taux de change
        exchange_rate_data = (
            df_exchange_rate.loc[0, "base_currency"],
            df_exchange_rate.loc[0, "target_currency"],
            df_exchange_rate.loc[0, "exchange_date"].strftime("%Y-%m-%d"),
            float(df_exchange_rate.loc[0, "exchange_rate"]))

        cursor = conn.execute(
            """
            INSERT INTO exchange_rates (
                base_currency,
                target_currency,
                exchange_date,
                exchange_rate
            )
            VALUES (?, ?, ?, ?);
            """,
            exchange_rate_data)

        # Insertion des ventes agrégées
        df_sales_final = df_sales_by_country.copy()
        df_sales_final["exchange_rate_id"] = cursor.lastrowid

        sales_data = list(
            df_sales_final.itertuples(index=False, name=None))
        conn.executemany(
            """
            INSERT INTO sales_by_country (
                country_code,
                country_name,
                total_orders,
                total_quantity,
                total_revenue_gbp,
                total_revenue_eur,
                exchange_rate_id
            )
            VALUES (?, ?, ?, ?, ?, ?, ?);
            """,
            sales_data )
        conn.commit()

    except Exception as e:
        if conn is not None:
            conn.rollback()

        print(f"Erreur de chargement : {e}")
        raise

    finally:
        if conn is not None:
            conn.close()
        print("Connexion SQLite fermée.")

# ==========================================
# 4. ORCHESTRATION DU PIPELINE
# ==========================================

def main():

    print("Démarrage du pipeline BookWorld")

    # 1. Extraction des données
    df_sales = extract_sales(SALES_PATH)

    df_countries, df_active_countries = extract_reference (REFERENCE_DB_PATH)

    df_books = extract_books(BOOKS_URL)

    df_exchange_rate = extract_exchange_rate(API_URL)

    print("Extraction terminée.")
    print("Nombre de pays actifs :", len(df_active_countries))

    # 2. Transformation des données
    df_sales_clean = clean_sales(df_sales)

    df_sales_rgpd = remove_personal_data(df_sales_clean)

    df_countries_clean = prepare_countries(
        df_countries,
        df_sales_rgpd
    )

    df_sales_enriched = enrich_sales(
        df_sales_rgpd,
        df_books,
        df_countries_clean
    )

    df_sales_revenue = calculate_revenue(
        df_sales_enriched,
        df_exchange_rate
    )

    df_sales_by_country = aggregate_sales_by_country(df_sales_revenue)
    print("Transformation terminée.")

    # 3. Chargement des données
    load_data(
        df_countries_clean,
        df_exchange_rate,
        df_sales_by_country,
        FINAL_DB_PATH,
        SCHEMA_PATH
    )

    print("Chargement terminé.")

    # Affichage du résultat final
    print(df_sales_by_country.to_string(index=False))

if __name__ == "__main__":
    main()
