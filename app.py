import json

import geopandas as gpd
import pandas as pd
import plotly.express as px
import streamlit as st

st.set_page_config(
    page_title="Zorgkosten per gemeente",
    layout="wide",
)

VEKTIS_URL = (
    "https://www.vektis.nl/uploads/Docs%20per%20pagina/Open%20Data%20Bestanden/"
    "2023/Vektis%20Open%20Databestand%20Zorgverzekeringswet%202023%20-%20gemeente.csv"
)
GEMEENTE_URL = "https://cartomap.github.io/nl/wgs84/gemeente_2023.geojson"
PROVINCIE_URL = "https://cartomap.github.io/nl/wgs84/provincie_2023.geojson"


@st.cache_data
def load_vektis() -> pd.DataFrame:
    df = pd.read_csv(VEKTIS_URL, encoding="latin-1", sep=";")
    agg = (
        df.groupby("gemeentenaam")
        .agg(
            aantal_bsn=("aantal_bsn", "sum"),
            kosten_msz=("kosten_medisch_specialistische_z", "sum"),
        )
        .reset_index()
    )
    agg["kosten_per_persoon"] = agg["kosten_msz"] / agg["aantal_bsn"]
    return agg


@st.cache_data
def load_geodata() -> gpd.GeoDataFrame:
    gdf = gpd.read_file(GEMEENTE_URL)
    gdf["statnaam"] = gdf["statnaam"].str.upper()

    # Bepaal provincie per gemeente via centroid spatial join
    prov = gpd.read_file(PROVINCIE_URL)
    centroids = gpd.GeoDataFrame(
        gdf[["statcode"]].copy(),
        geometry=gdf.geometry.centroid,
        crs=gdf.crs,
    )
    prov_geo = prov[["statnaam", "geometry"]].rename(columns={"statnaam": "provincie"})
    joined = gpd.sjoin(centroids, prov_geo, how="left", predicate="within")
    prov_map = (
        joined.groupby("statcode")["provincie"]
        .first()
        .reset_index()
    )
    gdf = gdf.merge(prov_map, on="statcode", how="left")
    return gdf.drop_duplicates(subset="statcode")


@st.cache_data
def get_merged() -> gpd.GeoDataFrame:
    vektis = load_vektis()
    gdf = load_geodata()
    merged = gdf.merge(vektis, left_on="statnaam", right_on="gemeentenaam", how="left")
    return merged.drop_duplicates(subset="statcode").reset_index(drop=True)


def statcodes_within_radius(merged: gpd.GeoDataFrame, center_naam: str, radius_km: float):
    match = merged[merged["statnaam"] == center_naam.strip().upper()]
    if match.empty:
        return None
    proj = merged.to_crs(epsg=28992)
    center_pt = proj[proj["statcode"] == match["statcode"].iloc[0]].geometry.centroid.iloc[0]
    dists_km = proj.geometry.centroid.distance(center_pt) / 1000
    return set(merged.loc[dists_km <= radius_km, "statcode"].values)


def build_geojson(gdf: gpd.GeoDataFrame) -> dict:
    data = json.loads(gdf.to_json())
    for feature in data["features"]:
        feature["id"] = feature["properties"]["statcode"]
    return data


def main():
    st.title("Zorgkosten medisch specialistische zorg per gemeente (2023)")

    with st.spinner("Data laden..."):
        merged = get_merged()

    # Sidebar filters
    st.sidebar.header("Filters")

    naam_input = st.sidebar.text_input("Zoek op gemeentenaam")
    provincies = sorted(merged["provincie"].dropna().unique().tolist())
    prov_input = st.sidebar.selectbox("Provincie", ["Alle provincies"] + provincies)

    st.sidebar.markdown("---")
    st.sidebar.subheader("Radius filter")
    radius_naam = st.sidebar.text_input("Middelpunt (gemeente)")
    radius_km = st.sidebar.slider("Straal (km)", 0, 200, 0, step=5)

    # Filters toepassen (AND)
    filtered = merged.copy()

    if naam_input.strip():
        filtered = filtered[
            filtered["statnaam"].str.contains(naam_input.strip().upper(), na=False)
        ]

    if prov_input != "Alle provincies":
        filtered = filtered[filtered["provincie"] == prov_input]

    if radius_naam.strip() and radius_km > 0:
        codes = statcodes_within_radius(merged, radius_naam, radius_km)
        if codes is None:
            st.sidebar.warning(f"'{radius_naam}' niet gevonden.")
        else:
            filtered = filtered[filtered["statcode"].isin(codes)]

    n = len(filtered)
    avg = filtered["kosten_per_persoon"].mean()
    st.markdown(f"**{n} gemeenten** zichtbaar — gemiddelde: **\u20ac {avg:,.0f}** per persoon")

    map_col, detail_col = st.columns([3, 1])

    # Choropleth kaart
    with map_col:
        geojson = build_geojson(filtered)
        fig = px.choropleth_mapbox(
            filtered,
            geojson=geojson,
            locations="statcode",
            color="kosten_per_persoon",
            hover_name="statnaam",
            hover_data={"kosten_per_persoon": ":,.0f", "statcode": False},
            mapbox_style="carto-positron",
            center={"lat": 52.3, "lon": 5.3},
            zoom=6,
            color_continuous_scale="YlOrRd",
            labels={"kosten_per_persoon": "euro per persoon"},
            opacity=0.7,
        )
        fig.update_layout(margin={"r": 0, "t": 0, "l": 0, "b": 0}, height=580)

        event = st.plotly_chart(fig, use_container_width=True, on_select="rerun", key="choropleth")

    # Detail panel
    with detail_col:
        st.subheader("Detail")
        selected = None

        if event and event.selection and event.selection.points:
            statcode = event.selection.points[0].get("location")
            rows = filtered[filtered["statcode"] == statcode]
            if not rows.empty:
                selected = rows.iloc[0]

        if selected is not None:
            kosten = selected["kosten_per_persoon"]
            diff_pct = (kosten - avg) / avg * 100
            prov_label = selected.get("provincie") or "onbekend"

            st.metric("Gemeente", selected["statnaam"])
            st.metric("Provincie", prov_label)
            st.metric(
                "Kosten per persoon",
                f"\u20ac {kosten:,.0f}",
                delta=f"{diff_pct:+.1f}% t.o.v. gemiddelde",
                delta_color="inverse",
            )
            st.metric("Verzekerden", f"{int(selected['aantal_bsn']):,}")
        else:
            st.info("Klik op een gemeente op de kaart voor details.")

    # CSV export
    export = (
        filtered[["statnaam", "provincie", "kosten_per_persoon", "aantal_bsn"]]
        .dropna(subset=["kosten_per_persoon"])
        .sort_values("kosten_per_persoon", ascending=False)
        .copy()
    )
    export.columns = ["Gemeente", "Provincie", "Kosten per persoon (euro)", "Aantal verzekerden"]

    st.download_button(
        label="Download gefilterde data (CSV)",
        data=export.to_csv(index=False).encode("utf-8"),
        file_name="zorgkosten_gemeenten.csv",
        mime="text/csv",
    )


if __name__ == "__main__":
    main()
