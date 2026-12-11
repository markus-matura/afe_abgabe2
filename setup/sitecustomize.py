"""Site-wide setup for the afe course image.

- Alias the legacy top-level `gdal`/`ogr`/`osr` imports used by the afe
  notebooks to their modern `osgeo.*` equivalents. Older course material
  predates GDAL 3.3, which used to ship these as standalone modules; modern
  GDAL wheels only expose them under `osgeo`.
- Restore GDAL 2's lon/lat axis order for geographic coordinate systems.
- Silence two harmless warnings that show up in every yeoda notebook.
"""

import sys
import warnings

from osgeo import gdal, ogr, osr

sys.modules.setdefault("gdal", gdal)
sys.modules.setdefault("ogr", ogr)
sys.modules.setdefault("osr", osr)

# yeoda/pytileproj (and the course notebooks) were written for GDAL 2, where
# EPSG:4326 meant lon/lat. GDAL 3 defaults to the authority's lat/lon order,
# which breaks yeoda's spatial filtering and loading. Must be set before any
# SpatialReference is created.
gdal.SetConfigOption("OSR_DEFAULT_AXIS_MAPPING_STRATEGY", "TRADITIONAL_GIS_ORDER")

# Equi7Grid has no EPSG code, so geospade can't convert its PROJ4 definition.
warnings.filterwarnings(
    "ignore",
    message=r"Conversion from 'PROJ4' to 'EPSG' is not possible",
    category=UserWarning,
    module=r"geospade\.",
)
# yeoda/pytileproj rely on GDAL's non-exception mode, so we keep the default
# instead of calling UseExceptions() and only hide the GDAL 4.0 notice.
warnings.filterwarnings(
    "ignore",
    message=r"Neither (gdal|ogr|osr)\.UseExceptions\(\)",
    category=FutureWarning,
    module=r"osgeo\.",
)
