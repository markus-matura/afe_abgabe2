import numpy as np
import xarray as xr

KLASSEN = {
    0: "NoData / Wolken",
    1: "Geschlossene Schneedecke",
    2: "Lückige Schneedecke",
    3: "Vitale Vegetation",
    4: "Weniger vitale Vegetation",
    5: "Weder Schnee noch Vegetation",
}

# SCL: NoData, defekt, Wolkenschatten, Wolken (mittel/hoch), Cirrus
SCL_UNGUELTIG = [0, 1, 3, 8, 9, 10]


def klassifiziere(
    ndsi: xr.DataArray,
    ndvi: xr.DataArray,
    scl: xr.DataArray,
    wasser: xr.DataArray,
) -> xr.DataArray:
    """Teilt jedes Pixel über Grenzwerte in eine der Klassen aus KLASSEN ein

    Es gilt die erste zutreffende Bedingung, die Klassen überschneiden sich nicht.
    Args:
        ndsi: Normalized Difference Snow Index
        ndvi: Normalized Difference Vegetation Index
        scl: Scene Classification Layer, für Wolken und NoData
        wasser: Maske (True = Wasser), da Wasser ebenfalls einen hohen NDSI hat
    """
    ungueltig = ndsi.isnull() | ndvi.isnull() | scl.isnull() | scl.isin(SCL_UNGUELTIG)
    schnee_moeglich = (ndvi < 0.4) & ~wasser

    klassen = np.select(
        [
            ungueltig,
            schnee_moeglich & (ndsi > 0.5),
            schnee_moeglich & (ndsi > 0.2),
            ndvi > 0.6,
            ndvi > 0.3,
        ],
        [0, 1, 2, 3, 4],
        default=5,
    )
    return ndsi.copy(data=klassen.astype("uint8"))
