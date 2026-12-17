from typing import List, Optional
from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from fastapi.responses import FileResponse

from queries import (
    recherche_multicritere_geospatiale,
    rechercher_dans_polygone,
    rechercher_dans_rayon,
    repartition_catalogue,
    statistiques_par_quartier,
)

app = FastAPI(
    title="API Projet P33 — Recherche Immobilière Géolocalisée",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


class PolygoneRequest(BaseModel):
    points_lng_lat: List[List[float]] = Field(
        ...,
        min_length=3,
        description="Liste de points [longitude, latitude] formant la zone polygonale",
    )


@app.get("/")
def accueil():
    return {"message": "API P33 opérationnelle"}


@app.get("/annonces/rayon")
def api_rayon(
    lng: float = Query(..., ge=-180, le=180),
    lat: float = Query(..., ge=-90, le=90),
    rayon_m: int = Query(1500, gt=0, le=50000),
    transaction: Optional[str] = Query(None, pattern="^(vente|location)$"),
):
    try:
        resultats = rechercher_dans_rayon(lng, lat, rayon_m, transaction)
        return {"count": len(resultats), "items": resultats}
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))


@app.get("/annonces/recherche-avancee")
def api_recherche_avancee(
    lng: float = Query(..., ge=-180, le=180),
    lat: float = Query(..., ge=-90, le=90),
    rayon_m: int = Query(2000, gt=0, le=50000),
    prix_max: Optional[float] = Query(None, gt=0),
    superficie_min: Optional[float] = Query(None, gt=0),
    equipements: Optional[List[str]] = Query(None),
):
    try:
        resultats = recherche_multicritere_geospatiale(
            longitude=lng,
            latitude=lat,
            rayon_metres=rayon_m,
            prix_max=prix_max,
            superficie_min=superficie_min,
            equipements_requis=equipements,
        )
        return {"count": len(resultats), "items": resultats}
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))


@app.post("/annonces/polygone")
def api_polygone(payload: PolygoneRequest):
    try:
        resultats = rechercher_dans_polygone(payload.points_lng_lat)
        return {"count": len(resultats), "items": resultats}
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@app.get("/statistiques/quartiers")
def api_stats_quartiers(
    transaction: str = Query("vente", pattern="^(vente|location)$"),
):
    try:
        resultats = statistiques_par_quartier(transaction)
        return {"transaction": transaction, "items": resultats}
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))


@app.get("/statistiques/repartition")
def api_repartition():
    try:
        return repartition_catalogue()
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))
    
@app.get("/app", include_in_schema=False)
def interface_carte():
    return FileResponse("index.html")