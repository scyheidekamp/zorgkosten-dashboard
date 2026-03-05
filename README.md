# Zorgkosten per gemeente — interactief dashboard

Interactief Streamlit dashboard dat zorgkosten voor medisch specialistische zorg per Nederlandse gemeente visualiseert op basis van open data van Vektis (2023).

## Wat doet het dashboard?

- Choropleth kaart van Nederland gekleurd op kosten per verzekerde per gemeente
- Filters op **gemeentenaam**, **provincie** en **straal rondom een gemeente**
- Klik op een gemeente voor details (kosten, provincie, vergelijking met gemiddelde)
- Download de gefilterde data als CSV

---

## Lokaal draaien — stap voor stap

### Stap 1 — Python installeren

Ga naar [python.org/downloads](https://www.python.org/downloads/) en download Python 3.11 of hoger.

Vink tijdens de installatie **"Add Python to PATH"** aan.

Controleer daarna in een terminal:

```bash
python --version
```

### Stap 2 — Repository downloaden

**Optie A: via Git**

```bash
git clone https://github.com/scyheidekamp/zorgkosten-dashboard.git
cd zorgkosten-dashboard
```

**Optie B: als zip**

Klik rechtsboven op de groene knop **Code → Download ZIP**, pak het uit en open de map.

### Stap 3 — Afhankelijkheden installeren

Open een terminal in de projectmap en voer uit:

```bash
pip install -r requirements.txt
```

Dit installeert automatisch: Streamlit, GeoPandas, Plotly en Shapely.

> De eerste installatie kan een paar minuten duren.

### Stap 4 — Dashboard starten

```bash
streamlit run app.py
```

Het dashboard opent vanzelf in je standaardbrowser op **http://localhost:8501**.

> Bij de eerste keer laden haalt de app de Vektis-data en gemeentegrenzen op van internet. Dit duurt ongeveer 30–60 seconden. Daarna is alles gecached en gaat het direct.

---

## Gebruik

| Filter | Werking |
|---|---|
| **Zoek op gemeentenaam** | Typ (een deel van) een naam, bijv. `Amsterdam` |
| **Provincie** | Selecteer een provincie uit de dropdown |
| **Radius filter** | Vul een gemeente in als middelpunt en kies een straal in km |

Alle filters werken gecombineerd. Klik op een gemeente op de kaart voor een detailpaneel rechts.

---

## Vereisten

- Python 3.11 of hoger
- Internetverbinding (voor het ophalen van data bij eerste gebruik)

## Databron

[Vektis Open Databestand Zorgverzekeringswet 2023 — gemeente](https://www.vektis.nl/open-data)
