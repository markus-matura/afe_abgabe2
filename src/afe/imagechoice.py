#Description
'''
Imagechoice
===========

This script shall be used as a tool for the exercise 'applied remote sensing'. 
It helps the user find and choose the right image from your given dataset. 
It gives you a quick overview of the available tif files by displaying 6 consecutive qtci
or qlook images at the same time. 
The user can then determine which image is useful, as he can see how much of the chosen tile
is covered by the satelite or how cloudy the image is. 
'''


#Variables
__name__ = 'imagechoice'
__version__ = '04-Aug-2023_v01'



#Modules
import matplotlib.pyplot as plt
import matplotlib.image as img
import numpy as np
import pandas as pd
import os
import datetime



#Functions
def coverage(arr):
    '''
    Takes an array and calculates the coverage of the tile by the swath.
    Works only with 2D arrays, like for example with shape (100,100) and not shapes like (100,100,3).
    
    
    Parameters:
    -----------
    arr: np.array(rows, cols)
    
    
    Returns:
    --------
    coverage: percentage of zeros in relation to whole array as string.
        counts all zeros and divides by pixel number (rows x cols)   
    
    '''
    return str(round((np.count_nonzero(arr)/(arr.shape[0]*arr.shape[1]))*100,2))+' %'



def display_extent(image, ul_col, ul_row, col_size=800, row_size=800, title=''):
    '''
    Takes an array and the image coordinates (in pixels) and displays the rectangle
    defined by columns and rows.
    
    
    Parameters:
    -----------
    image: np.array()
    ul_col: number of pixels in column counted from upper left corner
        y-axis value
    ul_row: number of pixels in row counted from upper left corner
        x-axis value
    col_size: lenght, in pixels, of the columns
        lenght in direction of y-axis
    row_size: lenght, in pixels, of the rows
        lenght in direction of y-axis
    title: sets title of plot
    
    
    Returns:
    --------
    Does not have return value. 
    Plots the image and displays the rectangle, defined by the function.
    
    '''
    #Plot the Extent
    fig,ax = plt.subplots(figsize=(5,5))
    ax.imshow(image)
    square = plt.Rectangle((ul_row/10,ul_col/10), row_size/10,col_size/10, ec='r', fc='firebrick', alpha =0.6)
    ax.add_patch(square)
    ax.set_title(title)
    plt.show()

    
    
def img_view_qtci(path:str, img='', looks=6, figsize=(8,7)):
    '''
    Takes a path to a directory where only QTCI images are and sorts them.
    Then the function plots 6 consecutive images based on the index number.
    Note that the QTCI images should have shapes like (1000,1000,3), indicating
    an RGB image and values that are supposed to be np.nan are zeros.
    It is assumed that the path and filenames look similar to the following:
    
    Path: 'data/sentinel2/L2A/EU010M/E048N015T1/qtci/'
    File: 'QTCI-------_SEN2COR_S2A_L2A------_20170101_20170101_EU010M_E048N015T1.tif'
    
    
    Parameters:
    -----------
    path: string with path to QTCI Images
    img: string that, when empyt lets the user choose an input between 0 and
        len(os.listdir(path)) minus looks
        if not empty shows image with according index number
    looks: number of axis that shall be plotted. Must be multiple of 3
    figsize: sets the figuresize
    
    
    Returns:
    --------
    image: as np.array()
    
    '''
    #Sort files in directory(path)
    qlooks = sorted(os.listdir(path))
    
    #Check for '.ipynb_checkpoints' remove them, and convert to Dataframe
    for elem in qlooks:
        if elem == '.ipynb_checkpoints':
            qlooks.remove(elem)    
    qlooks_df = pd.Series(qlooks)
    
    #Multiple Images
    if img=='':
        #Ask for Index Input
        img_nr = int(input(f'Choose Image Number (0-{len(qlooks_df)-6}):'))
        views = list(range(looks))
        
        #Plot of the axis
        fig, ax = plt.subplots(int(looks/3),3, figsize=figsize)
        for ax, idx in zip(ax.ravel(), views):
            #Extract Data
            date_str = qlooks_df[img_nr+idx].split('_')[5]
            fdate = datetime.datetime.strptime(date_str, '%Y%m%d')
            fdate_str = fdate.strftime('%d.%m.%Y')
            img = path + '/' + qlooks_df[img_nr+idx]
            
            #Read and plot Image
            image = plt.imread(img)
            ax.imshow(image)
            ax.set_title(f'Nr.: {img_nr+idx}\nDate: {fdate_str}')
        plt.show()
        
    #Single Image
    else:
        #Get Index Number from String
        img_nr = int(img)
        print(f'Image Nr.: {img_nr}')
        
        #Extract Data
        img = path + '/' + qlooks_df[img_nr]
        date_str = qlooks_df[img_nr].split('_')[5]
        fdate = datetime.datetime.strptime(date_str, '%Y%m%d')
        fdate_str = fdate.strftime('%d.%m.%Y')
        
        #Read and Plot single Image
        image = plt.imread(img)
        fig, ax = plt.subplots(figsize=figsize)
        ax.imshow(image)
        ax.set_title(f'Nr.: {img_nr}\nDate: {fdate_str}')
        plt.show()
        return image

    
def img_view_qlooks(path, img='', looks=6, figsize=(8,7), pol='VV'):
    '''
    Takes a path to a directory where only QLOOK images are and sorts them.
    Then the function plots 6 consecutive images based on the index number.
    Note that the QLOOK images should have shapes like (1000,1000), indicating
    an RGB image and values that are supposed to be np.nan are zeros.
    It is assumed that the path and filenames look similar to the following:
    
    Path: 'data/sentinel1/preprocessed/EU010M/E048N015T1/sig0/qlooks/'
    File: 'Q20170101_165830--_SIG0-----_S1AIWGRDH1VHA_044_A0105_EU010M_E048N015T1.tif'
    
    
    Parameters:
    -----------
    path: string with path to QLOOK Images
    img: string that, when empyt lets the user choose an input between 0 and
        len(os.listdir(path)) minus looks
        if not empty shows image with according index number
    looks: number of axis that shall be plotted. Must be multiple of 3
    figsize: sets the figuresize
    pol: Polarisation of radar data. Is either 'VV' or 'VH'
    
    
    Returns:
    --------
    image: as np.array()
    
    '''
    #Sort files in directory(path)
    qlooks = sorted(os.listdir(path))
    
    #Check for '.ipynb_checkpoints' remove them, and convert to Dataframe
    for elem in qlooks:
        if elem == '.ipynb_checkpoints':
            qlooks.remove(elem)             
        elif ''.join(list(elem.split('_')[3])[10:12])!=pol:
            qlooks.remove(elem)

    qlooks_df = pd.Series(qlooks)
    
    #Multiple Images
    if img=='':
        #Ask for Index Input
        img_nr = int(input(f'Choose Image Number (0-{len(qlooks_df)-6}):'))
        views = list(range(looks))
        
        #Plot of the axis
        fig, ax = plt.subplots(int(looks/3),3, figsize=figsize)
        for ax, idx in zip(ax.ravel(), views):
            #Extract Data
            date_str = qlooks_df[img_nr+idx].split('_')[0].lstrip('Q')
            fdate = datetime.datetime.strptime(date_str, '%Y%m%d')
            fdate_str = fdate.strftime('%d.%m.%Y')
            img = path + '/' + qlooks_df[img_nr+idx]
            qlook_str = qlooks_df[img_nr+idx].lstrip('Q')
            qlook_str = qlook_str.replace('-','')
            qlook_str = qlook_str.split('_')
            orbit = qlook_str[4]
            zeile = list(qlook_str[3])
            pol = ''.join(zeile[10:12])
            ad = ''.join(zeile[12:])

            #Read and plot Image and calculate Coverage
            image = plt.imread(img)
            cov = coverage(image)
            ax.imshow(image)
            ax.set_title(f'Nr.: {img_nr+idx}\nDate: {fdate_str}\nOrbit: {orbit} {ad} - {pol}\nCov: {cov}')
        plt.show()
        
    #Single Image
    else:
        #Get Index Number from String
        img_nr = int(img)
        print(f'Image Nr.: {img_nr}')
        
        #Extract Data
        img = path + '/' + qlooks_df[img_nr]
        date_str = qlooks_df[img_nr].split('_')[0].lstrip('Q')
        fdate = datetime.datetime.strptime(date_str, '%Y%m%d')
        fdate_str = fdate.strftime('%d.%m.%Y')
        qlook_str = qlooks_df[img_nr].lstrip('Q')
        qlook_str = qlook_str.replace('-','')
        qlook_str = qlook_str.split('_')
        orbit = qlook_str[4]
        zeile = list(qlook_str[3])
        pol = ''.join(zeile[10:12])
        ad = ''.join(zeile[12:])
            
        #Read and plot Image and calculate Coverage
        image = plt.imread(img)
        cov = coverage(image)
        fig, ax = plt.subplots(figsize=figsize)
        ax.imshow(image)
        ax.set_title(f'Nr.: {img_nr}\nDate: {fdate_str}\nOrbit: {orbit} {ad} - {pol}\nCov: {cov}')
        plt.show()
        return image
        
        
def quicklook(path:str, tile='', img = '', looks=6, figsize=(9,8), pol='VV'):
    '''
    Takes a path, like the following two examples, to a directory with the tiles
    and lets the user choose oneby its index number.
    
    Qlooks: 'data/sentinel1/preprocessed/EU010M/'
    QTCI: 'data/sentinel2/L2A/EU010M/'
    
    The further Folderstructure should look like the following two examples.
    
    Qlooks: 'data/sentinel1/preprocessed/EU010M/E048N015T1/sig0/qlooks/'
    QTCI: 'data/sentinel2/L2A/EU010M/E048N015T1/qtci/'
    
    
    Example:
    --------
    image = quicklook(path, tile='', img='', looks=6, figsize=(9,7))
    
    
    Parameters:
    -----------
    path: string with path to Tiles
    tile: index number of tile, when empyt lets the user choose an index number
    img:string that, when empyt lets the user choose an input between 0 and
        len(os.listdir(path)) minus looks
        if not empty shows image with according index number
    looks: number of axis that shall be plotted. Must be multiple of 3
    figsize: sets the figuresize
    pol: Polarisation of radar data. Is either 'VV' or 'VH'
    
    
    Returns:
    --------
    image: as np.array()
    
    '''
    #Sort and list Tiles and save as Dataframe
    Tiles = sorted(os.listdir(path))
    tiles_df = pd.Series(Tiles)
    
    #Ask for Tile then plot images
    if tile=='':
        #Print List of Tilenames and Index to choose from
        print('Idx  Tile')
        print(tiles_df, '\n')
        
        #Ask for input and get the chosen Tile string
        tile = int(input(f'Choose Tile (0-{len(tiles_df)-1}):'))
        tile_str = Tiles[tile]
        print('\tTile: ',tile_str)
        
        #Create Paths for either QTCI or Qlooks as assumed
        ql_path_qtci = '/'.join([path, tile_str, 'qtci'])
        ql_path_qlooks = '/'.join([path, tile_str, 'sig0/qlooks'])
        
        #Check which of the paths actually exists and plot images
        if os.path.exists(ql_path_qtci)==True:
            image = img_view_qtci(ql_path_qtci, img, looks = looks, figsize=figsize)
            return image
        elif os.path.exists(ql_path_qlooks)==True:
            image = img_view_qlooks(ql_path_qlooks, img, looks = looks, figsize=figsize, pol=pol)
            return image
        else:
            raise ValueError
            
    #Don't ask for Tile, only plot images
    else:
        #Convert Tileindex string to integer and get Tilename
        tile = int(tile)
        print('Tile: ',Tiles[tile])
        tile_str = Tiles[tile]
        
        #Create Paths for either QTCI or Qlooks as assumed
        ql_path_qtci = '/'.join([path, tile_str, 'qtci'])
        ql_path_qlooks = '/'.join([path, tile_str, 'sig0/qlooks'])
        
        #Check which of the paths actually exists and plot images
        if os.path.exists(ql_path_qtci)==True:
            image = img_view_qtci(ql_path_qtci, img, looks = looks, figsize=figsize)
            return image
        elif os.path.exists(ql_path_qlooks)==True:
            image = img_view_qlooks(ql_path_qlooks, img, looks = looks, figsize=figsize, pol=pol)
            return image
        else:
            raise ValueError