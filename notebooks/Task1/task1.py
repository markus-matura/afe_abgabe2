# ---
# jupyter:
#   jupytext:
#     text_representation:
#       extension: .py
#       format_name: percent
#       format_version: '1.3'
#       jupytext_version: 1.19.8
#   kernelspec:
#     display_name: Python 3 (ipykernel)
#     language: python
#     name: python3
# ---

# %% [markdown]
# # Imports

# %%
from osgeo import (
    gdal,
)  # muss vor den anderen Imports stehen, sonst ImportError (libstdc++)

import earthpy.spatial as es
import datetime
import numpy as np
import xarray as xar
from PIL import Image
from scipy import signal as sig
import os
import pandas as pd
# %matplotlib inline


import matplotlib.pyplot as plt
from veranda.io.geotiff import read_tiff

from afe.add_ons import OpticalDataCube, generate_tree, img_clip, img_normalize
from utils.calc_bands import calc_ndsi, calc_ndvi
from utils.classify import KLASSEN, klassifiziere
from utils.plot import (
    komposit,
    plot_aoi,
    plot_falschfarben,
    plot_hangrichtung,
    plot_histogramme,
    plot_indizes,
    plot_indizes_termine,
    plot_klassen,
    plot_maske,
)
from utils.terrain import hangmasken, schneeanteil

# %% Setup
DATA_PATH: str = "../../data/afe_aoi"
TILE: str = "E048N015T1"
YEAR: int = 2019

# %% Filterung der Daten
BANDS: list[str] = ["B02", "B03", "B04", "B08", "B11", "SCL"]

# Datacube aus allen Sentinel-2-Dateien erstellen
tree_s2 = generate_tree(f"{DATA_PATH}/sentinel2/L2A/EU010M")
dc_s2 = OpticalDataCube(filepaths=tree_s2.file_register)

# Nach Tile, Jahr und benötigten Bändern filtern
dc_s2.filter_spatially_by_tilename(TILE, inplace=True)
dc_s2.filter_by_dimension(
    [(datetime.date(YEAR, 1, 1), datetime.date(YEAR, 12, 31))],
    expressions=[(">=", "<=")],
    name="time",
    inplace=True,
)
dc_s2.filter_by_dimension(BANDS, name="var_name", inplace=True)

inventory_s2 = dc_s2.inventory
print(f"{len(inventory_s2)} Dateien, {inventory_s2['time'].nunique()} Termine")  # ty: ignore

# %% [markdown]
# # Auswahl des AOI
# Für die Auswahl des AOI waren folgende Aspekte besonders wichtig:
# - Sentinel-1- und Sentinel-2-Daten liegen für dasselbe Gebiet und denselben Zeitraum vor
# - Mehrere wolkenfreie Sentinel-2-Szenen vom Winter bis zum Ende der Schneeschmelze
# - Günstige Aufnahmegeometrie für SAR: großer Flächenanteil mit PLIA zwischen 20° und 60°,
#   also wenig Layover, Foreshortening und Radarschatten
# - Dichte SAR-Zeitreihe aus demselben relativen Orbit für die Differenzbildung
# - Großer Höhenunterschied, damit das Wandern der Schneegrenze sichtbar wird
#

# %% [markdown]
# # Aufgabe 1: Schneekartierung mit Sentinel-2
# In dieser Aufgabe wird die Schneebedeckung mittels NDSI und NDVI klassifiziert.
#
# # # **Gewähltes Gebiet:**
#
# | Parameter | Wert |
# |---|---|
# | Tile | E048N015T1 (Equi7Grid EU, 10 m) |
# | Ausschnitt | Pixel x 8000–10000, y 2000–4000 (20 × 20 km) |
# | Region | Inntal um Innsbruck mit den nördlich angrenzenden Bergketten |
# | Höhe | 596–2725 m, Median-Neigung 21° |
# | Jahr | 2019 |
# | Sentinel-2 (wolkenfrei) | 13.02., 28.02., 23.03., 07.04., 19.04., 02.05., 24.05., 03.06., 13.06., 26.06., 28.06., 23.07. |
# | Sentinel-1 Orbits | 117 (ascending, 76 % PLIA 20–60°), 168 (descending, 74 %) |

#
# # AOI und Höhenmodell
# In diesesm Abschnitt wird das AOI und das Höhenmodell geladen und geplottet. Zusätzlich wird beim Höhenmodell eine Schummerung verwendet um
# die Höhenunterschieder besser erkennen zu können.

# %%
AOI_DATE = datetime.date(2019, 3, 23)
AOI_SIZE: int = 2000  # Pixel (10 m), entspricht 20 km

# %%
# RGB-Bild eines wolkenfreien Termins laden
dc_aoi = dc_s2.filter_by_dimension(
    [(AOI_DATE, AOI_DATE)], expressions=[(">=", "<=")], name="time"
)
data_aoi = dc_aoi.load_available_bands_by_pixels(0, 0, AOI_SIZE, AOI_SIZE)
rgb_aoi = np.dstack([data_aoi[b].values[0] for b in ["B04", "B03", "B02"]])
rgb_aoi = img_normalize(
    img_clip(rgb_aoi, 0, 0.3), 0, 1
)  # feste Grenzen, Schnee sättigt

# %%
# Höhenmodell laden und Schummerung berechnen
dem, _ = read_tiff(
    f"{DATA_PATH}/auxiliary_data/dem/srtm_vfp/EU010M/{TILE}/SRTM_VFP_EU010M_{TILE}.tif"
)
hillshade = es.hillshade(dem.astype(float), azimuth=315, altitude=45)

# %%
# Plots
fig_aoi = plot_aoi(rgb_aoi, dem, hillshade, AOI_DATE)
plt.show()
fig_aoi.savefig("../../result/Task1/plots/aoi.png")

# %% [markdown]
# Die Plots zeigen, warum sich das AOI gut eignet: TO-DO gehört noch geändert
#
# - **Höhenunterschied:** Das Gebiet reicht vom Inntal (ca. 600 m) bis auf ca. 2700 m. Im März ist das Tal schon
#   weitgehend schneefrei, oben liegt noch Schnee. So kann man den Rückgang der Schneedecke gut beobachten.
# - **Nord- und Südhänge:** Beide kommen im Gebiet nebeneinander vor und können direkt verglichen werden.
# - **SAR-Daten:** Etwa drei Viertel der Fläche haben einen günstigen Einfallswinkel (PLIA 20–60°) und sind damit
#   für Aufgabe 2 gut auswertbar
# %% [markdown]
# ## Darstellung der gewählten Timesteps
#
# In diesem Abschnitt werden die Plots zu allen 5 gewählten Timesteps dargestellt:

# %%
data = dc_aoi.load_available_bands_by_pixels(0, 0, AOI_SIZE, AOI_SIZE)
ndsi = calc_ndsi(data["B03"], data["B11"])
ndvi = calc_ndvi(data["B08"], data["B04"])

# %%
# RGB, NDSI und NDVI nebeneinander
fig_idx = plot_indizes(rgb_aoi, ndsi, ndvi, AOI_DATE)
fig_idx.savefig("../../result/Task1/plots/ndsi_ndvi.png", dpi=200)
plt.show()

# %%
# Daten der 5 Termine laden
TERMINE = [
    datetime.date(2019, 2, 13),
    datetime.date(2019, 3, 23),
    datetime.date(2019, 4, 19),
    datetime.date(2019, 5, 24),
    datetime.date(2019, 6, 13),
]
dc_termine = dc_s2.filter_by_dimension(TERMINE, name="time")
data_termine = dc_termine.load_available_bands_by_pixels(0, 0, AOI_SIZE, AOI_SIZE)

# %%
# Indizes für alle Termine
ndsi_termine = calc_ndsi(data_termine["B03"], data_termine["B11"])
ndvi_termine = calc_ndvi(data_termine["B08"], data_termine["B04"])

# %%
# RGB, NDSI und NDVI für alle Termine
fig_alle = plot_indizes_termine(data_termine, ndsi_termine, ndvi_termine, TERMINE)
fig_alle.savefig("../../result/Task1/plots/rgb_ndsi_ndvi_termine.png", dpi=150)
plt.show()


# %% [markdown]
# ## Histogramme von NDVI und NDSI
# Um einen Überblick über das Verhalten von NDVI und NDSI bei unterschiedlicher Schneebedeckung zu bekommen, werden
# die Histogramme beider Indizes für die 5 Termine geplottet. Die gestrichelten Linien zeigen die gewählten Grenzwerte.
#
# ### NDVI
# Bei starker Schneebedeckung (13.02.) hat der NDVI einen einzelnen Peak bei etwa 0. Mit der Schneeschmelze und dem
# Ergrünen der Vegetation entsteht ein zweiter Peak bei etwa 0,7 bis 0,8. Der NDVI eignet sich daher gut, um Vegetation
# zu erkennen. Schnee, Fels und Siedlung haben alle niedrige Werte und lassen sich mit dem NDVI allein nicht trennen.
#
# ### NDSI
# Schneebedeckte Flächen liegen bei etwa 0,8 bis 0,95. Ab März bildet sich ein zweiter Peak bei etwa -0,5, der die
# schneefreien Flächen zeigt und bis Juni immer größer wird. Der Grenzwert von 0,5 liegt im flachen Bereich zwischen
# den beiden Peaks und trennt Schnee gut von schneefreien Flächen. Welche Oberfläche schneefrei ist (Vegetation, Fels
# oder Siedlung), kann der NDSI allein nicht zeigen. Für die Klassifizierung werden deshalb beide Indizes kombiniert.

# %%
# Histogramme von NDSI und NDVI für alle Termine, mit den Schnee-Grenzen aus der Angabe
fig_hist = plot_histogramme(
    ndsi_termine, ndvi_termine, TERMINE, grenze_ndsi=0.5, grenze_ndvi=0.4
)
fig_hist.savefig("../../result/Task1/plots/histogramme.png", dpi=200)
plt.show()

# %% [markdown]
# ## Klassifizierung der Schneebedeckung
# Jedes Pixel wird über feste Grenzwerte einer Klasse zugeordnet, für alle Termine gleich. Die erste zutreffende
# Bedingung gilt:
#
# | Klasse | Bedingung |
# |---|---|
# | NoData / Wolken | Index fehlt oder SCL 0, 1, 3, 8, 9, 10 |
# | Geschlossene Schneedecke | NDSI > 0,5 und NDVI < 0,4, kein Wasser |
# | Lückige Schneedecke | NDSI > 0,2 und NDVI < 0,4, kein Wasser |
# | Vitale Vegetation | NDVI > 0,6 |
# | Weniger vitale Vegetation | NDVI > 0,3 |
# | Weder Schnee noch Vegetation | Rest |
#
# Wasser hat ebenfalls einen hohen NDSI. Es wird mit der SCL-Klasse 6 vom 27.08. ausgeschlossen: Die Szene ist
# fast wolkenfrei und erfasst den Inn am besten. In den Winterszenen stuft die SCL auch Schnee im Schatten als
# Wasser ein.

# %%
# SCL der 5 Termine laden (für Wolken und NoData)
scl_termine = dc_termine.filter_by_dimension("SCL", name="var_name").load_by_pixels(
    0,
    0,
    AOI_SIZE,
    AOI_SIZE,
    dtype="xarray",
    decode_kwargs={"band_name": "SCL"},
)["1"]

# %%
# Wassermaske aus einer wolkenfreien Spätsommerszene (SCL-Klasse 6)
WASSER_DATE = datetime.date(2019, 8, 27)
dc_wasser = dc_s2.filter_by_dimension([WASSER_DATE], name="time")
scl_wasser = dc_wasser.filter_by_dimension("SCL", name="var_name").load_by_pixels(
    0,
    0,
    AOI_SIZE,
    AOI_SIZE,
    dtype="xarray",
    decode_kwargs={"band_name": "SCL"},
)["1"]
wasser = scl_wasser.sel(time=WASSER_DATE, drop=True) == 6

# %%
# Wassermaske auf dem RGB desselben Termins
data_wasser = dc_wasser.load_available_bands_by_pixels(0, 0, AOI_SIZE, AOI_SIZE)
fig_wasser = plot_maske(
    komposit(data_wasser, WASSER_DATE, ["B04", "B03", "B02"], 0.3),
    wasser,
    f"Wassermaske (SCL-Klasse 6, pink) auf RGB, {WASSER_DATE:%d.%m.%Y}",
)
fig_wasser.savefig("../../result/Task1/plots/wassermaske.png", dpi=200)
plt.show()

# %%
# Klassifizieren und Flächenanteile pro Termin in Prozent
klassen_termine = klassifiziere(ndsi_termine, ndvi_termine, scl_termine, wasser)

anteile = pd.DataFrame(
    {
        f"{termin:%d.%m.%Y}": [
            100 * float((klassen_termine.sel(time=termin) == nr).mean())
            for nr in KLASSEN
        ]
        for termin in TERMINE
    },
    index=pd.Index(KLASSEN.values(), name="Klasse"),
).round(1)
anteile.to_csv("../../result/Task1/calc/klassenanteile.csv")
anteile

# %%
# Klassenkarten aller Termine neben dem RGB
fig_klassen = plot_klassen(data_termine, klassen_termine, TERMINE)
fig_klassen.savefig("../../result/Task1/plots/klassenkarten.png", dpi=200)
plt.show()

# %% [markdown]
# ## Schneebedeckung an Nord- und Südhängen
# Die Hangrichtung wird aus dem Gefälle des Höhenmodells in Nord-Süd-Richtung bestimmt (mindestens 1 m pro 10 m,
# ca. 6°). Flache Bereiche und reine Ost-/Westhänge werden nicht berücksichtigt. Damit der Vergleich nicht durch
# unterschiedliche Höhenlagen verfälscht wird, wird er zusätzlich nur für 1500 bis 2000 m gemacht.

# %%
# Schneeanteil (geschlossen + lückig) nach Hangrichtung, ohne NoData und Wolken
nordhang, suedhang = hangmasken(dem)
hoehenstufe = (dem >= 1500) & (dem < 2000)

schnee_alle = schneeanteil(
    klassen_termine, TERMINE, {"Nordhang": nordhang, "Südhang": suedhang}
)
schnee_stufe = schneeanteil(
    klassen_termine,
    TERMINE,
    {"Nordhang": nordhang & hoehenstufe, "Südhang": suedhang & hoehenstufe},
)

# %%
fig_hang = plot_hangrichtung(hillshade, nordhang, suedhang)
fig_hang.savefig("../../result/Task1/plots/nord_sued.png", dpi=200)
plt.show()

# %%
anteile_hang = pd.concat(
    {"Alle Höhen": schnee_alle, "1500–2000 m": schnee_stufe}, axis=1
).round(1)
anteile_hang.to_csv("../../result/Task1/calc/schneeanteil_hang.csv")
anteile_hang
