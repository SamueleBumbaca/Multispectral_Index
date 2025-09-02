"""
Main script for multispectral index calculation and zonal statistics extraction.

This script processes multispectral TIFF files to calculate vegetation indices
and extracts zonal statistics using polygon shapefiles.
"""

import os
import sys
import gc
import psutil
from pathlib import Path

# Add src directory to path for imports
src_dir = Path(__file__).parent
sys.path.insert(0, str(src_dir))

from multispectral_indices import MultispectralIndices, load_multispectral_bands, save_index_as_tiff
from zonal_stats import ZonalStatsExtractor, save_results_to_excel
from utils import (find_tiff_files, find_shapefile, validate_tiff_bands, 
                   validate_shapefile, create_output_filename, check_crs_compatibility,
                   print_processing_summary, ensure_directory_exists, get_tiff_info)


def check_memory_usage():
    """Check current memory usage and return percentage."""
    memory = psutil.virtual_memory()
    return memory.percent


def main():
    """Main processing function."""
    
    # Define paths
    project_root = Path(__file__).parent.parent
    data_dir = project_root / "data"
    outputs_dir = project_root / "outputs"
    indices_dir = outputs_dir / "indices"
    
    print("Starting Multispectral Index Calculator...")
    print(f"Project root: {project_root}")
    
    # Ensure output directories exist
    ensure_directory_exists(str(outputs_dir))
    ensure_directory_exists(str(indices_dir))
    
    # Find input files
    try:
        # Look for TIFF files in data directory first, then in project root
        tiff_files = find_tiff_files(str(data_dir))
        if not tiff_files:
            tiff_files = find_tiff_files(str(project_root))
        
        if not tiff_files:
            print("No TIFF files found!")
            return
        
        # Look for shapefile in data directory first, then in project root
        try:
            shapefile_path = find_shapefile(str(data_dir))
        except FileNotFoundError:
            shapefile_path = find_shapefile(str(project_root))
        
        print(f"Found {len(tiff_files)} TIFF files and shapefile: {os.path.basename(shapefile_path)}")
        
    except Exception as e:
        print(f"Error finding input files: {e}")
        return
    
    # Validate input files
    print("\nValidating input files...")
    valid_tiffs = []
    for tiff_path in tiff_files:
        if validate_tiff_bands(tiff_path):
            valid_tiffs.append(tiff_path)
            # Print TIFF info
            info = get_tiff_info(tiff_path)
            if 'error' in info:
                print(f"⚠ {os.path.basename(tiff_path)}: Error reading file - {info['error']}")
            else:
                print(f"✓ {os.path.basename(tiff_path)}: {info['bands']} bands, {info['width']}x{info['height']}")
    
    if not valid_tiffs:
        print("No valid TIFF files found!")
        return
    
    if not validate_shapefile(shapefile_path):
        print("Shapefile validation failed!")
        return
    
    # Check CRS compatibility
    print("\nChecking coordinate reference systems...")
    for tiff_path in valid_tiffs:
        if not check_crs_compatibility(tiff_path, shapefile_path):
            print(f"Warning: CRS mismatch for {os.path.basename(tiff_path)}")
    
    # Define indices to calculate
    indices_to_calculate = [
        'NDVI', 'NDRE', 'GNDVI', 'SAVI', 'EVI', 'MSAVI', 
        'OSAVI', 'MCARI', 'TCARI', 'CIgreen', 'CIrededge'
    ]
    
    # Print processing summary
    print_processing_summary(valid_tiffs, shapefile_path, str(indices_dir), indices_to_calculate)
    
    # Process each TIFF file
    all_index_files = []
    
    for i, tiff_path in enumerate(valid_tiffs, 1):
        print(f"\nProcessing TIFF {i}/{len(valid_tiffs)}: {os.path.basename(tiff_path)}")
        
        # Check memory before processing
        memory_percent = check_memory_usage()
        print(f"  Current memory usage: {memory_percent:.1f}%")
        
        if memory_percent > 80:
            print("  Warning: High memory usage detected. Running garbage collection...")
            gc.collect()
            memory_percent = check_memory_usage()
            print(f"  Memory usage after cleanup: {memory_percent:.1f}%")
            
        if memory_percent > 90:
            print("  Error: Memory usage too high. Skipping this file to prevent crash.")
            continue
        
        try:
            # Load bands with spatial clipping to shapefile extent
            print("  Loading multispectral bands (clipped to shapefile extent)...")
            bands, profile = load_multispectral_bands(tiff_path, shapefile_path)
            
            # Initialize indices calculator
            indices_calc = MultispectralIndices(bands)
            
            # Calculate all indices
            print("  Calculating vegetation indices...")
            calculated_indices = indices_calc.calculate_all_indices()
            
            # Save each index as a separate TIFF file
            tiff_index_files = []
            for index_name, index_array in calculated_indices.items():
                output_path = create_output_filename(tiff_path, index_name, str(indices_dir))
                save_index_as_tiff(index_array, output_path, profile)
                tiff_index_files.append(output_path)
                print(f"    ✓ Saved {index_name} -> {os.path.basename(output_path)}")
            
            all_index_files.extend(tiff_index_files)
            
            # Clean up memory
            del bands, indices_calc, calculated_indices
            gc.collect()
            print("  Memory cleanup completed.")
            
        except Exception as e:
            print(f"  Error processing {os.path.basename(tiff_path)}: {e}")
            # Clean up memory even on error
            gc.collect()
            continue
    
    if not all_index_files:
        print("No index files were created!")
        return
    
    # Extract zonal statistics
    print(f"\nExtracting zonal statistics for {len(all_index_files)} index files...")
    
    try:
        # Initialize zonal stats extractor
        zonal_extractor = ZonalStatsExtractor(shapefile_path)
        
        # Extract statistics for all index files
        results_df = zonal_extractor.extract_stats_for_multiple_rasters(all_index_files)
        
        if results_df.empty:
            print("No zonal statistics extracted!")
            return
        
        print(f"Extracted statistics for {len(results_df)} polygon-index combinations")
        
        # Format results for export
        formatted_results = zonal_extractor.format_results_for_export(results_df)
        
        # Save to Excel
        excel_output_path = outputs_dir / "results.xlsx"
        save_results_to_excel(formatted_results, str(excel_output_path))
        
        # Print summary
        print(f"\n{'='*60}")
        print("PROCESSING COMPLETE!")
        print(f"{'='*60}")
        print(f"Index files created: {len(all_index_files)}")
        print(f"Results saved to: {excel_output_path}")
        print(f"Total records in results: {len(formatted_results)}")
        
        # Print sample of results
        if len(formatted_results) > 0:
            print(f"\nSample results (first 5 rows):")
            print(formatted_results.head().to_string(index=False))
        
    except Exception as e:
        print(f"Error extracting zonal statistics: {e}")
        return


if __name__ == "__main__":
    main()
