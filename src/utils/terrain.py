import datetime

import numpy as np
import pandas as pd
import xarray as xr
from scipy import signal


def hangmasken(
    dem: np.ndarray, min_gradient: float = 1
) -> tuple[np.ndarray, np.ndarray]:
    """Bestimmt Nord- und Südhänge aus dem Höhenmodell
    Args:
        dem: Höhenmodell in Metern, Norden oben
        min_gradient: Mindestgefälle in Nord-Süd-Richtung in m pro Pixel
            (1 m auf 10 m entspricht ca. 6° Neigung)

    Returns:
        Bool-Masken (nordhang, suedhang); flache und reine Ost-/Westhänge
        sind in keiner der beiden enthalten
    """
    sobel = np.array([[1, 2, 1], [0, 0, 0], [-1, -2, -1]])
    # boundary="symm" verhindert falsche Hänge am Bildrand
    gradient = (
        signal.convolve2d(dem.astype(float), sobel, mode="same", boundary="symm") / 8
    )
    return gradient > min_gradient, gradient < -min_gradient


def schneeanteil(
    klassen: xr.DataArray,
    termine: list[datetime.date],
    masken: dict[str, np.ndarray],
) -> pd.DataFrame:
    """Berechnet den Schneeanteil in Prozent pro Termin und Maske
    Args:
        klassen: Ergebnis von klassifiziere(), Klasse 1 und 2 zählen als Schnee
        termine: Aufnahmedaten
        masken: Name und Bool-Maske je Fläche; NoData und Wolken zählen nicht mit
    """
    zeilen = {}
    for termin in termine:
        k = klassen.sel(time=termin).values
        zeilen[termin] = {
            name: 100 * np.isin(k[maske & (k > 0)], [1, 2]).mean()
            for name, maske in masken.items()
        }
    return pd.DataFrame.from_dict(zeilen, orient="index")
