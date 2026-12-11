import os
import subprocess
from geopathfinder.folder_naming import build_smarttree
from geopathfinder.naming_conventions.acube_naming import ACubeFilename


def downsample_tci():
    root_dirpath = r"D:\data\downloads\acube\sentinel2"
    dst_dirpath = r"D:\data\downloads\acube\sentinel2_qlooks"

    folder_hierarchy = ['tile', 'var']
    dir_tree = build_smarttree(root_dirpath, folder_hierarchy, register_file_pattern=".*.tif$")
    filepaths = dir_tree.file_register

    for filepath in filepaths:
        filename = os.path.basename(filepath)
        acube_fn = ACubeFilename.from_filename(filename, convert=True)
        dst_data_dirpath = os.path.join(dst_dirpath, acube_fn['tile_name'], acube_fn['var_name'].lower())
        if not os.path.exists(dst_data_dirpath):
            os.makedirs(dst_data_dirpath)
        dst_filepath = os.path.join(dst_data_dirpath, 'Q' + filename)
        if os.path.exists(dst_filepath):
            continue
        cmd = ['gdal_translate', '-of', 'GTiff',
               '-co', 'COMPRESS=LZW',
               '-ot', 'Byte',
               '-a_nodata', '255',
               '-r', 'cubic',
               '-b', '1',
               '-b', '2',
               '-b', '3',
               '-outsize', '10%', '10%',
               filepath, dst_filepath]
        output = subprocess.check_output(" ".join(cmd), shell=True)
        if 'done' in str(output):
            print(filename + " converted to qlook.")
        else:
            raise RuntimeError(output)


if __name__ == '__main__':
    downsample_tci()