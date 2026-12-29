import datetime

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import xarray as xr
from matplotlib.colors import ListedColormap, to_rgb
from matplotlib.dates import DateFormatter
from matplotlib.figure import Figure
from matplotlib.patches import Patch

from utils.classify import KLASSEN

# Farbtöne wie in der Angabe, mit mehr Kontrast; Schlüssel wie in KLASSEN
KLASSEN_FARBEN = {
    0: "#b0b0b0",
    1: "#0b2a6b",
    2: "#4dd8ff",
    3: "#0f6b2b",
    4: "#d3ea4a",
    5: "#000000",
}

EXTENT_KM = (0, 20, 20, 0)  # AOI: 20 x 20 km, Ursprung links oben

RGB_BANDS = ["B04", "B03", "B02"]
FALSCHFARBEN_BANDS = ["B11", "B08", "B04"]  # SWIR/NIR/Rot, Schnee erscheint türkis


def komposit(
    data: xr.Dataset, termin: datetime.date, bands: list[str], v_max: float
) -> np.ndarray:
    """Erstellt ein Farbkomposit, linear von 0 bis v_max gestreckt
    Args:
        data: Sentinel-2-Dataset mit Zeitachse und einer Variable pro Band
        termin: Aufnahmedatum
        bands: Bänder für Rot, Grün und Blau
        v_max: Reflektanz, die als volle Helligkeit dargestellt wird
    """
    szene = data.sel(time=termin)
    return np.clip(np.dstack([szene[b].values for b in bands]) / v_max, 0, 1)


def plot_aoi(
    rgb: np.ndarray, dem: np.ndarray, hillshade: np.ndarray, termin: datetime.date
) -> Figure:
    """Plottet das RGB-Bild des AOI neben dem Höhenmodell mit Schummerung"""
    fig, axs = plt.subplots(1, 2, figsize=(13, 6), layout="constrained")

    axs[0].imshow(rgb, extent=EXTENT_KM)
    axs[0].set_title(f"Sentinel-2 RGB (B04/B03/B02), {termin:%d.%m.%Y}")

    axs[1].imshow(hillshade, cmap="Greys_r", extent=EXTENT_KM)
    img_dem = axs[1].imshow(dem, cmap="viridis", alpha=0.6, extent=EXTENT_KM)
    axs[1].set_title("Höhenmodell mit Schummerung")
    fig.colorbar(img_dem, ax=axs[1], label="Höhe [m]", shrink=0.85)

    for ax in axs:
        ax.set_xlabel("x [km]")
        ax.set_ylabel("y [km]")
    return fig


def plot_indizes(
    rgb: np.ndarray, ndsi: xr.DataArray, ndvi: xr.DataArray, termin: datetime.date
) -> Figure:
    """Plottet RGB, NDSI und NDVI eines Termins nebeneinander"""
    fig, axs = plt.subplots(1, 3, figsize=(17, 5.5), sharey=True, layout="constrained")

    axs[0].imshow(rgb, extent=EXTENT_KM)
    axs[0].set_title("RGB (B04/B03/B02)")
    axs[0].set_ylabel("y [km]")

    for ax, index, name, cmap in [
        (axs[1], ndsi, "NDSI", "RdBu"),
        (axs[2], ndvi, "NDVI", "RdYlGn"),
    ]:
        ax.set_facecolor("grey")  # NoData erscheint grau
        img = ax.imshow(
            index.values.squeeze(), cmap=cmap, vmin=-1, vmax=1, extent=EXTENT_KM
        )
        ax.set_title(name)
        fig.colorbar(img, ax=ax, label=name, shrink=0.85)

    for ax in axs:
        ax.set_xlabel("x [km]")
    fig.suptitle(f"Sentinel-2, {termin:%d.%m.%Y}")
    return fig


def plot_falschfarben(data: xr.Dataset, termine: list[datetime.date]) -> Figure:
    """Plottet RGB (oben) und Falschfarben (unten), eine Spalte pro Termin"""
    n = len(termine)
    fig, axs = plt.subplots(
        2,
        n,
        figsize=(4 * n, 8.5),
        sharex=True,
        sharey=True,
        squeeze=False,
        layout="constrained",
    )

    for i, termin in enumerate(termine):
        axs[0, i].imshow(komposit(data, termin, RGB_BANDS, 0.3), extent=EXTENT_KM)
        axs[1, i].imshow(
            komposit(data, termin, FALSCHFARBEN_BANDS, 0.5), extent=EXTENT_KM
        )
        axs[0, i].set_title(f"{termin:%d.%m.%Y}")

    axs[0, 0].set_ylabel("RGB (B04/B03/B02)\ny [km]")
    axs[1, 0].set_ylabel("Falschfarben (B11/B08/B04)\ny [km]")
    fig.supxlabel("x [km]")
    return fig


def plot_indizes_termine(
    data: xr.Dataset,
    ndsi: xr.DataArray,
    ndvi: xr.DataArray,
    termine: list[datetime.date],
) -> Figure:
    """Plottet RGB, NDSI und NDVI nebeneinander, eine Zeile pro Termin"""
    n = len(termine)
    fig, axs = plt.subplots(
        n,
        3,
        figsize=(11, 3.6 * n),
        sharex=True,
        sharey=True,
        squeeze=False,
        layout="constrained",
    )

    for i, termin in enumerate(termine):
        axs[i, 0].imshow(komposit(data, termin, RGB_BANDS, 0.3), extent=EXTENT_KM)
        axs[i, 0].set_ylabel(f"{termin:%d.%m.%Y}\ny [km]")

    for spalte, index, name, cmap in [
        (1, ndsi, "NDSI", "RdBu"),
        (2, ndvi, "NDVI", "RdYlGn"),
    ]:
        for i, termin in enumerate(termine):
            axs[i, spalte].set_facecolor("grey")  # NoData erscheint grau
            img = axs[i, spalte].imshow(
                index.sel(time=termin), cmap=cmap, vmin=-1, vmax=1, extent=EXTENT_KM
            )
        fig.colorbar(
            img, ax=axs[:, spalte], location="bottom", label=name, pad=0.01, aspect=25
        )

    for ax, titel in zip(axs[0], ["RGB (B04/B03/B02)", "NDSI", "NDVI"], strict=True):
        ax.set_title(titel)
    for ax in axs[-1]:
        ax.set_xlabel("x [km]")
    return fig


def plot_histogramme(
    ndsi: xr.DataArray,
    ndvi: xr.DataArray,
    termine: list[datetime.date],
    grenze_ndsi: float,
    grenze_ndvi: float,
) -> Figure:
    """Plottet die Histogramme von NDSI und NDVI, eine Zeile pro Termin
    Args:
        ndsi: NDSI mit Zeitachse
        ndvi: NDVI mit Zeitachse
        termine: Aufnahmedaten
        grenze_ndsi: Schwellwert für Schnee, wird als Linie eingezeichnet
        grenze_ndvi: Schwellwert für Schnee, wird als Linie eingezeichnet
    """
    n = len(termine)
    fig, axs = plt.subplots(
        n,
        2,
        figsize=(10, 2.1 * n + 0.6),
        sharex=True,
        sharey="col",
        squeeze=False,
        layout="constrained",
    )
    bins = np.linspace(-1, 1, 101)

    for spalte, index, name, farbe, grenze in [
        (0, ndsi, "NDSI", "#2a78d6", grenze_ndsi),
        (1, ndvi, "NDVI", "#008300", grenze_ndvi),
    ]:
        for i, termin in enumerate(termine):
            ax = axs[i, spalte]
            werte = index.sel(time=termin).values
            werte = werte[np.isfinite(werte)]
            anzahl, _ = np.histogram(werte, bins=bins)
            ax.stairs(100 * anzahl / werte.size, bins, fill=True, color=farbe)
            ax.axvline(grenze, color="black", linestyle="--", linewidth=1)
            ax.grid(axis="y", color="0.9", linewidth=0.8)
            ax.set_axisbelow(True)
            ax.spines[["top", "right"]].set_visible(False)
        axs[0, spalte].set_title(f"{name} (Grenze {grenze:.1f})".replace(".", ","))
        axs[-1, spalte].set_xlabel(name)

    for i, termin in enumerate(termine):
        axs[i, 0].set_ylabel(f"{termin:%d.%m.%Y}\nPixel [%]")
    axs[0, 0].set_xlim(-1, 1)
    return fig


def plot_maske(
    rgb: np.ndarray, maske: xr.DataArray, titel: str, farbe: str = "#ff00c8"
) -> Figure:
    """Plottet eine Maske einfarbig über das RGB-Bild
    Args:
        rgb: RGB-Array, z. B. aus komposit()
        maske: Bool-Maske, True wird eingefärbt
        titel: Titel des Plots
        farbe: Farbe der Maske
    """
    fig, ax = plt.subplots(figsize=(9, 9), layout="constrained")
    ax.imshow(rgb, extent=EXTENT_KM)
    ax.imshow(
        np.ma.masked_equal(maske.values, 0),
        cmap=ListedColormap([farbe]),
        extent=EXTENT_KM,
        interpolation="nearest",
    )
    ax.set_title(titel)
    ax.set_xlabel("x [km]")
    ax.set_ylabel("y [km]")
    return fig


def plot_klassen(
    data: xr.Dataset, klassen: xr.DataArray, termine: list[datetime.date]
) -> Figure:
    """Plottet RGB und Klassenkarte nebeneinander, eine Zeile pro Termin
    Args:
        data: Sentinel-2-Dataset mit Zeitachse
        klassen: Ergebnis von klassifiziere()
        termine: Aufnahmedaten
    """
    n = len(termine)
    fig, axs = plt.subplots(
        n,
        2,
        figsize=(9.5, 4 * n + 1),
        sharex=True,
        sharey=True,
        squeeze=False,
        layout="constrained",
    )
    cmap = ListedColormap([KLASSEN_FARBEN[nr] for nr in KLASSEN])

    for i, termin in enumerate(termine):
        axs[i, 0].imshow(komposit(data, termin, RGB_BANDS, 0.3), extent=EXTENT_KM)
        axs[i, 0].set_ylabel(f"{termin:%d.%m.%Y}\ny [km]")
        axs[i, 1].imshow(
            klassen.sel(time=termin),
            cmap=cmap,
            vmin=-0.5,
            vmax=len(KLASSEN) - 0.5,
            interpolation="nearest",
            extent=EXTENT_KM,
        )

    axs[0, 0].set_xticks(range(0, 21, 5))
    axs[0, 0].set_title("RGB (B04/B03/B02)")
    axs[0, 1].set_title("Klassifizierung")
    for ax in axs[-1]:
        ax.set_xlabel("x [km]")

    reihenfolge = [1, 2, 3, 4, 5, 0]  # NoData zuletzt
    fig.legend(
        handles=[
            Patch(facecolor=KLASSEN_FARBEN[nr], edgecolor="0.3", label=KLASSEN[nr])
            for nr in reihenfolge
        ],
        loc="outside lower center",
        ncols=2,
        frameon=False,
    )
    return fig


def plot_hangrichtung(
    hillshade: np.ndarray, nordhang: np.ndarray, suedhang: np.ndarray
) -> Figure:
    """Plottet die Karte der Nord- und Südhänge über der Schummerung
    Args:
        hillshade: Schummerung als Hintergrund
        nordhang: Bool-Maske der Nordhänge
        suedhang: Bool-Maske der Südhänge
    """
    fig, ax = plt.subplots(figsize=(7.5, 8), layout="constrained")
    ax.imshow(hillshade, cmap="Greys_r", extent=EXTENT_KM)

    handles = []
    for maske, farbe, name in [
        (nordhang, "#2a78d6", "Nordhang"),
        (suedhang, "#eb6834", "Südhang"),
    ]:
        ax.imshow(
            np.ma.masked_equal(maske, 0),
            cmap=ListedColormap([farbe]),
            alpha=0.55,
            interpolation="nearest",
            extent=EXTENT_KM,
        )
        handles.append(Patch(facecolor=farbe, alpha=0.55, label=name))

    ax.set_title("Hangrichtung")
    ax.set_xlabel("x [km]")
    ax.set_ylabel("y [km]")
    fig.legend(handles=handles, loc="outside lower center", ncols=2, frameon=False)
    return fig


def plot_wassermaske(
    rgb: np.ndarray, ndsi: xr.DataArray, wasser: xr.DataArray, zusatz: xr.DataArray
) -> Figure:
    """Plottet NDSI und Wassermaske im Inntal untereinander
    Args:
        rgb: RGB-Array als Hintergrund der Maske
        ndsi: NDSI desselben Termins
        wasser: Verwendete Wassermaske (SCL-Klasse 6)
        zusatz: Pixel, die über NDVI und NDSI zusätzlich als Wasser gelten würden
    """
    fig, axs = plt.subplots(
        2, 1, figsize=(14, 7), sharex=True, sharey=True, layout="constrained"
    )
    img = axs[0].imshow(ndsi, cmap="RdBu", vmin=-1, vmax=1, extent=EXTENT_KM)
    axs[0].set_title("NDSI")
    fig.colorbar(img, ax=axs[0], label="NDSI")

    bild = rgb * 0.6  # abgedunkelt, damit die Maske besser sichtbar ist
    handles = []
    for maske, farbe, name in [
        (wasser, "#ff00c8", "SCL-Klasse 6 (verwendet)"),
        (zusatz, "#ffff00", "zusätzlich über NDVI und NDSI (nicht verwendet)"),
    ]:
        bild[maske.values] = to_rgb(farbe)
        flaeche = f"{float(maske.sum()) * 1e-4:.2f}".replace(".", ",")  # 100 m² je Pixel
        handles.append(Patch(facecolor=farbe, label=f"{name}: {flaeche} km²"))

    axs[1].imshow(bild, extent=EXTENT_KM, interpolation="nearest")
    axs[1].set_title("Wassermaske")
    axs[1].set_xlabel("x [km]")
    axs[1].set_ylim(16.8, 12.8)  # Ausschnitt Inntal
    axs[1].legend(handles=handles, loc="lower left", framealpha=0.9)
    for ax in axs:
        ax.set_ylabel("y [km]")
    return fig


def plot_wetter(
    temperatur: pd.DataFrame, schneehoehe: pd.Series, termine: list[datetime.date]
) -> Figure:
    """Plottet Tagesmitteltemperatur und gemessene Schneehöhe über die Zeit
    Args:
        temperatur: Tagesmittel in °C, eine Spalte pro Station (max. 2)
        schneehoehe: Gemessene Schneehöhe in cm
        termine: Aufnahmedaten, werden als senkrechte Linien eingezeichnet
    """
    fig, axs = plt.subplots(
        2, 1, figsize=(11, 6.5), sharex=True, height_ratios=[2, 1], layout="constrained"
    )
    for name, farbe in zip(temperatur, ["#eb6834", "#2a78d6"], strict=False):
        axs[0].plot(temperatur[name], color=farbe, linewidth=1.5, label=name)
    axs[0].axhline(0, color="black", linewidth=0.8)
    axs[0].set_ylabel("Tagesmittel [°C]")
    axs[0].legend(loc="upper left", frameon=False)

    axs[1].fill_between(
        schneehoehe.index, schneehoehe, step="mid", color="#2a78d6", alpha=0.6
    )
    axs[1].set_ylabel(f"Schneehöhe [cm]\n{schneehoehe.name}")
    axs[1].set_ylim(bottom=0)

    for ax in axs:
        for termin in termine:
            ax.axvline(pd.Timestamp(termin), color="0.4", linestyle="--", linewidth=1)
        ax.spines[["top", "right"]].set_visible(False)
    for termin in termine:
        axs[0].annotate(
            f"{termin:%d.%m.}",
            (pd.Timestamp(termin), 1),
            xycoords=("data", "axes fraction"),
            xytext=(0, 3),
            textcoords="offset points",
            ha="center",
        )
    axs[1].set_xlim(temperatur.index[0], temperatur.index[-1])
    axs[1].xaxis.set_major_formatter(DateFormatter("%d.%m."))
    return fig
