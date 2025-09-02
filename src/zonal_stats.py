"""
Zonal statistics extraction from raster data using polygon shapefiles.

This module provides functionality to extract statistics from raster indices
within polygon boundaries defined in shapefiles.
"""

import geopandas as gpd
import pandas as pd
import rasterio
from rasterstats import zonal_stats
from typing import List, Dict, Any
import os


class ZonalStatsExtractor:
    """Class for extracting zonal statistics from raster data."""
    
    def __init__(self, shapefile_path: str):
        """
        Initialize with shapefile path.
        
        Args:
            shapefile_path: Path to the polygon shapefile
        """
        self.shapefile_path = shapefile_path
        self.polygons = self._load_shapefile()
    
    def _load_shapefile(self) -> gpd.GeoDataFrame:
        """Load and validate the shapefile."""
        try:
            gdf = gpd.read_file(self.shapefile_path)
            print(f"Loaded shapefile with {len(gdf)} polygons")
            print(f"Available columns: {list(gdf.columns)}")
            return gdf
        except Exception as e:
            raise ValueError(f"Error loading shapefile {self.shapefile_path}: {e}")
    
    def extract_stats_for_raster(self, raster_path: str, stats: List[str] = None) -> pd.DataFrame:
        """
        Extract zonal statistics for a single raster file.
        
        Args:
            raster_path: Path to the raster file
            stats: List of statistics to calculate (default: ['mean'])
        
        Returns:
            DataFrame with polygon attributes and statistics
        """
        if stats is None:
            stats = ['mean']
        
        try:
            # Extract zonal statistics
            zs = zonal_stats(
                self.polygons.geometry,
                raster_path,
                stats=stats,
                geojson_out=False,
                nodata=-9999
            )
            
            # Convert to DataFrame and combine with polygon attributes
            stats_df = pd.DataFrame(zs)
            result_df = pd.concat([self.polygons.reset_index(drop=True), stats_df], axis=1)
            
            return result_df
            
        except Exception as e:
            print(f"Error extracting statistics for {raster_path}: {e}")
            return pd.DataFrame()
    
    def extract_stats_for_multiple_rasters(self, raster_paths: List[str], 
                                         stats: List[str] = None) -> pd.DataFrame:
        """
        Extract zonal statistics for multiple raster files.
        
        Args:
            raster_paths: List of paths to raster files
            stats: List of statistics to calculate (default: ['mean'])
        
        Returns:
            Combined DataFrame with all results
        """
        if stats is None:
            stats = ['mean']
        
        all_results = []
        
        for raster_path in raster_paths:
            if not os.path.exists(raster_path):
                print(f"Warning: Raster file not found: {raster_path}")
                continue
            
            # Extract base filename and index name
            base_name = os.path.basename(raster_path)
            if '_' in base_name:
                parts = base_name.replace('.tif', '').split('_')
                tif_name = '_'.join(parts[:-1]) + '.tif'
                index_name = parts[-1]
            else:
                tif_name = base_name
                index_name = 'unknown'
            
            # Extract statistics
            stats_df = self.extract_stats_for_raster(raster_path, stats)
            
            if not stats_df.empty:
                # Add metadata columns
                stats_df['tif_file'] = tif_name
                stats_df['index_name'] = index_name
                stats_df['raster_path'] = raster_path
                
                all_results.append(stats_df)
        
        if all_results:
            combined_df = pd.concat(all_results, ignore_index=True)
            return combined_df
        else:
            return pd.DataFrame()
    
    def format_results_for_export(self, results_df: pd.DataFrame, 
                                polygon_columns: List[str] = None) -> pd.DataFrame:
        """
        Format results for Excel export.
        
        Args:
            results_df: DataFrame with zonal statistics results
            polygon_columns: List of polygon attribute columns to include
        
        Returns:
            Formatted DataFrame ready for export
        """
        if results_df.empty:
            return pd.DataFrame()
        
        if polygon_columns is None:
            polygon_columns = ['Thesis', 'Block', 'Plot']
        
        # Select relevant columns
        export_columns = ['tif_file', 'index_name'] + polygon_columns + ['mean']
        
        # Check which columns actually exist
        available_columns = [col for col in export_columns if col in results_df.columns]
        
        if 'mean' not in available_columns and 'mean_value' in results_df.columns:
            results_df = results_df.rename(columns={'mean_value': 'mean'})
            available_columns = [col for col in export_columns if col in results_df.columns]
        
        # Create formatted DataFrame
        formatted_df = results_df[available_columns].copy()
        
        # Rename mean column to be more descriptive
        if 'mean' in formatted_df.columns:
            formatted_df = formatted_df.rename(columns={'mean': 'mean_value'})
        
        # Sort by tif_file, index_name, and polygon attributes
        sort_columns = ['tif_file', 'index_name']
        sort_columns.extend([col for col in polygon_columns if col in formatted_df.columns])
        
        if all(col in formatted_df.columns for col in sort_columns):
            formatted_df = formatted_df.sort_values(sort_columns)
        
        return formatted_df.reset_index(drop=True)


def save_results_to_excel(results_df: pd.DataFrame, output_path: str):
    """
    Save results to Excel file with formatting.
    
    Args:
        results_df: DataFrame with results to save
        output_path: Output Excel file path
    """
    try:
        # Create Excel writer with openpyxl engine
        with pd.ExcelWriter(output_path, engine='openpyxl') as writer:
            # Write main results
            results_df.to_excel(writer, sheet_name='Zonal_Statistics', index=False)
            
            # Get the workbook and worksheet
            workbook = writer.book
            worksheet = writer.sheets['Zonal_Statistics']
            
            # Auto-adjust column widths
            for column in worksheet.columns:
                max_length = 0
                column_letter = column[0].column_letter
                
                for cell in column:
                    try:
                        if len(str(cell.value)) > max_length:
                            max_length = len(str(cell.value))
                    except:
                        pass
                
                adjusted_width = min(max_length + 2, 50)
                worksheet.column_dimensions[column_letter].width = adjusted_width
            
            # Create summary sheet if there are multiple indices
            if 'index_name' in results_df.columns:
                summary_stats = results_df.groupby(['tif_file', 'index_name'])['mean_value'].agg([
                    'count', 'mean', 'std', 'min', 'max'
                ]).round(4)
                summary_stats.to_excel(writer, sheet_name='Summary_Statistics')
        
        print(f"Results saved to: {output_path}")
        
    except Exception as e:
        print(f"Error saving Excel file: {e}")
        # Fallback to CSV
        csv_path = output_path.replace('.xlsx', '.csv')
        results_df.to_csv(csv_path, index=False)
        print(f"Saved as CSV instead: {csv_path}")
