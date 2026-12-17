import os
from dotenv import load_dotenv
from pymongo import ASCENDING, DESCENDING, GEOSPHERE, MongoClient

load_dotenv()

MONGO_URI = os.getenv("MONGO_URI", "mongodb://localhost:27017")
DB_NAME = os.getenv("MONGO_DB", "p33_immobilier")

client = MongoClient(MONGO_URI)
db = client[DB_NAME]
annonces = db["annonces"]

# 1. Index géospatial obligatoire pour les requêtes $geoNear, $geoWithin, $near
annonces.create_index([("localisation", GEOSPHERE)], name="idx_localisation_2dsphere")

# 2. Index composé pour filtrer par quartier et trier/filtrer par prix
annonces.create_index(
    [("quartier", ASCENDING), ("prix", ASCENDING)],
    name="idx_quartier_prix"
)

# 3. Index sur la superficie et le statut pour accélérer les recherches combinées
annonces.create_index(
    [("statut", ASCENDING), ("superficie_m2", DESCENDING)],
    name="idx_statut_superficie"
)

print("Index créés avec succès :", list(annonces.list_indexes()))