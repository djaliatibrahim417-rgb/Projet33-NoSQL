import os
import random
from datetime import datetime, timedelta, timezone
from dotenv import load_dotenv
from pymongo import MongoClient

load_dotenv()

MONGO_URI = os.getenv("MONGO_URI", "mongodb://localhost:27017")
DB_NAME = os.getenv("MONGO_DB", "p33_immobilier")

client = MongoClient(MONGO_URI)
db = client[DB_NAME]
annonces = db["annonces"]

QUARTIERS = {
    "Centre-Ville": (-6.9063, 32.8811),
    "Hay Al Qods": (-6.9150, 32.8885),
    "Riad Salam": (-6.8965, 32.8740),
    "Boulvard Mohammed V": (-6.9010, 32.8850),
    "Hay El Farah": (-6.9220, 32.8760),
}

TYPES_BIEN = ["appartement", "maison", "villa", "studio", "bureau"]
EQUIPEMENTS_POOL = [
    "parking",
    "ascenseur",
    "balcon",
    "terrasse",
    "climatisation",
    "garage",
    "cuisine_equipee",
    "securite_24h",
]
AGENCES = [
    ("Atlas Habitat", "contact@atlashabitat.example"),
    ("ImmoHorizon", "info@immohorizon.example"),
    ("Khouribga Immo", "agence@khouribga-immo.example"),
]


def generer_annonce(index: int) -> dict:
    quartier, (base_lng, base_lat) = random.choice(list(QUARTIERS.items()))
    type_bien = random.choice(TYPES_BIEN)
    transaction = random.choices(["vente", "location"], weights=[0.75, 0.25])[0]

    # Léger décalage géographique (~0 à 800 m) pour éviter la superposition exacte
    lng = round(base_lng + random.uniform(-0.008, 0.008), 6)
    lat = round(base_lat + random.uniform(-0.008, 0.008), 6)

    if type_bien == "studio":
        superficie = random.randint(30, 55)
        pieces = 1
        chambres = 1
    elif type_bien == "appartement":
        superficie = random.randint(55, 160)
        pieces = random.randint(2, 5)
        chambres = max(1, pieces - 1)
    elif type_bien == "villa":
        superficie = random.randint(200, 550)
        pieces = random.randint(5, 9)
        chambres = random.randint(3, 6)
    elif type_bien == "maison":
        superficie = random.randint(100, 280)
        pieces = random.randint(3, 6)
        chambres = random.randint(2, 4)
    else:  # bureau
        superficie = random.randint(40, 220)
        pieces = random.randint(2, 7)
        chambres = 0

    if transaction == "vente":
        prix_unitaire = random.randint(7500, 16000)
        prix = round(superficie * prix_unitaire, -3)
    else:
        prix_unitaire = random.randint(45, 110)
        prix = round(superficie * prix_unitaire, -2)

    prix_m2 = round(prix / superficie, 2)
    nb_equip = random.randint(1, 5)
    equipements = random.sample(EQUIPEMENTS_POOL, nb_equip)
    agence_nom, agence_email = random.choice(AGENCES)
    jours_ecoules = random.randint(0, 60)

    caracteristiques = {
        "pieces": pieces,
        "chambres": chambres,
        "salles_de_bain": random.randint(1, 3),
        "etage": 0 if type_bien in ["villa", "maison"] else random.randint(1, 8),
        "meuble": random.choice([True, False]),
        "etat": random.choice(["neuf", "bon_etat", "a_renover"]),
    }

    if type_bien == "villa":
        caracteristiques["jardin_m2"] = random.randint(50, 250)

    return {
        "reference": f"IMMO-{1000 + index}",
        "titre": f"{type_bien.capitalize()} de {superficie} m² à {quartier}",
        "type_bien": type_bien,
        "transaction": transaction,
        "prix": prix,
        "superficie_m2": superficie,
        "prix_m2": prix_m2,
        "quartier": quartier,
        "ville": "Khouribga",
        "localisation": {
            "type": "Point",
            "coordinates": [lng, lat],
        },
        "caracteristiques": caracteristiques,
        "equipements": equipements,
        "agence": {
            "nom": agence_nom,
            "contact": agence_email,
        },
        "statut": random.choices(["disponible", "reserve", "vendu"], weights=[0.8, 0.12, 0.08])[0],
        "date_publication": datetime.now(timezone.utc) - timedelta(days=jours_ecoules),
    }


def main(nb_annonces: int = 100):
    annonces.delete_many({})
    docs = [generer_annonce(i) for i in range(1, nb_annonces + 1)]
    result = annonces.insert_many(docs)
    print(f"{len(result.inserted_ids)} annonces insérées dans '{DB_NAME}.annonces'.")


if __name__ == "__main__":
    main()