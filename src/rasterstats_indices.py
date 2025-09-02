"""
Efficient multispectral index calculation using rasterstats.

This module uses rasterstats for memory-efficient processing of large TIFF files
by calculating indices directly during zonal statistics extraction.
"""

import os
import tempfile
import numpy as np
import rasterio
import geopandas as gpd
import pandas as pd
from rasterstats import zonal_stats
from typing import List, Dict
import warnings

# Suppress divide by zero warnings
warnings.filterwarnings('ignore', category=RuntimeWarning)


def calculate_band_based_index(tiff_path: str, index_name: str, output_path: str):
    """
    Calculate a vegetation index and save it as a GeoTIFF using chunked processing.
    
    Args:
        tiff_path: Path to input multispectral TIFF file
        index_name: Name of the vegetation index to calculate
        output_path: Path for output index TIFF file
    """
    with rasterio.open(tiff_path) as src:
        # Set up output profile
        profile = src.profile.copy()
        profile.update({
            'dtype': rasterio.float32,
            'count': 1,
            'compress': 'lzw',
            'nodata': -9999
        })
        
        # Process in chunks to manage memory
        chunk_size = 2048  # 2048x2048 pixel chunks
        
        with rasterio.open(output_path, 'w', **profile) as dst:
            for i in range(0, src.height, chunk_size):
                for j in range(0, src.width, chunk_size):
                    # Define window
                    window = rasterio.windows.Window(
                        j, i,
                        min(chunk_size, src.width - j),
                        min(chunk_size, src.height - i)
                    )
                    
                    # Read required bands for this chunk
                    blue = src.read(1, window=window).astype(np.float32)
                    green = src.read(2, window=window).astype(np.float32)
                    red = src.read(3, window=window).astype(np.float32)
                    rededge = src.read(6, window=window).astype(np.float32)
                    nir = src.read(7, window=window).astype(np.float32)
                    
                    # Calculate index for this chunk
                    if index_name == 'NDVI':
                        index_array = safe_divide(nir - red, nir + red)
                    elif index_name == 'NDRE':
                        index_array = safe_divide(nir - rededge, nir + rededge)
                    elif index_name == 'GNDVI':
                        index_array = safe_divide(nir - green, nir + green)
                    elif index_name == 'SAVI':
                        index_array = safe_divide((nir - red) * 1.5, nir + red + 0.5)
                    elif index_name == 'EVI':
                        numerator = 2.5 * (nir - red)
                        denominator = nir + 6 * red - 7.5 * blue + 1
                        index_array = safe_divide(numerator, denominator)
                    elif index_name == 'MSAVI':
                        term1 = 2 * nir + 1
                        term2 = np.sqrt(np.maximum(0, term1**2 - 8 * (nir - red)))
                        index_array = (term1 - term2) / 2
                    elif index_name == 'OSAVI':
                        index_array = safe_divide(nir - red, nir + red + 0.16)
                    elif index_name == 'MCARI':
                        term1 = rededge - red
                        term2 = 0.2 * (rededge - green)
                        term3 = safe_divide(rededge, red)
                        index_array = (term1 - term2) * term3
                    elif index_name == 'TCARI':
                        term1 = rededge - red
                        term2 = 0.2 * (rededge - green)
                        term3 = safe_divide(rededge, red)
                        index_array = 3 * (term1 - term2 * term3)
                    elif index_name == 'CIgreen':
                        index_array = safe_divide(nir, green) - 1
                    elif index_name == 'CIrededge':
                        index_array = safe_divide(nir, rededge) - 1
                    else:
                        raise ValueError(f"Unknown index: {index_name}")
                    
                    # Set nodata values
                    index_array[~np.isfinite(index_array)] = -9999
                    
                    # Write chunk to output
                    dst.write(index_array, 1, window=window)


def safe_divide(numerator: np.ndarray, denominator: np.ndarray) -> np.ndarray:
    """Safely divide arrays, handling division by zero."""
    with np.errstate(divide='ignore', invalid='ignore'):
        result = np.divide(numerator, denominator)
        result[~np.isfinite(result)] = 0
        return result


def calculate_zonal_stats_for_index(tiff_path: str, shapefile_path: str, 
                                  index_name: str, temp_dir: str = None) -> pd.DataFrame:
    """
    Calculate zonal statistics for a vegetation index.
    
    Args:
        tiff_path: Path to input multispectral TIFF file
        shapefile_path: Path to polygon shapefile
        index_name: Name of vegetation index to calculate
        temp_dir: Directory for temporary files (optional)
    
    Returns:
        DataFrame with polygon attributes and zonal statistics
    """
    # Create temporary file for the index
    if temp_dir:
        os.makedirs(temp_dir, exist_ok=True)
        temp_fd, temp_index_path = tempfile.mkstemp(suffix=f'_{index_name}.tif', dir=temp_dir)
        os.close(temp_fd)
    else:
        temp_fd, temp_index_path = tempfile.mkstemp(suffix=f'_{index_name}.tif')
        os.close(temp_fd)
    
    try:
        print(f"    Calculating {index_name}...")
        
        # Calculate and save index
        calculate_band_based_index(tiff_path, index_name, temp_index_path)
        
        # Read shapefile
        gdf = gpd.read_file(shapefile_path)
        
        # Extract zonal statistics
        stats = zonal_stats(
            gdf.geometry,
            temp_index_path,
            stats=['mean', 'std', 'min', 'max', 'count'],
            geojson_out=False,
            nodata=-9999
        )
        
        # Combine with polygon attributes
        result_df = pd.concat([gdf.reset_index(drop=True), pd.DataFrame(stats)], axis=1)
        result_df['tif_file'] = os.path.basename(tiff_path)
        result_df['index_name'] = index_name
        
        print(f"    ✓ {index_name} completed")
        return result_df
        
    finally:
        # Clean up temporary file
        if os.path.exists(temp_index_path):
            os.unlink(temp_index_path)


def process_all_indices_for_tiff(tiff_path: str, shapefile_path: str, 
                                indices_list: List[str] = None) -> pd.DataFrame:
    """
    Process all vegetation indices for a TIFF file using zonal statistics.
    
    Args:
        tiff_path: Path to input multispectral TIFF file
        shapefile_path: Path to polygon shapefile
        indices_list: List of indices to calculate (optional)
    
    Returns:
        Combined DataFrame with all results
    """
    if indices_list is None:
        indices_list = [
            'NDVI', 'NDRE', 'GNDVI', 'SAVI', 'EVI', 'MSAVI',
            'OSAVI', 'MCARI', 'TCARI', 'CIgreen', 'CIrededge'
        ]
    
    print(f"\nProcessing {os.path.basename(tiff_path)} with {len(indices_list)} indices...")
    
    all_results = []
    
    for index_name in indices_list:
        try:
            result_df = calculate_zonal_stats_for_index(tiff_path, shapefile_path, index_name)
            if not result_df.empty:
                all_results.append(result_df)
        except Exception as e:
            print(f"    ✗ Error calculating {index_name}: {e}")
            continue
    
    if all_results:
        combined_df = pd.concat(all_results, ignore_index=True)
        print(f"✓ Completed {os.path.basename(tiff_path)}: {len(all_results)} indices processed")
        return combined_df
    else:
        print(f"✗ No indices calculated for {os.path.basename(tiff_path)}")
        return pd.DataFrame()


def save_individual_index_files(tiff_path: str, output_dir: str, 
                               indices_list: List[str] = None) -> List[str]:
    """
    Calculate and save individual index files (optional for visualization).
    
    Args:
        tiff_path: Path to input multispectral TIFF file
        output_dir: Directory to save index files
        indices_list: List of indices to calculate (optional)
    
    Returns:
        List of paths to created index files
    """
    if indices_list is None:
        indices_list = [
            'NDVI', 'NDRE', 'GNDVI', 'SAVI', 'EVI', 'MSAVI',
            'OSAVI', 'MCARI', 'TCARI', 'CIgreen', 'CIrededge'
        ]
    
    os.makedirs(output_dir, exist_ok=True)
    created_files = []
    
    base_name = os.path.splitext(os.path.basename(tiff_path))[0]
    
    print(f"\nSaving individual index files for {base_name}...")
    
    for index_name in indices_list:
        try:
            output_path = os.path.join(output_dir, f"{base_name}_{index_name}.tif")
            calculate_band_based_index(tiff_path, index_name, output_path)
            created_files.append(output_path)
            print(f"    ✓ Saved {index_name}")
        except Exception as e:
            print(f"    ✗ Error saving {index_name}: {e}")
            continue
    
    return created_files
