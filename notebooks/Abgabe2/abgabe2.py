# ---
# jupyter:
#   jupytext:
#     text_representation:
#       extension: .py
#       format_name: percent
#       format_version: '1.3'
#       jupytext_version: 1.19.8
#   kernelspec:
#     display_name: afe26w
#     language: python
#     name: afe26w
# ---

# %% [markdown]
# # Imports

# %%
import earthpy.spatial as es
import datetime
import numpy as np
import xarray as xar
from PIL import Image
from scipy import signal as sig
import os
import pandas as pd

# %% [markdown]
# # Abgabe 2 – task1


# %% [markdown]
# # Datenauswahl
#
# In dieser Zelle wird das Untersuchungsgebiet festgelegt. Die Auswahl erfolgte nach folgenden Kriterien:
#
# - **Optische und SAR-Daten im selben Tile und Zeitraum:** Für die Schneeklassifikation wird der NDSI aus
#   B03 (grün) und B11 (SWIR) benötigt. Vollständige Sentinel-2-Daten (inkl. B11 und Szenenklassifikation SCL)
#   liegen nur für das Tile **E048N015T1** (Tirol, ca. 10,2–11,7° O / 46,6–47,6° N) vor.
# - **Wolkenfreie optische Aufnahmen:** Eine schneereiche Winterszene als Ausgangszustand sowie mehrere
#   wolkenfreie Szenen während der Schmelzphase (April–Juni).
# - **Günstige Topographie für SAR:** In steilem Gelände treten Layover, Foreshortening und Radarschatten auf.
#   Als Maß dient der *Projected Local Incidence Angle* (PLIA); Pixel mit PLIA zwischen 20° und 60° gelten als
#   gut auswertbar.
# - **Dichte SAR-Zeitreihe:** Für die Differenzbildung müssen die Aufnahmen aus demselben relativen Orbit
#   stammen (gleiche Aufnahmegeometrie). Pro Orbit liegt etwa alle 6 Tage eine Aufnahme vor.
# - **Höhengradient:** Das Gebiet soll sowohl schneefreie Tallagen als auch Hochlagen enthalten, damit das
#   Wandern der Schneegrenze sichtbar wird.
#
# Dazu wurde das Tile in 5 × 5 Zellen à 20 × 20 km unterteilt und jede Zelle nach diesen Kriterien bewertet
# (`scripts/datenauswahl.py`).
#
# **Gewähltes Gebiet:**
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
# Der flache Talboden ist für SAR sehr gut auswertbar, während an den Hängen im Norden der Rückgang der
# Schneebedeckung von 46 % (13.02.) über 14 % (03.06.) auf 0 % (23.07.) zu beobachten ist.


# %%
DATA_PATH: str = "mnt/afe"
