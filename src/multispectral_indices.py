"""
Multispectral vegetation indices calculations.

This module contains functions to calculate various vegetation indices
from multispectral imagery bands.
"""

import numpy as np
import rasterio
import os
from typing import Dict, Tuple
import warnings

# Suppress divide by zero warnings for index calculations
warnings.filterwarnings('ignore', category=RuntimeWarning)


class MultispectralIndices:
    """Class for calculating vegetation indices from multispectral bands."""
    
    def __init__(self, bands: Dict[str, np.ndarray]):
        """
        Initialize with band data.
        
        Args:
            bands: Dictionary with band names as keys and numpy arrays as values
                  Expected keys: 'blue', 'green', 'red', 'rededge', 'nir'
        """
        self.bands = bands
        self._validate_bands()
    
    def _validate_bands(self):
        """Validate that all required bands are present."""
        required_bands = ['blue', 'green', 'red', 'rededge', 'nir']
        missing_bands = [band for band in required_bands if band not in self.bands]
        if missing_bands:
            raise ValueError(f"Missing required bands: {missing_bands}")
    
    def _safe_divide(self, numerator: np.ndarray, denominator: np.ndarray) -> np.ndarray:
        """Safely divide arrays, handling division by zero."""
        with np.errstate(divide='ignore', invalid='ignore'):
            result = np.divide(numerator, denominator)
            result[~np.isfinite(result)] = 0
            return result
    
    def ndvi(self) -> np.ndarray:
        """
        Calculate Normalized Difference Vegetation Index (NDVI).
        
        Formula: (NIR - Red) / (NIR + Red)
        """
        nir = self.bands['nir'].astype(np.float32)
        red = self.bands['red'].astype(np.float32)
        return self._safe_divide(nir - red, nir + red)
    
    def ndre(self) -> np.ndarray:
        """
        Calculate Normalized Difference Red Edge (NDRE).
        
        Formula: (NIR - RedEdge) / (NIR + RedEdge)
        """
        nir = self.bands['nir'].astype(np.float32)
        rededge = self.bands['rededge'].astype(np.float32)
        return self._safe_divide(nir - rededge, nir + rededge)
    
    def gndvi(self) -> np.ndarray:
        """
        Calculate Green Normalized Difference Vegetation Index (GNDVI).
        
        Formula: (NIR - Green) / (NIR + Green)
        """
        nir = self.bands['nir'].astype(np.float32)
        green = self.bands['green'].astype(np.float32)
        return self._safe_divide(nir - green, nir + green)
    
    def savi(self, L: float = 0.5) -> np.ndarray:
        """
        Calculate Soil Adjusted Vegetation Index (SAVI).
        
        Formula: (1 + L) * (NIR - Red) / (NIR + Red + L)
        
        Args:
            L: Soil brightness correction factor (default: 0.5)
        """
        nir = self.bands['nir'].astype(np.float32)
        red = self.bands['red'].astype(np.float32)
        return self._safe_divide((1 + L) * (nir - red), nir + red + L)
    
    def evi(self) -> np.ndarray:
        """
        Calculate Enhanced Vegetation Index (EVI).
        
        Formula: 2.5 * (NIR - Red) / (NIR + 6 * Red - 7.5 * Blue + 1)
        """
        nir = self.bands['nir'].astype(np.float32)
        red = self.bands['red'].astype(np.float32)
        blue = self.bands['blue'].astype(np.float32)
        
        numerator = 2.5 * (nir - red)
        denominator = nir + 6 * red - 7.5 * blue + 1
        return self._safe_divide(numerator, denominator)
    
    def msavi(self) -> np.ndarray:
        """
        Calculate Modified Soil Adjusted Vegetation Index (MSAVI).
        
        Formula: (2 * NIR + 1 - sqrt((2 * NIR + 1)^2 - 8 * (NIR - Red))) / 2
        """
        nir = self.bands['nir'].astype(np.float32)
        red = self.bands['red'].astype(np.float32)
        
        term1 = 2 * nir + 1
        term2 = np.sqrt(np.maximum(0, term1**2 - 8 * (nir - red)))
        return (term1 - term2) / 2
    
    def osavi(self) -> np.ndarray:
        """
        Calculate Optimized Soil Adjusted Vegetation Index (OSAVI).
        
        Formula: (NIR - Red) / (NIR + Red + 0.16)
        """
        nir = self.bands['nir'].astype(np.float32)
        red = self.bands['red'].astype(np.float32)
        return self._safe_divide(nir - red, nir + red + 0.16)
    
    def mcari(self) -> np.ndarray:
        """
        Calculate Modified Chlorophyll Absorption Ratio Index (MCARI).
        
        Formula: ((RedEdge - Red) - 0.2 * (RedEdge - Green)) * (RedEdge / Red)
        """
        rededge = self.bands['rededge'].astype(np.float32)
        red = self.bands['red'].astype(np.float32)
        green = self.bands['green'].astype(np.float32)
        
        term1 = rededge - red
        term2 = 0.2 * (rededge - green)
        term3 = self._safe_divide(rededge, red)
        return (term1 - term2) * term3
    
    def tcari(self) -> np.ndarray:
        """
        Calculate Transformed Chlorophyll Absorption Ratio Index (TCARI).
        
        Formula: 3 * ((RedEdge - Red) - 0.2 * (RedEdge - Green) * (RedEdge / Red))
        """
        rededge = self.bands['rededge'].astype(np.float32)
        red = self.bands['red'].astype(np.float32)
        green = self.bands['green'].astype(np.float32)
        
        term1 = rededge - red
        term2 = 0.2 * (rededge - green)
        term3 = self._safe_divide(rededge, red)
        return 3 * (term1 - term2 * term3)
    
    def ci_green(self) -> np.ndarray:
        """
        Calculate Chlorophyll Index Green (CIgreen).
        
        Formula: (NIR / Green) - 1
        """
        nir = self.bands['nir'].astype(np.float32)
        green = self.bands['green'].astype(np.float32)
        return self._safe_divide(nir, green) - 1
    
    def ci_rededge(self) -> np.ndarray:
        """
        Calculate Chlorophyll Index Red Edge (CIrededge).
        
        Formula: (NIR / RedEdge) - 1
        """
        nir = self.bands['nir'].astype(np.float32)
        rededge = self.bands['rededge'].astype(np.float32)
        return self._safe_divide(nir, rededge) - 1
    
    def calculate_all_indices(self) -> Dict[str, np.ndarray]:
        """
        Calculate all available vegetation indices.
        
        Returns:
            Dictionary with index names as keys and calculated arrays as values
        """
        indices = {
            'NDVI': self.ndvi(),
            'NDRE': self.ndre(),
            'GNDVI': self.gndvi(),
            'SAVI': self.savi(),
            'EVI': self.evi(),
            'MSAVI': self.msavi(),
            'OSAVI': self.osavi(),
            'MCARI': self.mcari(),
            'TCARI': self.tcari(),
            'CIgreen': self.ci_green(),
            'CIrededge': self.ci_rededge(),
        }
        return indices


def load_multispectral_bands(tiff_path: str, shapefile_path: str = None, buffer_pixels: int = 100) -> Tuple[Dict[str, np.ndarray], rasterio.profiles.Profile]:
    """
    Load multispectral bands from a TIFF file, optionally clipped to shapefile extent.
    
    Args:
        tiff_path: Path to the multispectral TIFF file
        shapefile_path: Optional path to shapefile to limit the extent
        buffer_pixels: Buffer in pixels around the shapefile extent
    
    Returns:
        Tuple of (bands dictionary, rasterio profile)
    """
    import geopandas as gpd
    import rasterio.warp
    from rasterio.windows import Window
    
    print(f"    Loading bands from {os.path.basename(tiff_path)}...")
    
    with rasterio.open(tiff_path) as src:
        
        if shapefile_path:
            # Load shapefile and get its bounds
            gdf = gpd.read_file(shapefile_path)
            
            # Reproject shapefile to match raster CRS if needed
            if gdf.crs != src.crs:
                print(f"    Reprojecting shapefile from {gdf.crs} to {src.crs}")
                gdf = gdf.to_crs(src.crs)
            
            # Get the bounds of all polygons
            minx, miny, maxx, maxy = gdf.total_bounds
            
            # Convert geographic bounds to pixel coordinates
            row_off, col_off = src.index(minx, maxy)
            row_off2, col_off2 = src.index(maxx, miny)
            
            # Ensure correct order (min, max)
            row_off, row_off2 = sorted([row_off, row_off2])
            col_off, col_off2 = sorted([col_off, col_off2])
            
            # Add buffer and ensure within image bounds
            col_off = max(0, col_off - buffer_pixels)
            row_off = max(0, row_off - buffer_pixels)
            col_off2 = min(src.width, col_off2 + buffer_pixels)
            row_off2 = min(src.height, row_off2 + buffer_pixels)
            
            # Calculate window dimensions
            width = col_off2 - col_off
            height = row_off2 - row_off
            
            # Create window
            window = Window(col_off, row_off, width, height)
            
            print(f"    Original image: {src.width} x {src.height}")
            print(f"    Clipped window: {width} x {height}")
            reduction = (1 - (width*height)/(src.width*src.height))*100
            print(f"    Size reduction: {reduction:.1f}%")
            
            # Check memory requirements for windowed read
            total_pixels = width * height
            memory_per_band_mb = (total_pixels * 4) / (1024 * 1024)  # 4 bytes per float32
            total_memory_mb = memory_per_band_mb * 5  # 5 bands we need
            
            print(f"    Estimated memory per band: {memory_per_band_mb:.1f} MB")
            print(f"    Total memory for 5 bands: {total_memory_mb:.1f} MB")
            
            # Read bands with the window
            bands = {}
            
            print("    Loading Blue band...")
            bands['blue'] = src.read(1, window=window)
            
            print("    Loading Green band...")
            bands['green'] = src.read(2, window=window)
            
            print("    Loading Red band...")
            bands['red'] = src.read(3, window=window)
            
            print("    Loading RedEdge band...")
            bands['rededge'] = src.read(6, window=window)
            
            print("    Loading NIR band...")
            bands['nir'] = src.read(7, window=window)
            
            # Update profile for the windowed read
            profile = src.profile.copy()
            profile.update({
                'height': height,
                'width': width,
                'transform': src.window_transform(window)
            })
            
        else:
            # Original behavior - load full image
            profile = src.profile
            
            # Check file size and memory requirements
            total_pixels = src.width * src.height
            memory_per_band_mb = (total_pixels * 4) / (1024 * 1024)  # 4 bytes per float32
            total_memory_mb = memory_per_band_mb * 5  # 5 bands we need
            
            print(f"    File dimensions: {src.width} x {src.height}")
            print(f"    Estimated memory per band: {memory_per_band_mb:.1f} MB")
            print(f"    Total memory for 5 bands: {total_memory_mb:.1f} MB")
            
            if total_memory_mb > 2048:  # More than 2GB
                print("    Warning: Large file detected. Consider using chunked processing for very large files.")
            
            # Load bands with explicit garbage collection
            bands = {}
            
            print("    Loading Blue band...")
            bands['blue'] = src.read(1)
            
            print("    Loading Green band...")
            bands['green'] = src.read(2)
            
            print("    Loading Red band...")
            bands['red'] = src.read(3)
            
            print("    Loading RedEdge band...")
            bands['rededge'] = src.read(6)
            
            print("    Loading NIR band...")
            bands['nir'] = src.read(7)
            
        print("    All bands loaded successfully.")
    
    return bands, profile


def save_index_as_tiff(index_array: np.ndarray, output_path: str, profile: rasterio.profiles.Profile):
    """
    Save a calculated index as a GeoTIFF file.
    
    Args:
        index_array: Calculated index array
        output_path: Output file path
        profile: Rasterio profile from the original file
    """
    # Update profile for single band output
    output_profile = profile.copy()
    output_profile.update({
        'dtype': rasterio.float32,
        'count': 1,
        'compress': 'lzw'
    })
    
    with rasterio.open(output_path, 'w', **output_profile) as dst:
        dst.write(index_array.astype(rasterio.float32), 1)
