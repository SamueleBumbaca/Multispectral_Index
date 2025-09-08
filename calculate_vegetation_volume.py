"""
Vegetation Volume Calculator

This script calculates vegetation volume per plot using DEMs and NDVI data.
It creates vegetation masks based on NDVI thresholds and computes volume
differences relative to bare ground height within each polygon.
"""

import os
import sys
from pathlib import Path
import numpy as np
import rasterio
from rasterio.mask import mask
from rasterio.warp import reproject, Resampling
import geopandas as gpd
import pandas as pd
from typing import Tuple, Dict
import warnings

# Add src directory to path for imports
src_dir = Path(__file__).parent / "src"
sys.path.insert(0, str(src_dir))

from utils import ensure_directory_exists

warnings.filterwarnings('ignore', category=UserWarning)


def clip_raster_to_shapefile(raster_path: str, shapefile_path: str) -> Tuple[np.ndarray, rasterio.transform.Affine, rasterio.crs.CRS]:
    """
    Clip a raster to the extent of a shapefile.
    
    Args:
        raster_path: Path to raster file
        shapefile_path: Path to shapefile
    
    Returns:
        Tuple of (clipped_array, transform, crs)
    """
    # Read shapefile
    gdf = gpd.read_file(shapefile_path)
    
    # Read and clip raster
    with rasterio.open(raster_path) as src:
        # Ensure shapefile is in same CRS as raster
        if gdf.crs != src.crs:
            gdf = gdf.to_crs(src.crs)
        
        # Clip raster to shapefile bounds
        clipped_data, clipped_transform = mask(src, gdf.geometry, crop=True, nodata=np.nan)
        
        return clipped_data[0], clipped_transform, src.crs


def resample_raster_to_match(source_array: np.ndarray, source_transform: rasterio.transform.Affine,
                           target_transform: rasterio.transform.Affine, target_shape: Tuple[int, int],
                           source_crs: rasterio.crs.CRS) -> np.ndarray:
    """
    Resample a raster array to match another raster's resolution and extent.
    
    Args:
        source_array: Source raster array
        source_transform: Source raster transform
        target_transform: Target raster transform
        target_shape: Target raster shape (height, width)
        source_crs: Source raster CRS
    
    Returns:
        Resampled array
    """
    # Create destination array
    destination = np.empty(target_shape, dtype=source_array.dtype)
    
    # Reproject/resample
    reproject(
        source_array,
        destination,
        src_transform=source_transform,
        src_crs=source_crs,
        dst_transform=target_transform,
        dst_crs=source_crs,
        resampling=Resampling.bilinear
    )
    
    return destination


def create_vegetation_mask(ndvi_array: np.ndarray, threshold: float = 0.3) -> np.ndarray:
    """
    Create a binary vegetation mask from NDVI data.
    
    Args:
        ndvi_array: NDVI data array
        threshold: NDVI threshold for vegetation (default: 0.3)
    
    Returns:
        Binary mask (1 = vegetation, 0 = no vegetation)
    """
    # Handle nodata values
    mask = np.isfinite(ndvi_array) & (ndvi_array > threshold)
    return mask.astype(np.uint8)


def calculate_polygon_volume(dem_array: np.ndarray, ndvi_array: np.ndarray, 
                           polygon_mask: np.ndarray, pixel_area: float,
                           ndvi_threshold: float = 0.3) -> Dict[str, float]:
    """
    Calculate vegetation volume for a single polygon.
    
    Args:
        dem_array: DEM data array
        ndvi_array: NDVI data array
        polygon_mask: Boolean mask for the polygon
        pixel_area: Area of each pixel in square meters
        ndvi_threshold: NDVI threshold for vegetation
    
    Returns:
        Dictionary with volume calculation results
    """
    # Create vegetation mask
    veg_mask = create_vegetation_mask(ndvi_array, ndvi_threshold)
    
    # Combine polygon and vegetation masks
    polygon_area = polygon_mask.astype(bool)
    veg_area = polygon_area & (veg_mask == 1)
    bare_area = polygon_area & (veg_mask == 0)
    
    # Check if we have valid data
    if not np.any(polygon_area) or not np.any(bare_area):
        return {
            'volume': 0.0,
            'mean_bare_height': np.nan,
            'veg_pixel_count': 0,
            'bare_pixel_count': 0,
            'total_pixel_count': 0
        }
    
    # Get DEM values within polygon
    dem_polygon = dem_array[polygon_area]
    dem_veg = dem_array[veg_area] if np.any(veg_area) else np.array([])
    dem_bare = dem_array[bare_area]
    
    # Remove invalid values
    dem_polygon = dem_polygon[np.isfinite(dem_polygon)]
    dem_veg = dem_veg[np.isfinite(dem_veg)] if len(dem_veg) > 0 else np.array([])
    dem_bare = dem_bare[np.isfinite(dem_bare)]
    
    if len(dem_bare) == 0:
        return {
            'volume': 0.0,
            'mean_bare_height': np.nan,
            'veg_pixel_count': len(dem_veg),
            'bare_pixel_count': 0,
            'total_pixel_count': len(dem_polygon)
        }
    
    # Calculate mean bare ground height
    mean_bare_height = np.mean(dem_bare)
    
    # Calculate volume (height differences for vegetation pixels)
    if len(dem_veg) > 0:
        height_differences = dem_veg - mean_bare_height
        # Only count positive height differences (vegetation above ground)
        positive_differences = height_differences[height_differences > 0]
        volume = np.sum(positive_differences) * pixel_area
    else:
        volume = 0.0
    
    return {
        'volume': volume,
        'mean_bare_height': mean_bare_height,
        'veg_pixel_count': len(dem_veg),
        'bare_pixel_count': len(dem_bare),
        'total_pixel_count': len(dem_polygon)
    }


def process_date(dem_path: str, ndvi_path: str, shapefile_path: str, date: str) -> pd.DataFrame:
    """
    Process one date (DEM + NDVI combination).
    
    Args:
        dem_path: Path to DEM file
        ndvi_path: Path to NDVI file
        shapefile_path: Path to shapefile
        date: Date string for labeling
    
    Returns:
        DataFrame with volume results
    """
    print(f"\nProcessing date: {date}")
    print(f"  DEM: {os.path.basename(dem_path)}")
    print(f"  NDVI: {os.path.basename(ndvi_path)}")
    
    # Load shapefile
    gdf = gpd.read_file(shapefile_path)
    print(f"  Loaded {len(gdf)} polygons from shapefile")
    
    # Clip both rasters to shapefile extent
    print("  Clipping DEM to shapefile extent...")
    dem_array, dem_transform, dem_crs = clip_raster_to_shapefile(dem_path, shapefile_path)
    
    print("  Clipping NDVI to shapefile extent...")
    ndvi_array, ndvi_transform, ndvi_crs = clip_raster_to_shapefile(ndvi_path, shapefile_path)
    
    # Check if resampling is needed (different resolutions)
    dem_res = (abs(dem_transform[0]), abs(dem_transform[4]))
    ndvi_res = (abs(ndvi_transform[0]), abs(ndvi_transform[4]))
    
    print(f"  DEM resolution: {dem_res}")
    print(f"  NDVI resolution: {ndvi_res}")
    
    # Resample NDVI to match DEM resolution (use coarser resolution)
    if dem_res != ndvi_res:
        print("  Resampling NDVI to match DEM resolution...")
        ndvi_resampled = resample_raster_to_match(
            ndvi_array, ndvi_transform,
            dem_transform, dem_array.shape,
            ndvi_crs
        )
    else:
        ndvi_resampled = ndvi_array
    
    # Calculate pixel area
    pixel_area = abs(dem_transform[0] * dem_transform[4])
    print(f"  Pixel area: {pixel_area:.6f} m²")
    
    # Process each polygon
    results = []
    
    for idx, row in gdf.iterrows():
        print(f"    Processing polygon {idx + 1}/{len(gdf)} (Thesis: {row['Thesis']}, Block: {row['Block']}, Plot: {row['Plot']})")
        
        # Create polygon mask
        with rasterio.open(dem_path) as src:
            # Ensure same CRS
            if gdf.crs != src.crs:
                geom_proj = gpd.GeoSeries([row.geometry], crs=gdf.crs).to_crs(src.crs)
                geom = geom_proj.iloc[0]
            else:
                geom = row.geometry
            
            # Create mask for this polygon
            try:
                poly_mask_full, _ = mask(src, [geom], crop=False, nodata=0, filled=True)
                
                # Crop the mask to match our clipped arrays
                # Get the window that corresponds to our clipped data
                from rasterio.windows import from_bounds
                bounds = rasterio.transform.array_bounds(dem_array.shape[0], dem_array.shape[1], dem_transform)
                window = from_bounds(*bounds, src.transform)
                
                # Extract the corresponding part of the mask
                row_start = int(window.row_off)
                row_end = min(int(window.row_off + window.height), poly_mask_full.shape[1])
                col_start = int(window.col_off)
                col_end = min(int(window.col_off + window.width), poly_mask_full.shape[2])
                
                poly_mask = poly_mask_full[0][row_start:row_end, col_start:col_end]
                
                # Ensure mask has the same shape as our arrays by padding or cropping
                if poly_mask.shape != dem_array.shape:
                    # Create a new mask with the correct shape
                    corrected_mask = np.zeros(dem_array.shape, dtype=poly_mask.dtype)
                    
                    # Calculate the overlap region
                    h_min = min(poly_mask.shape[0], dem_array.shape[0])
                    w_min = min(poly_mask.shape[1], dem_array.shape[1])
                    
                    # Copy the overlapping region
                    corrected_mask[:h_min, :w_min] = poly_mask[:h_min, :w_min]
                    poly_mask = corrected_mask
                
            except Exception as e:
                print(f"      Error creating mask for polygon {idx}: {e}")
                continue
        
        # Calculate volume for this polygon
        volume_result = calculate_polygon_volume(
            dem_array, ndvi_resampled, poly_mask, pixel_area
        )
        
        # Store results
        results.append({
            'date': date,
            'Thesis': row['Thesis'],
            'Block': row['Block'],
            'Plot': row['Plot'],
            'volume': volume_result['volume'],
            'mean_bare_height': volume_result['mean_bare_height'],
            'veg_pixel_count': volume_result['veg_pixel_count'],
            'bare_pixel_count': volume_result['bare_pixel_count'],
            'total_pixel_count': volume_result['total_pixel_count']
        })
        
        print(f"      Volume: {volume_result['volume']:.3f} m³")
    
    return pd.DataFrame(results)


def main():
    """Main processing function."""
    
    print("=== VEGETATION VOLUME CALCULATOR ===")
    
    # Define file paths
    project_root = Path(__file__).parent
    data_dir = project_root / "data"
    outputs_dir = project_root / "outputs"
    
    # Ensure output directory exists
    ensure_directory_exists(str(outputs_dir))
    
    # Define data files
    data_mapping = [
        {
            'date': '20250702',
            'dem': str(data_dir / '4165_C_20250702_DEM.tif'),
            'ndvi': str(project_root / 'outputs' / 'indices' / '4165_C_SAGIT25_1_NDVI.tif')
        },
        {
            'date': '20250714', 
            'dem': str(data_dir / '4165_C_20250714_DEM.tif'),
            'ndvi': str(project_root / 'outputs' / 'indices' / '4165_C_SAGIT25_2_NDVI.tif')
        }
    ]
    
    shapefile_path = str(data_dir / 'TrialDesign.shp')
    
    # Check that all files exist
    all_files = [shapefile_path]
    for mapping in data_mapping:
        all_files.extend([mapping['dem'], mapping['ndvi']])
    
    missing_files = [f for f in all_files if not os.path.exists(f)]
    if missing_files:
        print(f"Error: Missing files: {missing_files}")
        return
    
    print(f"Processing {len(data_mapping)} dates with DEM and NDVI data")
    
    # Process each date
    all_results = []
    
    for mapping in data_mapping:
        try:
            date_results = process_date(
                mapping['dem'],
                mapping['ndvi'], 
                shapefile_path,
                mapping['date']
            )
            
            if not date_results.empty:
                all_results.append(date_results)
                print(f"  ✓ Processed {len(date_results)} polygons for date {mapping['date']}")
            else:
                print(f"  ✗ No results for date {mapping['date']}")
                
        except Exception as e:
            print(f"  ✗ Error processing date {mapping['date']}: {e}")
            continue
    
    if not all_results:
        print("No results generated!")
        return
    
    # Combine all results
    combined_results = pd.concat(all_results, ignore_index=True)
    
    # Create output for Excel (main columns)
    export_df = combined_results[['date', 'Thesis', 'Block', 'Plot', 'volume']].copy()
    
    # Sort results
    export_df = export_df.sort_values(['date', 'Thesis', 'Block', 'Plot']).reset_index(drop=True)
    
    # Save to Excel
    excel_output_path = outputs_dir / "vegetation_volume_results.xlsx"
    
    with pd.ExcelWriter(str(excel_output_path), engine='openpyxl') as writer:
        # Main results
        export_df.to_excel(writer, sheet_name='Volume_Results', index=False)
        
        # Detailed results with additional metrics
        combined_results.to_excel(writer, sheet_name='Detailed_Results', index=False)
        
        # Summary statistics
        summary_stats = export_df.groupby(['date'])['volume'].agg([
            'count', 'sum', 'mean', 'std', 'min', 'max'
        ]).round(4)
        summary_stats.to_excel(writer, sheet_name='Summary_Statistics')
    
    # Print final summary
    print(f"\n{'='*60}")
    print("VOLUME CALCULATION COMPLETE!")
    print(f"{'='*60}")
    print(f"Total records: {len(export_df)}")
    print(f"Dates processed: {sorted(export_df['date'].unique())}")
    print(f"Results saved to: {excel_output_path}")
    
    # Show sample results
    print(f"\nSample results (first 10 rows):")
    print(export_df.head(10).to_string(index=False))
    
    # Show summary by date
    print(f"\nVolume summary by date:")
    date_summary = export_df.groupby('date')['volume'].agg(['count', 'sum', 'mean']).round(3)
    print(date_summary.to_string())
    
    print(f"\n{'='*60}")


if __name__ == "__main__":
    main()
