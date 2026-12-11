import ogr
import osr
import json
from shapely.geometry import Polygon, MultiPolygon


def get_polygon_with_id_from_raw(raw_collection, poly_id=None):
    """
    Loads a single raw polygon dictionary with the given ID from a collection of polygons.

    Parameters
    ----------
    raw_collection : dict
        The collection object returned by loading the geojson file/string.
    poly_id : int, optional
        The ID of the polygon to extract.

    Returns
    -------
    default_poly : dict
        A dictionary containing the polygon's information that can be passed directly to the SimplePolygon constructor.
        If no ID or an invalid ID is provided, the first polygon of the collection is returned.
        If the collection is empty, None is returned.

    """

    if len(raw_collection['features']) == 0:
        return None
    default_poly = raw_collection['features'][0]
    if poly_id is not None:
        return next((poly for poly in raw_collection['features'] if poly['properties']['id'] == poly_id), default_poly)
    else:
        return default_poly


class SimplePolygon:
    """
    A minimalist representation of a polygon in 2D space.

    A SimplePolygon consists of:
        - an integer ID,
        - a CRS string, and
        - a list of coordinates given as [x: Float, y: Float] lists

    Typical usage:
        poly = SimplePolygon.from_geojson_file(path_to_geojson_file, poly_id=42)
        poly_wkt = poly.wkt
        xs, ys = poly.zipped_coordinates

    """

    def __init__(self, raw_poly, crs=None):
        """
        Initialises a minimalist representation of a polygon in 2D space.

        Parameters
        ----------
        raw_poly : dict
            GeoJSON representation of one polygon.
        crs : osr.SpatialReference, optional
            Spatial reference of the polygon provided as an OSR `SpatialReference` instance.

        """
        self.crs = crs
        self.poly_id = raw_poly['properties']['id']
        if 'coordinates' in raw_poly['geometry'] and len(raw_poly['geometry']['coordinates']) != 0:
            if raw_poly['geometry']['type'] == "Polygon":
                self.coordinates = raw_poly['geometry']['coordinates'][0]
            elif raw_poly['geometry']['type'] == "MultiPolygon":
                self.coordinates = raw_poly['geometry']['coordinates'][0][0]
            else:
                raise ValueError(
                    "SimplePolygon instances can only be created from geometry types Polygon or MultiPolygon."
                )
        else:
            self.coordinates = []

    def __repr__(self):
        return f"CustomPolygon(id={self.poly_id}, coordinates={self.coordinates})"

    @property
    def wkt(self):
        """ str : WKT representation of the polygon. """
        return self.shapely_polygon.wkt

    @property
    def shapely_polygon(self):
        """ shapely.geometry.Polygon : A shapely.geometry object containing the polygon's spatial information. """
        return Polygon(self.coordinates)

    @property
    def ogr_polygon(self):
        """ ogr.Geometry : Creates and returns the `ogr.Geometry` representation of the polygon. """
        geom = ogr.CreateGeometryFromWkt(self.wkt)
        if self.crs is not None:
            geom.AssignSpatialReference(self.crs)
        return geom

    @property
    def zipped_coordinates(self):
        """
        Returns a list of two arrays containing the x and y coordinates separately.

        Typical usage:
            xs, ys = poly.zipped_coordinates

        Returns
        -------
        list :
            A list of two arrays where each array is a list of scalar values representing the x and y coordinates,
            respectively. For example a list of [x,y] coordinates [[1,1], [2,2], [3,3], [4,4]] will be turned into
            [[1,2,3,4], [1,2,3,4]].

        """
        return zip(*self.coordinates)

    @classmethod
    def from_geojson_file(cls, filepath, poly_id=None, crs=None):
        """
        Loads a GeoJSON file using its file path and redirects its contents to the class' constructor.

        This function essentially acts as an overloaded constructor and only accepts multi-polygon feature collections.
        The class stores only single polygons. Either provide a `poly_id` of the needed polygon stored in the file
        or otherwise the first polygon in the collection is used.
        Also, if an invalid `poly_id` is provided, the collection's first polygon is loaded.

        Parameters
        ----------
        filepath : str
            A string containing the absolute path to a .geojson file.
        poly_id : int, optional
            An ID of the polygon to be loaded into this class.
        crs : osr.SpatialReference, optional
            Spatial reference of the polygon provided as an OSR `SpatialReference` instance.

        Returns
        -------
        SimplePolygon :
            An object containing information of the specified polygon in the .geojson file.

        """

        with open(filepath) as geojson_file:
            raw_collection = json.load(geojson_file)
            crs_input = raw_collection.get('crs', None)
            if crs_input is not None:
                crs = osr.SpatialReference()
                crs.SetFromUserInput(crs_input)
            return cls(get_polygon_with_id_from_raw(raw_collection, poly_id=poly_id), crs)

    @classmethod
    def from_geojson_string(cls, json_string, poly_id=None, crs=None):
        """
        Loads a GeoJSON object using its JSON string representation and redirects the contents to the class'
        constructor.

        This function essentially acts as an overloaded constructor and only accepts multi-polygon feature collections.
        The class stores only single polygons. Either provide a `poly_id` of the needed polygon stored in the file
        or otherwise the first polygon in the collection is used.
        Also, if an invalid `poly_id` is provided, the collection's first polygon is loaded.

        Parameters
        ----------
        json_string : str
            A GeoJSON string containing the collection's information.
        poly_id : int, optional
            An ID of the polygon to be loaded into this class.
        crs : osr.SpatialReference, optional
            Spatial reference of the polygon provided as an OSR `SpatialReference` instance.

        Returns
        -------
        SimplePolygon :
            An object containing information of the specified polygon of the GeoJSON string.

        """

        raw_collection = json.loads(json_string)
        crs_input = raw_collection.get('crs', None)
        if crs_input is not None:
            crs = osr.SpatialReference()
            crs.SetFromUserInput(crs_input)
        return cls(get_polygon_with_id_from_raw(raw_collection, poly_id=poly_id), crs)

    def swap_coordinate_order(self):
        """
        Swaps the order of coordinates.
        Hence, (x, y) -> (y, x) for all coordinates.

        Notes
        -----
        Operation is carried out in place.

        """
        self.coordinates = [[y, x] for x, y in self.coordinates]


class PolygonCollection:
    """
    A simple class for loading and storing polygons imported in GeoJSON format.

    The PolygonCollection consists of a
        - CRS string and
        - polygons, which is a list of `SimplePolygon` instances

    Typical usage:
        poly_collection = PolygonCollection.from_geojson_file(path_to_geojson_file, poly_id=42)

    """

    def __init__(self, raw_collection, crs=None):
        """
        Initialises a minimalist representation of a polygon collection/multi-polygon in 2D space.

        Parameters
        ----------
        raw_collection : dict
            GeoJSON representation of multiple polygons.
        crs : osr.SpatialReference, optional
            Spatial reference of the polygon provided as an OSR `SpatialReference` instance.

        """
        crs_input = raw_collection.get('crs', None)
        if crs_input is not None:
            crs = osr.SpatialReference()
            crs.SetFromUserInput(crs_input)
        self.crs = crs
        self.polygons = [SimplePolygon(raw_poly, self.crs) for raw_poly in raw_collection['features']]

    def __repr__(self):
        return f"PolygonCollection(crs={self.crs}, polygons={[str(poly) for poly in self.polygons]})"

    @property
    def wkt(self):
        """ str : WKT representation of the polygon collection. """
        return self.shapely_multipolgon.wkt

    @property
    def shapely_multipolgon(self):
        """ shapely.geometry.MultiPolygon : A shapely.geometry object representing the polygon collection. """
        return MultiPolygon([poly.shapely_polygon for poly in self.polygons])

    @property
    def ogr_multipolygon(self):
        """ ogr.Geometry : Generates an ogr.Geometry object representing the polygon collection. """
        geom = ogr.CreateGeometryFromWkt(self.wkt)
        if self.crs is not None:
            geom.AssignSpatialReference(self.crs)
        return geom

    @property
    def polygon_dictionary(self):
        """
        Creates a dictionary from the `PolygonCollection` by mapping each polygon's ID to its ogr.Geometry
        representation. If duplicate IDs are present in the collection, only one of the polygons (the last one processed)
        will be written into the dictionary. Thus, some information will be lost.

        Returns
        -------
        dict :
            {(polygon ID) -> (ogr.Geometry)}

        """
        return {poly.poly_id: poly.ogr_polygon for poly in self.polygons}

    @classmethod
    def from_geojson_file(cls, filepath):
        """
        Loads a GeoJSON file using its file path and redirects its contents to the class' constructor.

        This function essentially acts as an overloaded constructor and only accepts multi-polygon feature collections.
        The class stores multiple polygons, so loading multiple polygons is supported.

        Parameters
        ----------
        filepath : str
            A string containing the absolute path to a .geojson file.

        Returns
        -------
        PolygonCollection :
            A `PolygonCollection` object containing the information of the .geojson file.

        """
        with open(filepath) as geojson_file:
            raw_collection = json.load(geojson_file)
            return cls(raw_collection)

    @classmethod
    def from_geojson_string(cls, json_string):
        """
        Loads a GeoJSON object using its JSON string representation and redirects the contents to the class'
        constructor.

        This function essentially acts as an overloaded constructor and only accepts multi-polygon feature collections.
        The class stores multiple polygons, so loading multiple polygons is supported.

        Parameters
        ----------
        json_string : str
            A GeoJSON string containing the collection's information.

        Returns
        -------
        PolygonCollection :
            A `PolygonCollection` object containing the information of the GeoJSON string.

        """

        raw_collection = json.loads(json_string)
        return cls(raw_collection)

    def swap_coordinate_order(self):
        """
        Swaps the order of coordinates for all polygons.
        Hence, (x, y) -> (y, x) for all coordinates.

        Notes
        -----
        Operation is carried out in place.

        """
        for poly in self.polygons:
            poly.swap_coordinate_order()


def remove_empty_polygons(poly_dict):
    """
    Removes all entries (ids and values) from your polygon dictionary where the `ogr.Geometry` object is empty.

    Parameters
    ----------
    poly_dict : dict
        Dictionary containing a map between polygon IDs and `ogr.Geometry` polygons.

    Notes
    -----
    Modifies object in place.

    """
    polygons_to_remove = []
    for poly_id, poly in poly_dict.items():
        if poly.IsEmpty():
            polygons_to_remove.append(poly_id)

    for key in polygons_to_remove:
        del poly_dict[key]