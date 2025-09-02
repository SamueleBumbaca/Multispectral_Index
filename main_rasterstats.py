"""
Simplified main script using rasterstats for memory-efficient processing.

This script processes multispectral TIFF files to calculate vegetation indices
and extract zonal statistics using the rasterstats package for efficiency.
"""

import os
import sys
from pathlib import Path
import pandas as pd
import gc

# Add src directory to path for imports
src_dir = Path(__file__).parent
sys.path.insert(0, str(src_dir))

from rasterstats_indices import process_all_indices_for_tiff, save_individual_index_files
from utils import (find_tiff_files, find_shapefile, validate_tiff_bands, 
                   validate_shapefile, ensure_directory_exists, check_memory_usage)


def main():
    """Main processing function using rasterstats."""
    
    # Define paths
    project_root = Path(__file__).parent
    data_dir = project_root / "data"
    outputs_dir = project_root / "outputs"
    indices_dir = outputs_dir / "indices"
    
    print("Starting Multispectral Index Calculator (Rasterstats Version)...")
    print(f"Project root: {project_root}")
    
    # Check memory before starting
    memory_usage = check_memory_usage()
    print(f"Initial memory usage: {memory_usage:.1f}%")
    
    # Ensure output directories exist
    ensure_directory_exists(str(outputs_dir))
    ensure_directory_exists(str(indices_dir))
    
    # Find input files
    try:
        # Look for TIFF files
        tiff_files = find_tiff_files(str(data_dir))
        if not tiff_files:
            tiff_files = find_tiff_files(str(project_root))
        
        if not tiff_files:
            print("No TIFF files found!")
            return
        
        # Look for shapefile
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
            print(f"✓ {os.path.basename(tiff_path)}: 8 bands")
    
    if not valid_tiffs:
        print("No valid TIFF files found!")
        return
    
    if not validate_shapefile(shapefile_path):
        print("Shapefile validation failed!")
        return
    
    # Define indices to calculate
    indices_to_calculate = [
        'NDVI', 'NDRE', 'GNDVI', 'SAVI', 'EVI', 'MSAVI', 
        'OSAVI', 'MCARI', 'TCARI', 'CIgreen', 'CIrededge'
    ]
    
    print(f"\nWill calculate {len(indices_to_calculate)} indices for {len(valid_tiffs)} TIFF files")
    print(f"Indices: {', '.join(indices_to_calculate)}")
    
    # Process each TIFF file
    all_results = []
    
    for i, tiff_path in enumerate(valid_tiffs, 1):
        print(f"\n{'='*60}")
        print(f"Processing TIFF {i}/{len(valid_tiffs)}: {os.path.basename(tiff_path)}")
        print(f"{'='*60}")
        
        try:
            # Check memory before processing
            memory_before = check_memory_usage()
            print(f"Memory before processing: {memory_before:.1f}%")
            
            # Process all indices for this TIFF using rasterstats
            tiff_results = process_all_indices_for_tiff(
                tiff_path, 
                shapefile_path, 
                indices_to_calculate
            )
            
            if not tiff_results.empty:
                all_results.append(tiff_results)
                print(f"✓ Processed {len(tiff_results)} polygon-index combinations")
            
            # Optional: Save individual index files for visualization
            # Uncomment the next lines if you want separate index TIFF files
            # print("\nSaving individual index files...")
            # index_files = save_individual_index_files(tiff_path, str(indices_dir), indices_to_calculate)
            # print(f"✓ Saved {len(index_files)} index files")
            
            # Force garbage collection
            gc.collect()
            
            memory_after = check_memory_usage()
            print(f"Memory after processing: {memory_after:.1f}%")
            
        except Exception as e:
            print(f"✗ Error processing {os.path.basename(tiff_path)}: {e}")
            continue
    
    if not all_results:
        print("\nNo results were generated!")
        return
    
    # Combine all results
    print(f"\n{'='*60}")
    print("COMBINING RESULTS")
    print(f"{'='*60}")
    
    try:
        combined_results = pd.concat(all_results, ignore_index=True)
        
        # Format results for export
        export_columns = ['tif_file', 'index_name', 'Thesis', 'Block', 'Plot', 'mean']
        available_columns = [col for col in export_columns if col in combined_results.columns]
        
        if 'mean' in available_columns:
            combined_results = combined_results.rename(columns={'mean': 'mean_value'})
            available_columns = [col.replace('mean', 'mean_value') for col in available_columns]
        
        formatted_results = combined_results[available_columns].copy()
        
        # Sort results
        sort_columns = ['tif_file', 'index_name', 'Thesis', 'Block', 'Plot']
        sort_columns = [col for col in sort_columns if col in formatted_results.columns]
        formatted_results = formatted_results.sort_values(sort_columns).reset_index(drop=True)
        
        # Save to Excel
        excel_output_path = outputs_dir / "results.xlsx"
        
        with pd.ExcelWriter(str(excel_output_path), engine='openpyxl') as writer:
            # Main results
            formatted_results.to_excel(writer, sheet_name='Zonal_Statistics', index=False)
            
            # Summary statistics
            if len(formatted_results) > 0:
                summary_stats = formatted_results.groupby(['tif_file', 'index_name'])['mean_value'].agg([
                    'count', 'mean', 'std', 'min', 'max'
                ]).round(4)
                summary_stats.to_excel(writer, sheet_name='Summary_Statistics')
        
        # Print final summary
        print(f"\n{'='*60}")
        print("PROCESSING COMPLETE!")
        print(f"{'='*60}")
        print(f"Total TIFF files processed: {len(valid_tiffs)}")
        print(f"Total indices calculated: {len(indices_to_calculate)}")
        print(f"Total records in results: {len(formatted_results)}")
        print(f"Results saved to: {excel_output_path}")
        
        # Show sample results
        if len(formatted_results) > 0:
            print(f"\nSample results (first 10 rows):")
            print(formatted_results.head(10).to_string(index=False))
            
            # Show unique combinations
            unique_combinations = formatted_results.groupby(['tif_file', 'index_name']).size()
            print(f"\nIndex calculations per file:")
            for (tif_file, index_name), count in unique_combinations.items():
                print(f"  {tif_file} - {index_name}: {count} polygons")
        
        print(f"\n{'='*60}")
        
    except Exception as e:
        print(f"Error saving results: {e}")
        return


if __name__ == "__main__":
    main()
