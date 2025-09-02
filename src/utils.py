"""
Utility functions for the multispectral index calculator.

This module provides helper functions for file management, data validation,
and other common operations.
"""

import os
import glob
from typing import List, Tuple
import rasterio
import geopandas as gpd


def find_tiff_files(directory: str, pattern: str = "*.tif") -> List[str]:
    """
    Find all TIFF files in a directory matching a pattern.
    
    Args:
        directory: Directory to search in
        pattern: File pattern to match (default: "*.tif")
    
    Returns:
        List of full paths to matching TIFF files
    """
    search_pattern = os.path.join(directory, pattern)
    tiff_files = glob.glob(search_pattern)
    tiff_files.sort()  # Sort for consistent processing order
    return tiff_files


def find_shapefile(directory: str) -> str:
    """
    Find the first shapefile in a directory.
    
    Args:
        directory: Directory to search in
    
    Returns:
        Path to the shapefile
    
    Raises:
        FileNotFoundError: If no shapefile is found
    """
    shp_files = glob.glob(os.path.join(directory, "*.shp"))
    if not shp_files:
        raise FileNotFoundError(f"No shapefile found in {directory}")
    return shp_files[0]


def validate_tiff_bands(tiff_path: str, expected_bands: int = 8) -> bool:
    """
    Validate that a TIFF file has the expected number of bands.
    
    Args:
        tiff_path: Path to the TIFF file
        expected_bands: Expected number of bands (default: 8)
    
    Returns:
        True if validation passes, False otherwise
    """
    try:
        with rasterio.open(tiff_path) as src:
            if src.count != expected_bands:
                print(f"Warning: {tiff_path} has {src.count} bands, expected {expected_bands}")
                return False
            return True
    except Exception as e:
        print(f"Error reading {tiff_path}: {e}")
        return False


def validate_shapefile(shapefile_path: str, required_columns: List[str] = None) -> bool:
    """
    Validate that a shapefile has the required columns.
    
    Args:
        shapefile_path: Path to the shapefile
        required_columns: List of required column names (default: ['Thesis', 'Block', 'Plot'])
    
    Returns:
        True if validation passes, False otherwise
    """
    if required_columns is None:
        required_columns = ['Thesis', 'Block', 'Plot']
    
    try:
        gdf = gpd.read_file(shapefile_path)
        
        missing_columns = [col for col in required_columns if col not in gdf.columns]
        if missing_columns:
            print(f"Warning: Shapefile missing columns: {missing_columns}")
            print(f"Available columns: {list(gdf.columns)}")
            return False
        
        if len(gdf) == 0:
            print(f"Warning: Shapefile {shapefile_path} is empty")
            return False
        
        return True
        
    except Exception as e:
        print(f"Error reading shapefile {shapefile_path}: {e}")
        return False


def create_output_filename(tiff_path: str, index_name: str, output_dir: str) -> str:
    """
    Create an output filename for an index TIFF file.
    
    Args:
        tiff_path: Original TIFF file path
        index_name: Name of the calculated index
        output_dir: Output directory
    
    Returns:
        Full path for the output file
    """
    base_name = os.path.splitext(os.path.basename(tiff_path))[0]
    output_filename = f"{base_name}_{index_name}.tif"
    return os.path.join(output_dir, output_filename)


def check_crs_compatibility(tiff_path: str, shapefile_path: str) -> bool:
    """
    Check if TIFF and shapefile have compatible coordinate reference systems.
    
    Args:
        tiff_path: Path to the TIFF file
        shapefile_path: Path to the shapefile
    
    Returns:
        True if CRS are compatible, False otherwise
    """
    try:
        with rasterio.open(tiff_path) as tiff_src:
            tiff_crs = tiff_src.crs
        
        gdf = gpd.read_file(shapefile_path)
        shp_crs = gdf.crs
        
        if tiff_crs != shp_crs:
            print(f"Warning: CRS mismatch!")
            print(f"TIFF CRS: {tiff_crs}")
            print(f"Shapefile CRS: {shp_crs}")
            return False
        
        return True
        
    except Exception as e:
        print(f"Error checking CRS compatibility: {e}")
        return False


def get_tiff_info(tiff_path: str) -> dict:
    """
    Get information about a TIFF file.
    
    Args:
        tiff_path: Path to the TIFF file
    
    Returns:
        Dictionary with TIFF information
    """
    try:
        with rasterio.open(tiff_path) as src:
            info = {
                'path': tiff_path,
                'bands': src.count,
                'width': src.width,
                'height': src.height,
                'crs': str(src.crs),
                'dtype': str(src.dtypes[0]) if src.dtypes else 'unknown',
                'nodata': src.nodata,
                'bounds': src.bounds
            }
        return info
    except Exception as e:
        return {'path': tiff_path, 'error': str(e)}


def print_processing_summary(tiff_files: List[str], shapefile_path: str, 
                           output_dir: str, indices_calculated: List[str]):
    """
    Print a summary of the processing configuration.
    
    Args:
        tiff_files: List of TIFF files to process
        shapefile_path: Path to the shapefile
        output_dir: Output directory
        indices_calculated: List of indices that will be calculated
    """
    print("=" * 60)
    print("MULTISPECTRAL INDEX PROCESSING SUMMARY")
    print("=" * 60)
    print(f"Input TIFF files: {len(tiff_files)}")
    for tiff in tiff_files:
        print(f"  - {os.path.basename(tiff)}")
    
    print(f"\nShapefile: {os.path.basename(shapefile_path)}")
    print(f"Output directory: {output_dir}")
    print(f"\nIndices to calculate: {len(indices_calculated)}")
    for idx in indices_calculated:
        print(f"  - {idx}")
    
    total_outputs = len(tiff_files) * len(indices_calculated)
    print(f"\nTotal output files expected: {total_outputs}")
    print("=" * 60)


def ensure_directory_exists(directory: str) -> bool:
    """
    Ensure that a directory exists, create it if it doesn't.
    
    Args:
        directory: Directory path to check/create
    
    Returns:
        True if directory exists or was created successfully
    """
    try:
        os.makedirs(directory, exist_ok=True)
        return True
    except Exception as e:
        print(f"Error creating directory {directory}: {e}")
        return False


def check_memory_usage() -> float:
    """
    Check current memory usage percentage.
    
    Returns:
        Memory usage as percentage (0-100)
    """
    try:
        import psutil
        return psutil.virtual_memory().percent
    except ImportError:
        print("Warning: psutil not available, cannot check memory usage")
        return 0.0
