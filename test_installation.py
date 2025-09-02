#!/usr/bin/env python3
"""
Test script to verify the installation and basic functionality
of the Multispectral Index Calculator.
"""

import sys
import os
from pathlib import Path

# Add src directory to path
src_dir = Path(__file__).parent / "src"
sys.path.insert(0, str(src_dir))

def test_imports():
    """Test that all required modules can be imported."""
    print("Testing imports...")
    
    try:
        import numpy
        print("✓ numpy")
    except ImportError as e:
        print(f"✗ numpy: {e}")
        return False
    
    try:
        import pandas
        print("✓ pandas")
    except ImportError as e:
        print(f"✗ pandas: {e}")
        return False
    
    try:
        import rasterio
        print("✓ rasterio")
    except ImportError as e:
        print(f"✗ rasterio: {e}")
        return False
    
    try:
        import geopandas
        print("✓ geopandas")
    except ImportError as e:
        print(f"✗ geopandas: {e}")
        return False
    
    try:
        import rasterstats
        print("✓ rasterstats")
    except ImportError as e:
        print(f"✗ rasterstats: {e}")
        return False
    
    try:
        import openpyxl
        print("✓ openpyxl")
    except ImportError as e:
        print(f"✗ openpyxl: {e}")
        return False
    
    return True


def test_project_modules():
    """Test that project modules can be imported."""
    print("\nTesting project modules...")
    
    try:
        from multispectral_indices import MultispectralIndices
        print("✓ multispectral_indices")
    except ImportError as e:
        print(f"✗ multispectral_indices: {e}")
        return False
    
    try:
        from zonal_stats import ZonalStatsExtractor
        print("✓ zonal_stats")
    except ImportError as e:
        print(f"✗ zonal_stats: {e}")
        return False
    
    try:
        from utils import find_tiff_files
        print("✓ utils")
    except ImportError as e:
        print(f"✗ utils: {e}")
        return False
    
    try:
        import config
        print("✓ config")
    except ImportError as e:
        print(f"✗ config: {e}")
        return False
    
    return True


def test_data_files():
    """Test that required data files exist."""
    print("\nTesting data files...")
    
    data_dir = Path(__file__).parent / "data"
    
    if not data_dir.exists():
        print("✗ data directory not found")
        return False
    print("✓ data directory exists")
    
    # Check for TIFF files
    tiff_files = list(data_dir.glob("*.tif"))
    if not tiff_files:
        print("✗ no TIFF files found in data directory")
        return False
    print(f"✓ found {len(tiff_files)} TIFF files")
    
    # Check for shapefile
    shp_files = list(data_dir.glob("*.shp"))
    if not shp_files:
        print("✗ no shapefile found in data directory")
        return False
    print(f"✓ found shapefile: {shp_files[0].name}")
    
    return True


def test_output_directories():
    """Test that output directories exist."""
    print("\nTesting output directories...")
    
    outputs_dir = Path(__file__).parent / "outputs"
    indices_dir = outputs_dir / "indices"
    
    if not outputs_dir.exists():
        print("✗ outputs directory not found")
        return False
    print("✓ outputs directory exists")
    
    if not indices_dir.exists():
        print("✗ indices directory not found")
        return False
    print("✓ indices directory exists")
    
    return True


def main():
    """Run all tests."""
    print("=" * 50)
    print("MULTISPECTRAL INDEX CALCULATOR - INSTALLATION TEST")
    print("=" * 50)
    
    tests = [
        test_imports,
        test_project_modules,
        test_data_files,
        test_output_directories,
    ]
    
    passed = 0
    failed = 0
    
    for test in tests:
        try:
            if test():
                passed += 1
            else:
                failed += 1
        except Exception as e:
            print(f"✗ Test failed with exception: {e}")
            failed += 1
    
    print("\n" + "=" * 50)
    print(f"TEST RESULTS: {passed} passed, {failed} failed")
    print("=" * 50)
    
    if failed == 0:
        print("✓ All tests passed! The project is ready to use.")
        print("Run 'python src/main.py' to start processing.")
    else:
        print("✗ Some tests failed. Please install missing dependencies:")
        print("pip install -r requirements.txt")
    
    return failed == 0


if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
