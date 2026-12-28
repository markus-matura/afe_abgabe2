import numpy as np
import xarray as xar

from yeoda.products.base import ProductDataCube
from yeoda.products.parameter import ParameterDataCube

from geopathfinder.folder_naming import build_smarttree
from geopathfinder.naming_conventions.acube_naming import ACubeFilename


def img_auto_clip(I, percentile=0.02):
    """
    Calculates the quantiles of I using the percentile parameter and clips the values using the clip function defined below.

    Parameters
    ----------
    I : np.array
        Image array.
    percentile : float, optional
        Percentile defining the clipping boundaries of I in terms of its distribution (defaults to 0.02).

    Returns
    -------
    np.array :
        Auto-clipped image data.

    """
    v_min = np.nanquantile(I, percentile)
    v_max = np.nanquantile(I, 1 - percentile)
    return img_clip(I, v_min, v_max)


def img_clip(img_arr, v_min, v_max):
    """
    Sets all values in I that are outside of [v_min, v_max] to the corresponding boundary.

    Parameters
    ----------
    I : np.array
        Image array.
    v_min : number
        Lower clipping boundary.
    v_max : number
        Upper clipping boundary.

    Returns
    -------
    np.array :
        Clipped image data.

    """
    I = img_arr.copy()
    I[I < v_min] = v_min
    I[I > v_max] = v_max
    return I


def img_normalize(I, p_min, p_max):
    """
    Linearly interpolates/maps all values of I to the range [p_min, p_max].
    For example, you could normalize your image to 0 - 255 for viewing.

    Parameters
    ----------
    I : np.array
        Image array.
    p_min : number
        Lower normalisation boundary of the output range.
    p_max : number
        Upper normalisation boundary of the output range.

    Returns
    -------
    np.array :
        Normalised image data within the range [p_min, p_max].

    """
    q_min = np.nanmin(I)
    q_max = np.nanmax(I)
    return (p_max - p_min) * (I - q_min) / (q_max - q_min) + p_min


def generate_tree(root_dirpath, target_level=None, register_file_pattern="^[^Q].*.tif$"):
    """
    Creates a `SmartTree` object dealing with the hierarchical directory structure of the optical data, i.e.
    'grid name' - 'tile name' - 'variable name'.

    Parameters
    ----------
    root_dirpath : str
        Full directory path to the root folder of the optical data.
    target_level : str, optional
        Can speed up things: Level name of target tree-depth.
        The SmartTree is only built from directories reaching this level,
        and only built down to this level. If not set, all directories are
        built down to deepest depth.
    register_file_pattern : str, optional
        Defines regex pattern for file search.

    Returns
    -------
    SmartTree

    """
    hierarchy = ['grid', 'tile', 'var']
    return build_smarttree(root_dirpath, hierarchy,
                           target_level=target_level,
                           register_file_pattern=register_file_pattern)


class OpticalDataCube(ProductDataCube):
    """
    Data cube defining a BOKU optical product.

    """
    DEFAULT_NO_DATA_VALUE = 255
    SPECTRAL_BANDS = ["B02", "B03", "B04", "B05", "B06", "B07", "B08", "B11", "B12", "CLOUDMASK"]
    
    def __init__(self, **kwargs):

        """
        Constructor of class `OpticalDataCube`.

        Parameters
        ----------
        **kwargs
            Keyworded arguments for `ProductDataCube`.

        """
        kwargs.update({'scale_factor': 10000,
                       'nodata': 65535,
                       'dtype': 'Int16',
                       'filename_class': ACubeFilename})
        super().__init__(**kwargs)

    def decode(self, data, band_name=None):
        """
        Joint decoding function for BOKU preprocessed optical data.

        Parameters
        ----------
        data : np.ndarray
            Encoded input data.
        band_name : str, optional
            Name of the data band, which decides the decoding method to be chosen.

        Returns
        -------
        np.ndarray
            Decoded data based on native units.
        """
        data = data.astype(float)

        if band_name in self.SPECTRAL_BANDS:
            data[data == self._nodata] = None
            return data / self._scale_factor
        else:
            data[data == self.DEFAULT_NO_DATA_VALUE] = None
            return data

    def load_available_bands_by_pixels(self, rows, cols, row_size=1, col_size=1):
        """
        Loads and returns band data for the available spectral bands in a given rectangle.
        The rectangle is defined by the four parameters.

        Parameters
        ----------
        rows : number
            Origin in rows (pixels).
        cols : number
            Origin in columns (pixels).
        row_size : number, optional
            Extent in rows (pixels). Defaults to 1.
        col_size : number, optional
            Extent in columns (pixels). Defaults to 1.

        Returns
        -------
        xarray.DataSet
            Dataset for multispectral data where each band is represented by a data variable.

        """
        band_datasets = []
        available_bands = self.filter_by_dimension(self.SPECTRAL_BANDS, name="var_name").inventory.var_name.unique()
        for band_name in available_bands:
            band_data = self\
                .filter_by_dimension(band_name, name="var_name")\
                .load_by_pixels(rows, cols, row_size, col_size, dtype="xarray", decode_kwargs={'band_name': band_name})
            band_data = band_data.rename(name_dict={"1": band_name})
            band_datasets.append(band_data)
        return xar.merge(band_datasets)

    def load_available_bands_by_geom(self, geom, apply_mask=True):
        """
        Loads and returns band data for the available spectral bands in a given polygon's bounding box.
        The bounding box is calculated automatically and every pixel outside the polygon is masked by default.

        Parameters
        ----------
        geom : ogr.Geometry
            `Polygon` or `MultiPolygon` object of which to load the data from.
        apply_mask : bool, optional
            If true pixels within the bounding box but outside of the polygon are set to np.nan (default).
            If false all pixels within the polygon's bounding box are returned.

        Returns
        -------
        xarray.DataSet
            Dataset for multispectral data where each band is represented by a data variable.

        """
        band_datasets = []
        available_bands = self.filter_by_dimension(self.SPECTRAL_BANDS, name="var_name").inventory.var_name.unique()
        for band_name in available_bands:
            band_data = self\
                .filter_by_dimension(band_name, name="var_name")\
                .load_by_geom(geom, apply_mask=apply_mask, decode_kwargs={'band_name': band_name})
            band_data = band_data.rename(name_dict={"1": band_name})
            band_datasets.append(band_data)
        return xar.merge(band_datasets)

    def load_available_bands_by_coords(self, xs, ys, sref=None):
        """
        Loads and returns band data for the available spectral bands of given coordinates.

        Parameters
        ----------
        xs : list of floats or float
            World system coordinates in X direction.
        ys : list of floats or float
            World system coordinates in Y direction.
        sref : osr.SpatialReference, optional
            Spatial reference referring to the world system coordinates `x` and `y`.

        Returns
        -------
        xarray.DataSet
            Dataset for multispectral data where each band is represented by a data variable.

        """
        band_datasets = []
        available_bands = self.filter_by_dimension(self.SPECTRAL_BANDS, name="var_name").inventory.var_name.unique()
        for band_name in available_bands:
            band_data = self \
                .filter_by_dimension(band_name, name="var_name") \
                .load_by_coords(xs, ys, sref=sref, decode_kwargs={'band_name': band_name})
            band_data = band_data.rename(name_dict={"1": band_name})
            band_datasets.append(band_data)
        return xar.merge(band_datasets)


class TMENPLIADataCube(ParameterDataCube):
    """
    Data cube defining a TUWGEO TMENPLIA product.

    """

    def __init__(self, **kwargs):
        """
        Constructor of class `TMENPLIADataCube`.
        Parameters
        ----------
        **kwargs
            Keyworded arguments for `ParameterDataCube`.

        """
        kwargs.update({'var_names': ["TMENPLIA"],
                       'scale_factor': 10,
                       'nodata': -9999,
                       'dtype': 'Int16'})
        super().__init__(**kwargs)


