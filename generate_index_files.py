"""
Script to generate individual index TIFF files for visualization.
"""

import os
import sys
from pathlib import Path

# Add src directory to path for imports
src_dir = Path(__file__).parent / "src"
sys.path.insert(0, str(src_dir))

from rasterstats_indices import save_individual_index_files
from utils import find_tiff_files, ensure_directory_exists


def main():
    """Generate individual index TIFF files."""
    
    # Define paths
    project_root = Path(__file__).parent
    data_dir = project_root / "data"
    outputs_dir = project_root / "outputs"
    indices_dir = outputs_dir / "indices"
    
    print("Generating individual index TIFF files...")
    
    # Ensure output directory exists
    ensure_directory_exists(str(indices_dir))
    
    # Find TIFF files
    tiff_files = find_tiff_files(str(data_dir))
    
    # Define indices to calculate
    indices_to_calculate = [
        'NDVI', 'NDRE', 'GNDVI', 'SAVI', 'EVI', 'MSAVI', 
        'OSAVI', 'MCARI', 'TCARI', 'CIgreen', 'CIrededge'
    ]
    
    for tiff_path in tiff_files:
        print(f"\nProcessing {os.path.basename(tiff_path)}...")
        
        # Save individual index files
        index_files = save_individual_index_files(
            tiff_path, 
            str(indices_dir), 
            indices_to_calculate
        )
        
        print(f"✓ Created {len(index_files)} index files")
    
    print(f"\nAll index files saved to: {indices_dir}")


if __name__ == "__main__":
    main()
