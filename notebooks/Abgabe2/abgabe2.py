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
# # **Gewähltes Gebiet:**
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

# %% [markdown]
# # Aufgabe 1: Schneekartierung mit Sentinel-2
# In dieser Aufgabe wird die Schneebedeckung mittels NDSI und NDVI klassifiziert.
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
fig_aoi, axs_aoi = plt.subplots(1, 2, figsize=(13, 6), layout="constrained")
extent_km = (0, 20, 20, 0)

axs_aoi[0].imshow(rgb_aoi, extent=extent_km)
axs_aoi[0].set_title(f"Sentinel-2 RGB (B04/B03/B02), {AOI_DATE:%d.%m.%Y}")

axs_aoi[1].imshow(hillshade, cmap="Greys_r", extent=extent_km)
img_dem = axs_aoi[1].imshow(dem, cmap="viridis", alpha=0.6, extent=extent_km)
axs_aoi[1].set_title("Höhenmodell mit Schummerung")
fig_aoi.colorbar(img_dem, ax=axs_aoi[1], label="Höhe [m]", shrink=0.85)

for ax in axs_aoi:
    ax.set_xlabel("x [km]")
    ax.set_ylabel("y [km]")

plt.show()
fig_aoi.savefig("../../result/Task1/aoi.png")

# %% [markdown]
# Die Plots zeigen, warum sich das AOI gut eignet: TO-DO gehört noch geändert
#
# - **Höhenunterschied:** Das Gebiet reicht vom Inntal (ca. 600 m) bis auf ca. 2700 m. Im März ist das Tal schon
#   weitgehend schneefrei, oben liegt noch Schnee. So kann man den Rückgang der Schneedecke gut beobachten.
# - **Nord- und Südhänge:** Beide kommen im Gebiet nebeneinander vor und können direkt verglichen werden.
# - **SAR-Daten:** Etwa drei Viertel der Fläche haben einen günstigen Einfallswinkel (PLIA 20–60°) und sind damit
#   für Aufgabe 2 gut auswertbar
# %% [markdown]
# ## Berechnung von NDVI und NDSI
# In diesen Abschnitt wird der MDVI und NDSI

# %%
data = dc_aoi.load_available_bands_by_pixels(0, 0, AOI_SIZE, AOI_SIZE)
ndsi = calc_ndsi(data["B03"], data["B11"])
ndvi = calc_ndvi(data["B08"], data["B04"])

# %%
# RGB, NDSI und NDVI nebeneinander
fig_idx, axs_idx = plt.subplots(
    1, 3, figsize=(17, 5.5), sharey=True, layout="constrained"
)

axs_idx[0].imshow(rgb_aoi, extent=extent_km)
axs_idx[0].set_title("RGB (B04/B03/B02)")
axs_idx[0].set_ylabel("y [km]")

for ax, index, name, cmap in [
    (axs_idx[1], ndsi, "NDSI", "RdBu"),
    (axs_idx[2], ndvi, "NDVI", "RdYlGn"),
]:
    ax.set_facecolor("grey")  # NoData erscheint grau
    img = ax.imshow(index.values[0], cmap=cmap, vmin=-1, vmax=1, extent=extent_km)
    ax.set_title(name)
    fig_idx.colorbar(img, ax=ax, label=name, shrink=0.85)

for ax in axs_idx:
    ax.set_xlabel("x [km]")

fig_idx.suptitle(f"Sentinel-2, {AOI_DATE:%d.%m.%Y}")
fig_idx.savefig("../../result/Task1/ndsi_ndvi.png", dpi=200)
plt.show()
