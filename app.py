import folium
import requests
import streamlit as st
from streamlit_folium import st_folium

API_URL = "http://127.0.0.1:8000"

st.set_page_config(page_title="Projet P33 — Recherche Immobilière", layout="wide")
st.title("Projet P33 — Recherche immobilière géolocalisée (Khouribga)")

# --- Barre latérale : filtres de recherche ---
with st.sidebar:
    st.header("Paramètres de recherche")
    lng = st.number_input("Longitude (lng)", value=-6.9063, format="%.6f")
    lat = st.number_input("Latitude (lat)", value=32.8811, format="%.6f")
    rayon_m = st.slider("Rayon (mètres)", min_value=200, max_value=10000, value=1500, step=100)
    prix_max = st.number_input("Budget maximum (MAD, 0 = ignoré)", min_value=0, value=0, step=50000)
    superficie_min = st.number_input("Superficie min m² (0 = ignoré)", min_value=0, value=0, step=10)
    equipement = st.selectbox(
        "Équipement requis",
        ["", "parking", "ascenseur", "balcon", "terrasse", "climatisation", "garage"],
    )

params = {"lng": lng, "lat": lat, "rayon_m": rayon_m}
if prix_max > 0:
    params["prix_max"] = prix_max
if superficie_min > 0:
    params["superficie_min"] = superficie_min
if equipement:
    params["equipements"] = [equipement]

endpoint = (
    "/annonces/recherche-avancee"
    if (prix_max > 0 or superficie_min > 0 or equipement)
    else "/annonces/rayon"
)

try:
    res = requests.get(f"{API_URL}{endpoint}", params=params, timeout=10)
    res.raise_for_status()
    items = res.json().get("items", [])
except Exception as exc:
    st.error(f"Erreur API lors de la recherche : {exc}")
    items = []

# --- Carte Leaflet + Liste des résultats ---
col_map, col_list = st.columns([2, 1])

with col_map:
    st.subheader(f"Carte Leaflet ({len(items)} bien(s) trouvé(s))")
    carte = folium.Map(location=[lat, lng], zoom_start=14)
    folium.Circle(
        location=[lat, lng],
        radius=rayon_m,
        color="#1b4332",
        fill=True,
        fill_opacity=0.12,
    ).add_to(carte)

    for item in items:
        coords = item.get("localisation", {}).get("coordinates", [])
        if len(coords) == 2:
            item_lng, item_lat = coords
            popup_html = (
                f"<b>{item.get('titre', 'Bien')}</b><br>"
                f"Prix : {item.get('prix', 'N/A')} MAD<br>"
                f"Surface : {item.get('superficie_m2', 'N/A')} m²<br>"
                f"Distance : {item.get('distance_metres', 'N/A')} m"
            )
            folium.Marker(location=[item_lat, item_lng], popup=popup_html).add_to(carte)

    st_folium(carte, width="100%", height=450)

with col_list:
    st.subheader("Annonces trouvées")
    if not items:
        st.info("Aucune annonce ne correspond à ces critères.")
    for item in items:
        st.markdown(
            f"**{item.get('titre', 'Bien')}** — *{item.get('quartier', 'Khouribga')}*  \n"
            f"Prix : `{item.get('prix', 'N/A')} MAD` | Surface : `{item.get('superficie_m2', 'N/A')} m²` | "
            f"Distance : `{item.get('distance_metres', 'N/A')} m`"
        )
        st.divider()

# --- Statistiques par quartier (tableau + graphique) ---
st.subheader("Statistiques des prix par quartier (Agrégation MongoDB)")
try:
    stats_res = requests.get(
        f"{API_URL}/statistiques/quartiers",
        params={"transaction": "vente"},
        timeout=10,
    )
    stats_res.raise_for_status()
    stats_items = stats_res.json().get("items", [])
    if stats_items:
        st.dataframe(stats_items, use_container_width=True)

        # Graphique en barres (ex. prix moyen ou prix au m² selon les clés retournées)
        premier = stats_items[0]
        if "quartier" in premier and "prix_moyen" in premier:
            chart_data = {row["quartier"]: row["prix_moyen"] for row in stats_items if "quartier" in row}
            st.caption("Prix moyen par quartier (MAD)")
            st.bar_chart(chart_data)
except Exception as exc:
    st.warning(f"Statistiques indisponibles : {exc}")

# --- Formulaire d'ajout d'une nouvelle annonce ---
st.subheader("Ajouter une nouvelle annonce immobilière")
with st.form("form_ajout_annonce"):
    c1, c2, c3 = st.columns(3)
    with c1:
        reference = st.text_input("Référence", value="IMM-9001")
        titre = st.text_input("Titre de l'annonce", value="Appartement lumineux 3 pièces")
        quartier = st.text_input("Quartier", value="Centre Ville")
        lat_new = st.number_input("Latitude", value=32.881100, format="%.6f")
    with c2:
        type_bien = st.selectbox("Type de bien", ["appartement", "villa", "maison", "studio", "terrain"])
        prix_new = st.number_input("Prix (MAD)", min_value=0, value=950000, step=10000)
        superficie_new = st.number_input("Superficie (m²)", min_value=1, value=85, step=5)
        lng_new = st.number_input("Longitude", value=-6.906300, format="%.6f")
    with c3:
        pieces_new = st.number_input("Nombre de pièces", min_value=1, value=3, step=1)
        chambres_new = st.number_input("Nombre de chambres", min_value=0, value=2, step=1)
        statut_new = st.selectbox("Statut", ["disponible", "réservé", "vendu"])
        caracteristiques_new = st.multiselect(
            "Caractéristiques",
            ["balcon", "parking", "ascenseur", "terrasse", "climatisation", "garage"],
            default=["balcon", "parking"],
        )

    soumis = st.form_submit_button("Enregistrer l'annonce")
    if soumis:
        payload = {
            "reference": reference,
            "titre": titre,
            "type_bien": type_bien,
            "quartier": quartier,
            "prix": prix_new,
            "superficie_m2": superficie_new,
            "pieces": pieces_new,
            "chambres": chambres_new,
            "statut": statut_new,
            "equipements": caracteristiques_new,
            "localisation": {
                "type": "Point",
                "coordinates": [lng_new, lat_new],
            },
        }
        try:
            # Adapter le chemin si votre route POST dans main.py est /annonces
            post_res = requests.post(f"{API_URL}/annonces", json=payload, timeout=10)
            if post_res.status_code in (200, 201):
                st.success("Annonce ajoutée avec succès dans MongoDB !")
            else:
                st.warning(f"Réponse API ({post_res.status_code}) : {post_res.text}")
        except Exception as exc:
            st.error(f"Erreur lors de l'envoi à l'API : {exc}")