import os
from typing import Any, Dict, List, Optional
from dotenv import load_dotenv
from pymongo import MongoClient
from bson import ObjectId
load_dotenv()

MONGO_URI = os.getenv("MONGO_URI", "mongodb://localhost:27017")
MONGO_DB = os.getenv("MONGO_DB", "p33_immobilier")

client = MongoClient(MONGO_URI)
db = client[MONGO_DB]
annonces = db["annonces"]


# Requête 1 : Recherche dans un rayon géographique avec calcul de distance ($geoNear)
def rechercher_dans_rayon(
    longitude: float,
    latitude: float,
    rayon_metres: int = 1500,
    transaction: Optional[str] = None,
) -> List[Dict[str, Any]]:
    query_filter: Dict[str, Any] = {"statut": "disponible"}
    if transaction:
        query_filter["transaction"] = transaction

    pipeline = [
        {
            "$geoNear": {
                "near": {"type": "Point", "coordinates": [longitude, latitude]},
                "distanceField": "distance_metres",
                "maxDistance": rayon_metres,
                "spherical": True,
                "query": query_filter,
            }
        },
        {
            "$project": {
                "reference": 1,
                "titre": 1,
                "type_bien": 1,
                "transaction": 1,
                "prix": 1,
                "superficie_m2": 1,
                "quartier": 1,
                "equipements": 1,
                "localisation": 1,
                "distance_metres": {"$round": ["$distance_metres", 1]},
            }
        },
    ]
    resultats = list(annonces.aggregate(pipeline))
    for doc in resultats:
     doc["_id"] = str(doc["_id"])
    return resultats

# Requête 2 : Recherche combinée (rayon + budget + superficie + équipements obligatoires)
def recherche_multicritere_geospatiale(
    longitude: float,
    latitude: float,
    rayon_metres: int = 2000,
    prix_max: Optional[float] = None,
    superficie_min: Optional[float] = None,
    equipements_requis: Optional[List[str]] = None,
) -> List[Dict[str, Any]]:
    filtre_interne: Dict[str, Any] = {"statut": "disponible"}

    if prix_max is not None:
        filtre_interne["prix"] = {"$lte": prix_max}
    if superficie_min is not None:
        filtre_interne["superficie_m2"] = {"$gte": superficie_min}
    if equipements_requis:
        # $all exige que le tableau "equipements" contienne tous les éléments demandés
        filtre_interne["equipements"] = {"$all": equipements_requis}

    pipeline = [
        {
            "$geoNear": {
                "near": {"type": "Point", "coordinates": [longitude, latitude]},
                "distanceField": "distance_metres",
                "maxDistance": rayon_metres,
                "spherical": True,
                "query": filtre_interne,
            }
        },
        {
            "$project": {
                "reference": 1,
                "titre": 1,
                "type_bien": 1,
                "prix": 1,
                "superficie_m2": 1,
                "quartier": 1,
                "equipements": 1,
                "localisation": 1,
                "distance_metres": {"$round": ["$distance_metres", 1]},
            }
        },
    ]
    resultats = list(annonces.aggregate(pipeline))
    for doc in resultats:
     doc["_id"] = str(doc["_id"])
    return resultats


# Requête 3 : Recherche à l'intérieur d'une zone polygonale ($geoWithin + $polygon)
def rechercher_dans_polygone(
    points_lng_lat: List[List[float]],
) -> List[Dict[str, Any]]:
    # Note : un polygone GeoJSON doit être fermé (dernier point == premier point)
    if len(points_lng_lat) >= 3 and points_lng_lat[0] != points_lng_lat[-1]:
        points_lng_lat = points_lng_lat + [points_lng_lat[0]]

    filtre = {
        "statut": "disponible",
        "localisation": {
            "$geoWithin": {
                "$geometry": {
                    "type": "Polygon",
                    "coordinates": [points_lng_lat],
                }
            }
        },
    }
    projection = {
        "reference": 1,
        "titre": 1,
        "type_bien": 1,
        "prix": 1,
        "superficie_m2": 1,
        "quartier": 1,
        "localisation": 1,
    }
    resultats = list(annonces.find(filtre, projection))
    for doc in resultats:
     doc["_id"] = str(doc["_id"])
    return resultats


# Requête 4 : Agrégation des statistiques de prix par quartier ($group, $avg, $min, $max)
def statistiques_par_quartier(
    transaction: str = "vente",
) -> List[Dict[str, Any]]:
    pipeline = [
        {"$match": {"transaction": transaction}},
        {
            "$group": {
                "_id": "$quartier",
                "nombre_annonces": {"$sum": 1},
                "prix_moyen": {"$avg": "$prix"},
                "prix_min": {"$min": "$prix"},
                "prix_max": {"$max": "$prix"},
                "prix_m2_moyen": {"$avg": "$prix_m2"},
                "superficie_moyenne": {"$avg": "$superficie_m2"},
            }
        },
        {
            "$project": {
                "_id": 0,
                "quartier": "$_id",
                "nombre_annonces": 1,
                "prix_moyen": {"$round": ["$prix_moyen", 0]},
                "prix_min": 1,
                "prix_max": 1,
                "prix_m2_moyen": {"$round": ["$prix_m2_moyen", 2]},
                "superficie_moyenne": {"$round": ["$superficie_moyenne", 1]},
            }
        },
        {"$sort": {"prix_m2_moyen": -1}},
    ]
    return list(annonces.aggregate(pipeline))


# Requête 5 : Agrégation multi-facettes par type de bien et tranches de prix ($facet)
def repartition_catalogue() -> Dict[str, Any]:
    pipeline = [
        {
            "$facet": {
                "par_type_bien": [
                    {
                        "$group": {
                            "_id": "$type_bien",
                            "total": {"$sum": 1},
                            "prix_moyen": {"$avg": "$prix"},
                        }
                    },
                    {
                        "$project": {
                            "_id": 0,
                            "type_bien": "$_id",
                            "total": 1,
                            "prix_moyen": {"$round": ["$prix_moyen", 0]},
                        }
                    },
                    {"$sort": {"total": -1}},
                ],
                "par_statut": [
                    {"$group": {"_id": "$statut", "total": {"$sum": 1}}},
                    {"$project": {"_id": 0, "statut": "$_id", "total": 1}},
                ],
            }
        }
    ]
    resultat = list(annonces.aggregate(pipeline))
    return resultat[0] if resultat else {}




def convertir_object_ids(valeur: Any) -> Any:
    if isinstance(valeur, ObjectId):
        return str(valeur)
    if isinstance(valeur, list):
        return [convertir_object_ids(item) for item in valeur]
    if isinstance(valeur, dict):
        return {cle: convertir_object_ids(val) for cle, val in valeur.items()}
    return valeur