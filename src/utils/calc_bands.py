import numpy as np
import xarray as xr


def _normalized_difference(a: xr.DataArray, b: xr.DataArray) -> xr.DataArray:
    """Berechnet (a - b) / (a + b); NaN, wo die Summe 0 oder ein Wert NaN ist."""
    with np.errstate(divide="ignore", invalid="ignore"):
        return (a - b) / (a + b)


def calc_ndvi(nir: xr.DataArray, red: xr.DataArray) -> xr.DataArray:
    """Berechnet den NDVI (Normalized Difference Vegetation Index)
    Args:
        nir: Reflektanz im nahen Infrarot (B08)
        red: Reflektanz im roten Kanal (B04)
    """
    return _normalized_difference(nir, red)


def calc_ndsi(green: xr.DataArray, swir: xr.DataArray) -> xr.DataArray:
    """Berechnet den NDSI (Normalized Difference Snow Index)
    Args:
        green: Reflektanz im grünen Kanal (B03)
        swir: Reflektanz im kurzwelligen Infrarot (B11)
    """
    return _normalized_difference(green, swir)
