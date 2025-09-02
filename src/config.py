"""
Configuration file for the Multispectral Index Calculator.

This file contains settings that can be modified to customize the behavior
of the index calculation and zonal statistics extraction.
"""

# Band mapping for 8-band multispectral imagery
# Modify these indices to match your specific band configuration
BAND_MAPPING = {
    'blue': 1,      # Band 1: Blue (RGB)
    'green': 2,     # Band 2: Green (RGB)  
    'red': 3,       # Band 3: Red (RGB)
    'rededge': 6,   # Band 6: RedEdge
    'nir': 7,       # Band 7: NIR
}

# Alternative band mapping if your data has different structure
# Uncomment and modify as needed:
# BAND_MAPPING = {
#     'blue': 1,
#     'green': 4,     # Band 4: Green (additional)
#     'red': 5,       # Band 5: Red (additional)  
#     'rededge': 6,
#     'nir': 7,
# }

# Vegetation indices to calculate
# Comment out any indices you don't want to calculate
INDICES_TO_CALCULATE = [
    'NDVI',      # Normalized Difference Vegetation Index
    'NDRE',      # Normalized Difference Red Edge
    'GNDVI',     # Green Normalized Difference Vegetation Index
    'SAVI',      # Soil Adjusted Vegetation Index
    'EVI',       # Enhanced Vegetation Index
    'MSAVI',     # Modified Soil Adjusted Vegetation Index
    'OSAVI',     # Optimized Soil Adjusted Vegetation Index
    'MCARI',     # Modified Chlorophyll Absorption Ratio Index
    'TCARI',     # Transformed Chlorophyll Absorption Ratio Index
    'CIgreen',   # Chlorophyll Index Green
    'CIrededge', # Chlorophyll Index Red Edge
]

# Shapefile configuration
# Column names that should be present in the shapefile
REQUIRED_SHAPEFILE_COLUMNS = ['Thesis', 'Block', 'Plot']

# Zonal statistics to calculate
# Available options: 'mean', 'median', 'std', 'min', 'max', 'count'
ZONAL_STATISTICS = ['mean']

# Output configuration
OUTPUT_RASTER_FORMAT = 'GTiff'
OUTPUT_RASTER_COMPRESSION = 'lzw'
OUTPUT_RASTER_DTYPE = 'float32'

# Processing options
EXPECTED_BAND_COUNT = 8
NODATA_VALUE = -9999

# File patterns
TIFF_PATTERN = "*.tif"
SHAPEFILE_PATTERN = "*.shp"

# Excel output configuration
EXCEL_SHEET_NAMES = {
    'main': 'Zonal_Statistics',
    'summary': 'Summary_Statistics'
}
