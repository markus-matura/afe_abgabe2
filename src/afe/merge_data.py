import numpy as np
import os
from veranda.io.geotiff import read_tiff
from veranda.io.geotiff import write_tiff
from geospade.crs import SpatialRef
import shutil

def merge_data(data1, data2): 
    """
        Function to merge two arrays with NaN values. If both arrays have values at the same indices, the values of the second array will be taken
        
        Parameters:
            data1: first array
            data2: second array, must be same size as first array.
            
        Returns:
            data_merged: An array with the merged data.
    """
    
    data_merged = np.where(np.isnan(data2), data1, data2)
    return data_merged

def merge_sig0(dc, tile, pol, dst_folder, period = 60):
    """
        Function to merge multiple sig0 images and save the resulting images in a defined destination folder. Files which are not merged will be copied to the defined destination folder. In case of merging the resulting filename will be the same as the latter filename of the merged images.
        
        Parameters:
            dc: DataCube containing the sig0 files
            tile: The tile of which the data should be merged
            pol: The polarisation of which the data should be merged ("VV" or "VH")
            dst_folder: Folder in which the files should be saved
            period: Maximum time difference in seconds between to images to be merged (Default: 60s)
    """
    
    # Add a backslash to the destination folder in case it is not given
    if dst_folder[-1] != "/":
        dst_folder += "/"
    
    # Filtering the datacube according to the tile and polarisation
    dc = dc.filter_by_dimension(pol, name='pol', inplace=False)
    dc = dc.filter_spatially_by_tilename(tile, inplace=False)
    
    # Get the pixel extent of the images
    col_size = dc.raster_geometry.shape[1]
    row_size = dc.raster_geometry.shape[0]
    
    # Get the raster geometry and define the tags for the to be created tif files
    raster_geom = dc.raster_geometry
    write_tags = {'geotransform': raster_geom.geotrans,
                  'spatialreference': raster_geom.sref.wkt,
                  'merged': True}
    
    i=0
    
    # Iterate through the whole datacube 
    while i in range(len(dc)-1):
        
        # If the time difference between to images is below the defined period
        if (dc["time"][i+1].value-dc["time"][i].value)/1e9 < period:
            
            # Datacube is filtered according to the two time periods with a small enough difference to eachother and loaded into memory
            dc_filtered = dc.filter_by_dimension([dc["time"][i], dc["time"][i+1]], name='time', inplace=False)
            loaded_data = dc_filtered.load_by_pixels(0, 0, col_size, row_size, dtype = "numpy")
            
            # Data of the two images is merged
            data_merged = merge_data(loaded_data[0], loaded_data[1])
            
            # The filename of the latter file is saved and a new tif file is created in the defined folder
            filename = os.path.basename(dc["filepath"][i+1])
            dst_filepath = f"{dst_folder}{filename}"
            write_tiff(dst_filepath, src_arr=data_merged, tags_dict=write_tags)
            
            # The next file is skipped as it was merged in this step
            i+=2
        
        # If the time difference does not meet the criteria the according file is copied to the defined folder
        else:
            src = dc["filepath"][i]
            filename = os.path.basename(dc["filepath"][i])
            dst_filepath = f"{dst_folder}{filename}"
            shutil.copy(src, dst_filepath)
            i+=1
