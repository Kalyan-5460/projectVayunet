# main.py - Version 4.5 (World Map Integration)
# This version adds a new endpoint to generate a world map visualization
# of the detected TCCs using the Cartopy library.

from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.responses import StreamingResponse
from fastapi.middleware.cors import CORSMiddleware
import h5py
import numpy as np
import pandas as pd
from skimage.measure import label, regionprops_table
import pyproj
from math import radians, sin, cos, sqrt, atan2
import traceback
import tempfile
import os
import io
import uuid
import matplotlib
matplotlib.use('Agg') # Important: Use non-interactive backend
import matplotlib.pyplot as plt
import matplotlib.colors as mcolors

# --- NEW: Import Cartopy for map plotting ---
import cartopy.crs as ccrs

# --- FastAPI App Setup (Unchanged) ---
app = FastAPI(title="ISRO TCC Detection API", version="4.5.0")
CACHE = {}
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"], # IMPORTANT: Allow your React frontend
    allow_credentials=True,
    allow_methods=["*"], allow_headers=["*"],
)

# --- Core Scientific and Helper Functions (Unchanged) ---
def haversine_distance(lat1, lon1, lat2, lon2):
    R = 6371
    if any(v is None or not np.isfinite(v) for v in [lat1, lon1, lat2, lon2]): return 0
    lat1_rad, lon1_rad, lat2_rad, lon2_rad = map(radians, [lat1, lon1, lat2, lon2])
    dlon = lon2_rad - lon1_rad
    dlat = lat2_rad - lat1_rad
    a = sin(dlat / 2)**2 + cos(lat1_rad) * cos(lat2_rad) * sin(dlon / 2)**2
    c = 2 * atan2(sqrt(a), sqrt(1 - a))
    return R * c

def estimate_cloud_top_height(temp_k):
    if temp_k is None or not np.isfinite(temp_k): return 0
    return (288 - temp_k) / 6.5 * 1000

def classify_region_by_latitude(latitude):
    abs_lat = abs(latitude)
    if abs_lat <= 23.5: return "Tropical"
    elif 23.5 < abs_lat <= 66.5: return "Temperate"
    else: return "Polar"

# --- Image Generation Functions ---

def create_tcc_image(tb_data, labeled_clusters, tcc_results=None, mode='thermal_base'):
    # This function remains as it was, for generating the close-up images
    try:
        fig, ax = plt.subplots(figsize=(8, 8), dpi=150)
        plot_data = np.ma.filled(tb_data, fill_value=np.nan)
        ax.imshow(plot_data, cmap='gray_r', vmin=190, vmax=320)
        
        title, clusters_to_plot_ids = "INSAT-3D Thermal (TIR1) Image", []
        
        if mode == 'candidates':
            title = f'Identified TCC Candidates (N = {np.max(labeled_clusters)})'
            clusters_to_plot_ids = np.unique(labeled_clusters)[1:]
        elif tcc_results and mode in ['filtered', 'final_labeled']:
            if mode == 'filtered':
                title = f'Final Tropical TCCs after Filtering (N = {len(tcc_results)})'
            else:
                title = f'Final Tropical TCCs with Features (N = {len(tcc_results)})'
            clusters_to_plot_ids = [int(float(tcc['tcc_id'].split('-')[-1])) for tcc in tcc_results]

        if clusters_to_plot_ids:
            cmap = plt.get_cmap('nipy_spectral', len(clusters_to_plot_ids))
            
            for i, label_id in enumerate(clusters_to_plot_ids):
                cluster_mask = labeled_clusters == label_id
                overlay = np.zeros((*plot_data.shape, 4))
                overlay[cluster_mask] = cmap(i)
                ax.imshow(overlay, alpha=0.7)
                
                if mode == 'final_labeled' and tcc_results:
                    props = regionprops_table(cluster_mask.astype(int), properties=['centroid'])
                    if props['centroid-0'].size > 0:
                        y, x = props['centroid-0'][0], props['centroid-1'][0]
                        ax.text(x, y, str(label_id), color='white', weight='bold', ha='center', va='center',
                                bbox=dict(facecolor='black', alpha=0.5, pad=0.2, edgecolor='none'))
        ax.set_title(title)
        ax.axis('off')
        
        buf = io.BytesIO()
        fig.savefig(buf, format='png', bbox_inches='tight', pad_inches=0)
        plt.close(fig)
        buf.seek(0)
        return buf
    except Exception:
        traceback.print_exc()
        return None

# --- NEW: World Map Image Generation Function ---
def create_world_map_image(tcc_results):
    """Generates a PNG image of TCCs plotted on a world map."""
    try:
        if not tcc_results: return None

        fig = plt.figure(figsize=(12, 6), dpi=150)
        # Use PlateCarree projection which is standard lat/lon
        ax = fig.add_subplot(1, 1, 1, projection=ccrs.PlateCarree())
        ax.set_global()

        # Add map features for context
        ax.coastlines()
        ax.stock_img()
        ax.gridlines(draw_labels=True, dms=True, x_inline=False, y_inline=False)

        # Plot each TCC
        for tcc in tcc_results:
            lon, lat = tcc['longitude'], tcc['latitude']
            # Plot a marker at the TCC center
            ax.plot(lon, lat, 'ro', markersize=8, transform=ccrs.Geodetic(), label='TCC Center')
            # Add a label
            ax.text(lon + 1, lat + 1, tcc['tcc_id'], transform=ccrs.Geodetic(),
                    color='white', bbox=dict(facecolor='red', alpha=0.7, boxstyle='round,pad=0.3'))

        # Set title
        ax.set_title(f"Detected Tropical Cloud Clusters (N = {len(tcc_results)})")

        buf = io.BytesIO()
        fig.savefig(buf, format='png', bbox_inches='tight', pad_inches=0.1)
        plt.close(fig)
        buf.seek(0)
        return buf
    except Exception:
        traceback.print_exc()
        return None


# --- Main Analysis Function (Unchanged) ---
def analyze_data_from_file(file_path):
    # This entire function is perfect and does not need any changes.
    # --- Step 1: Data Loading and Preparation ---
    with h5py.File(file_path, 'r') as hf:
        TIR1_KEY, LAT_KEY, LON_KEY = 'TIR1_BT', 'Y', 'X'
        tb_data_raw = hf[TIR1_KEY][()]
        y_coords_meters, x_coords_meters = hf[LAT_KEY][()], hf[LON_KEY][()]
        tb_data = np.squeeze(tb_data_raw)
        proj_info = hf['Projection_Information']
        insat_mercator_proj = pyproj.Proj(proj='merc', lon_0=proj_info.attrs['longitude_of_projection_origin'][0], lat_ts=proj_info.attrs['standard_parallel'][0], x_0=0, y_0=0, a=proj_info.attrs['semi_major_axis'][0], b=proj_info.attrs['semi_minor_axis'][0], units='m')
        wgs84_proj = pyproj.Proj(proj='latlong', datum='WGS84')
        transformer = pyproj.Transformer.from_proj(insat_mercator_proj, wgs84_proj, always_xy=True)
        x_grid_meters, y_grid_meters = np.meshgrid(np.squeeze(x_coords_meters), np.squeeze(y_coords_meters))
        lon_data, lat_data = transformer.transform(x_grid_meters, y_grid_meters)
        
    # --- Step 2: TCC Candidate Identification ---
    FILL_VALUE = -999.0
    tb_data_masked = np.ma.masked_equal(tb_data, FILL_VALUE)
    IRBT_THRESHOLD = 235
    cold_pixels_mask = tb_data_masked <= IRBT_THRESHOLD
    all_labeled_clusters = label(cold_pixels_mask)
    properties_df = pd.DataFrame(regionprops_table(all_labeled_clusters, properties=('label', 'area')))
    
    # --- Step 3: Advanced Filtering and Feature Extraction ---
    PIXEL_RESOLUTION_KM2 = 16.0
    MIN_AREA_KM2 = 34800
    MIN_RADIUS_KM = 111
    
    final_tcc_results = []
    final_labels = np.zeros_like(all_labeled_clusters)
    
    for index, cluster in properties_df.iterrows():
        cluster_mask = all_labeled_clusters == cluster['label']
        cluster_area_km2 = cluster['area'] * PIXEL_RESOLUTION_KM2
        temp_data_for_min = np.where(cluster_mask, tb_data_masked.filled(np.inf), np.inf)
        coldest_pixel_indices = np.unravel_index(np.argmin(temp_data_for_min), tb_data.shape)
        center_lat, center_lon = lat_data[coldest_pixel_indices], lon_data[coldest_pixel_indices]
        
        pixel_indices = np.argwhere(cluster_mask)
        if len(pixel_indices) == 0: continue
        distances_km = [haversine_distance(center_lat, center_lon, lat_data[y,x], lon_data[y,x]) for y,x in pixel_indices]
        max_radius_km = max(distances_km) if distances_km else 0
        region = classify_region_by_latitude(center_lat)

        if (cluster_area_km2 >= MIN_AREA_KM2 and 
            max_radius_km >= MIN_RADIUS_KM and 
            region == "Tropical"):
            
            tcc_id = f"TCC-{cluster['label']}"
            final_labels[cluster_mask] = cluster['label']
            cluster_pixels_tb = tb_data_masked[cluster_mask]
            cluster_heights_m = [estimate_cloud_top_height(temp) for temp in cluster_pixels_tb if np.isfinite(temp)]
            
            final_tcc_results.append({
                'tcc_id': tcc_id, 'region': region, 'latitude': round(center_lat, 4), 
                'longitude': round(center_lon, 4), 'pixel_count': int(cluster_pixels_tb.count()), 
                'mean_tb_c': round(float(cluster_pixels_tb.mean() - 273.15), 2),
                'min_tb_c': round(float(cluster_pixels_tb.min() - 273.15), 2), 
                'median_tb_c': round(float(np.ma.median(cluster_pixels_tb) - 273.15), 2),
                'std_dev_tb_c': round(float(cluster_pixels_tb.std()), 2), 
                'max_radius_km': round(max_radius_km, 2),
                'min_radius_km': round(min(d for d in distances_km if d > 0), 2) if any(d > 0 for d in distances_km) else 0, 
                'mean_radius_km': round(np.mean(distances_km), 2),
                'max_cloud_height_m': round(max(cluster_heights_m)) if cluster_heights_m else 0,
                'mean_cloud_height_m': round(np.mean(cluster_heights_m)) if cluster_heights_m else 0,
                'area_km2': round(cluster_area_km2)
            })
            
    return final_tcc_results, tb_data_masked, all_labeled_clusters, final_labels

# --- API Endpoints ---
@app.post("/process/detect/")
async def create_upload_file(file: UploadFile = File(...)):
    # This endpoint is unchanged
    temp_file_path = None
    try:
        with tempfile.NamedTemporaryFile(delete=False, suffix=".h5") as temp:
            content = await file.read()
            temp.write(content)
            temp_file_path = temp.name

        tcc_results, tb_data, candidate_labels, final_labels = analyze_data_from_file(temp_file_path)
        
        request_id = str(uuid.uuid4())
        CACHE[request_id] = { 
            "tb_data": tb_data, 
            "candidate_labels": candidate_labels, 
            "final_labels": final_labels, 
            "tcc_results": tcc_results 
        }
        
        return {"filename": file.filename, "request_id": request_id, "tcc_results": tcc_results}
    except Exception as e:
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=f"An error occurred during file processing: {e}")
    finally:
        if temp_file_path and os.path.exists(temp_file_path):
            os.remove(temp_file_path)

# --- The old image endpoints remain the same ---
@app.get("/image/thermal_base/{request_id}")
def get_thermal_base_image(request_id: str):
    cached_data = CACHE.get(request_id)
    if not cached_data: raise HTTPException(status_code=404, detail="Request ID not found.")
    image_buffer = create_tcc_image(cached_data["tb_data"], cached_data["candidate_labels"], mode='thermal_base')
    if not image_buffer: raise HTTPException(status_code=500, detail="Failed to generate image.")
    return StreamingResponse(image_buffer, media_type="image/png")

@app.get("/image/candidates/{request_id}")
def get_candidates_image(request_id: str):
    cached_data = CACHE.get(request_id)
    if not cached_data: raise HTTPException(status_code=404, detail="Request ID not found.")
    image_buffer = create_tcc_image(cached_data["tb_data"], cached_data["candidate_labels"], mode='candidates')
    if not image_buffer: raise HTTPException(status_code=500, detail="Failed to generate image.")
    return StreamingResponse(image_buffer, media_type="image/png")

@app.get("/image/filtered/{request_id}")
def get_filtered_image(request_id: str):
    cached_data = CACHE.get(request_id)
    if not cached_data: raise HTTPException(status_code=404, detail="Request ID not found.")
    image_buffer = create_tcc_image(cached_data["tb_data"], cached_data["final_labels"], cached_data["tcc_results"], mode='filtered')
    if not image_buffer: raise HTTPException(status_code=500, detail="Failed to generate image.")
    return StreamingResponse(image_buffer, media_type="image/png")

# --- NEW: World Map Image Endpoint ---
@app.get("/image/world_map/{request_id}")
def get_world_map_image(request_id: str):
    """Returns a world map image with TCCs plotted."""
    cached_data = CACHE.get(request_id)
    if not cached_data: raise HTTPException(status_code=404, detail="Request ID not found or expired.")
    
    image_buffer = create_world_map_image(cached_data["tcc_results"])
    if not image_buffer: raise HTTPException(status_code=500, detail="Failed to generate world map image.")
    return StreamingResponse(image_buffer, media_type="image/png")


@app.get("/image/final_labeled/{request_id}")
def get_final_labeled_image(request_id: str):
    cached_data = CACHE.get(request_id)
    if not cached_data: raise HTTPException(status_code=404, detail="Request ID not found or expired.")
    image_buffer = create_tcc_image(cached_data["tb_data"], cached_data["final_labels"], cached_data["tcc_results"], mode='final_labeled')
    if not image_buffer: raise HTTPException(status_code=500, detail="Failed to generate final labeled image.")
    
    if request_id in CACHE:
        del CACHE[request_id]
        
    return StreamingResponse(image_buffer, media_type="image/png")