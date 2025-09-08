"""
Diagnostic script to check CRS alignment and NDVI value extraction issues.

This script investigates why zonal statistics might be returning negative NDVI values
when the NDVI rasters contain positive values.
"""

import numpy as np
import rasterio
import geopandas as gpd
from rasterstats import zonal_stats
import matplotlib.pyplot as plt
from pathlib import Path


def check_ndvi_values():
    """Check NDVI values in the raster files."""
    
    print("=== CHECKING NDVI VALUES IN RASTER FILES ===")
    
    # Define paths
    project_root = Path(__file__).parent
    ndvi_files = [
        project_root / 'outputs' / 'indices' / '4165_C_SAGIT25_1_NDVI.tif',
        project_root / 'outputs' / 'indices' / '4165_C_SAGIT25_2_NDVI.tif'
    ]
    
    for ndvi_file in ndvi_files:
        print(f"\n{ndvi_file.name}:")
        
        with rasterio.open(ndvi_file) as src:
            # Read full array
            ndvi_array = src.read(1)
            
            # Get statistics
            valid_mask = np.isfinite(ndvi_array) & (ndvi_array != -9999)
            valid_values = ndvi_array[valid_mask]
            
            print(f"  Total pixels: {ndvi_array.size:,}")
            print(f"  Valid pixels: {np.sum(valid_mask):,}")
            print(f"  NoData pixels: {np.sum(~valid_mask):,}")
            print(f"  Min value: {np.min(valid_values):.4f}")
            print(f"  Max value: {np.max(valid_values):.4f}")
            print(f"  Mean value: {np.mean(valid_values):.4f}")
            print(f"  Std value: {np.std(valid_values):.4f}")
            
            # Check distribution
            positive_count = np.sum(valid_values > 0)
            negative_count = np.sum(valid_values < 0)
            zero_count = np.sum(valid_values == 0)
            
            print(f"  Positive values: {positive_count:,} ({positive_count/len(valid_values)*100:.1f}%)")
            print(f"  Negative values: {negative_count:,} ({negative_count/len(valid_values)*100:.1f}%)")
            print(f"  Zero values: {zero_count:,} ({zero_count/len(valid_values)*100:.1f}%)")
            
            # Check values > 0.3 (vegetation threshold)
            veg_count = np.sum(valid_values > 0.3)
            print(f"  Values > 0.3: {veg_count:,} ({veg_count/len(valid_values)*100:.1f}%)")


def check_crs_alignment():
    """Check CRS alignment between rasters and shapefile."""
    
    print("\n=== CHECKING CRS ALIGNMENT ===")
    
    # Define paths
    project_root = Path(__file__).parent
    shapefile_path = project_root / 'data' / 'TrialDesign.shp'
    ndvi_files = [
        project_root / 'outputs' / 'indices' / '4165_C_SAGIT25_1_NDVI.tif',
        project_root / 'outputs' / 'indices' / '4165_C_SAGIT25_2_NDVI.tif'
    ]
    
    # Load shapefile
    gdf = gpd.read_file(shapefile_path)
    print(f"\nShapefile:")
    print(f"  CRS: {gdf.crs}")
    print(f"  Bounds: {gdf.total_bounds}")
    print(f"  Number of polygons: {len(gdf)}")
    
    # Check each NDVI file
    for ndvi_file in ndvi_files:
        print(f"\n{ndvi_file.name}:")
        
        with rasterio.open(ndvi_file) as src:
            print(f"  CRS: {src.crs}")
            print(f"  Bounds: {src.bounds}")
            print(f"  Transform: {src.transform}")
            
            # Check if CRS match
            if gdf.crs == src.crs:
                print("  ✓ CRS match")
            else:
                print(f"  ✗ CRS mismatch! Shapefile: {gdf.crs}, Raster: {src.crs}")
            
            # Check spatial overlap
            shp_bounds = gdf.total_bounds
            raster_bounds = src.bounds
            
            overlap_x = (min(shp_bounds[2], raster_bounds[2]) - max(shp_bounds[0], raster_bounds[0])) > 0
            overlap_y = (min(shp_bounds[3], raster_bounds[3]) - max(shp_bounds[1], raster_bounds[1])) > 0
            
            if overlap_x and overlap_y:
                print("  ✓ Spatial overlap exists")
            else:
                print("  ✗ No spatial overlap!")


def test_zonal_stats_extraction():
    """Test zonal statistics extraction and compare with direct sampling."""
    
    print("\n=== TESTING ZONAL STATISTICS EXTRACTION ===")
    
    # Define paths
    project_root = Path(__file__).parent
    shapefile_path = project_root / 'data' / 'TrialDesign.shp'
    ndvi_file = project_root / 'outputs' / 'indices' / '4165_C_SAGIT25_1_NDVI.tif'
    
    # Load shapefile
    gdf = gpd.read_file(shapefile_path)
    
    # Test with first polygon
    test_polygon = gdf.iloc[0:1]  # First polygon only
    print(f"\nTesting with polygon: Thesis={test_polygon.iloc[0]['Thesis']}, Block={test_polygon.iloc[0]['Block']}, Plot={test_polygon.iloc[0]['Plot']}")
    
    # Extract using rasterstats
    stats = zonal_stats(
        test_polygon.geometry,
        str(ndvi_file),
        stats=['count', 'mean', 'min', 'max', 'std'],
        nodata=-9999
    )
    
    print(f"\nRasterstats results:")
    for key, value in stats[0].items():
        print(f"  {key}: {value}")
    
    # Manual extraction for comparison
    print(f"\nManual extraction for comparison:")
    
    with rasterio.open(ndvi_file) as src:
        # Ensure same CRS
        if test_polygon.crs != src.crs:
            test_polygon_proj = test_polygon.to_crs(src.crs)
        else:
            test_polygon_proj = test_polygon
        
        # Extract values using rasterio mask
        from rasterio.mask import mask
        try:
            masked_data, masked_transform = mask(src, test_polygon_proj.geometry, crop=True, nodata=np.nan)
            polygon_values = masked_data[0]
            
            # Remove nodata values
            valid_mask = np.isfinite(polygon_values) & (polygon_values != -9999)
            valid_values = polygon_values[valid_mask]
            
            if len(valid_values) > 0:
                print(f"  Manual count: {len(valid_values)}")
                print(f"  Manual mean: {np.mean(valid_values):.6f}")
                print(f"  Manual min: {np.min(valid_values):.6f}")
                print(f"  Manual max: {np.max(valid_values):.6f}")
                print(f"  Manual std: {np.std(valid_values):.6f}")
                
                # Check value distribution
                positive_count = np.sum(valid_values > 0)
                negative_count = np.sum(valid_values < 0)
                print(f"  Positive values: {positive_count} ({positive_count/len(valid_values)*100:.1f}%)")
                print(f"  Negative values: {negative_count} ({negative_count/len(valid_values)*100:.1f}%)")
            else:
                print("  No valid values found in manual extraction!")
                
        except Exception as e:
            print(f"  Manual extraction failed: {e}")


def sample_pixel_values():
    """Sample pixel values from different locations in the NDVI rasters."""
    
    print("\n=== SAMPLING PIXEL VALUES ===")
    
    # Define paths
    project_root = Path(__file__).parent
    ndvi_files = [
        project_root / 'outputs' / 'indices' / '4165_C_SAGIT25_1_NDVI.tif',
        project_root / 'outputs' / 'indices' / '4165_C_SAGIT25_2_NDVI.tif'
    ]
    
    for ndvi_file in ndvi_files:
        print(f"\n{ndvi_file.name}:")
        
        with rasterio.open(ndvi_file) as src:
            # Sample from center and corners
            height, width = src.shape
            sample_points = [
                (height//4, width//4),      # Upper left quadrant
                (height//4, 3*width//4),    # Upper right quadrant
                (3*height//4, width//4),    # Lower left quadrant
                (3*height//4, 3*width//4),  # Lower right quadrant
                (height//2, width//2),      # Center
            ]
            
            ndvi_array = src.read(1)
            
            for i, (row, col) in enumerate(sample_points):
                value = ndvi_array[row, col]
                print(f"  Sample {i+1} (row={row}, col={col}): {value:.6f}")


def main():
    """Run all diagnostic tests."""
    
    print("NDVI EXTRACTION DIAGNOSTIC TOOL")
    print("=" * 50)
    
    try:
        check_ndvi_values()
        check_crs_alignment()
        test_zonal_stats_extraction()
        sample_pixel_values()
        
        print(f"\n{'='*50}")
        print("DIAGNOSTIC COMPLETE")
        print("=" * 50)
        
    except Exception as e:
        print(f"Error during diagnostics: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    main()
