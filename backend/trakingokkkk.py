# backend/main.py - Version 5.0.1 (BUGFIX for Data Artifacts)

from fastapi import FastAPI, UploadFile, File, HTTPException, Form
from fastapi.responses import StreamingResponse
from fastapi.middleware.cors import CORSMiddleware
import h5py
import numpy as np
import pandas as pd
from skimage.measure import label, regionprops_table, find_contours
import pyproj
from math import radians, sin, cos, sqrt, atan2
import traceback
import tempfile
import os
import io
import uuid
from typing import List
from datetime import datetime

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import cartopy.crs as ccrs

# --- FastAPI App Setup ---
app = FastAPI(title="ISRO TCC Detection and Tracking API", version="5.0.1")
CACHE = {}
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# --- Core Scientific and Helper Functions ---
def haversine_distance(lat1, lon1, lat2, lon2):
    R = 6371
    if any(v is None or not np.isfinite(v) for v in [lat1, lon1, lat2, lon2]): return float('inf')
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
    try:
        fig, ax = plt.subplots(figsize=(8, 8), dpi=150)
        plot_data = np.ma.filled(tb_data, fill_value=np.nan)
        ax.imshow(plot_data, cmap='gray_r', vmin=190, vmax=320)
        title, clusters_to_plot_ids = "INSAT-3D Thermal (TIR1) Image", []
        if mode == 'candidates':
            title = f'Identified TCC Candidates (N = {np.max(labeled_clusters)})'
            clusters_to_plot_ids = np.unique(labeled_clusters)[1:]
        elif tcc_results and mode in ['filtered', 'final_labeled']:
            title = f'Final Tropical TCCs with IDs (N = {len(tcc_results)})'
            clusters_to_plot_ids = [int(float(tcc['tcc_id'].split('-')[-1])) for tcc in tcc_results]
        if clusters_to_plot_ids:
            cmap = plt.get_cmap('nipy_spectral', len(clusters_to_plot_ids))
            for i, label_id in enumerate(clusters_to_plot_ids):
                cluster_mask = labeled_clusters == label_id
                overlay = np.zeros((*plot_data.shape, 4)); overlay[cluster_mask] = cmap(i)
                ax.imshow(overlay, alpha=0.7)
                props = regionprops_table(cluster_mask.astype(int), properties=['centroid'])
                if props['centroid-0'].size > 0:
                    y, x = props['centroid-0'][0], props['centroid-1'][0]
                    tcc_id_text = f"{label_id}"
                    ax.text(x, y, tcc_id_text, color='white', weight='bold', ha='center', va='center',
                            bbox=dict(facecolor='black', alpha=0.5, pad=0.2, edgecolor='none'))
        ax.set_title(title); ax.axis('off')
        buf = io.BytesIO(); fig.savefig(buf, format='png', bbox_inches='tight', pad_inches=0)
        plt.close(fig); buf.seek(0); return buf
    except Exception:
        traceback.print_exc(); return None
        
def create_world_map_image(tcc_results):
    try:
        if not tcc_results: return None
        fig = plt.figure(figsize=(12, 6), dpi=150)
        ax = fig.add_subplot(1, 1, 1, projection=ccrs.PlateCarree()); ax.set_global()
        ax.coastlines(); ax.stock_img(); ax.gridlines(draw_labels=True, dms=True, x_inline=False, y_inline=False)
        for tcc in tcc_results:
            lon, lat = tcc['longitude'], tcc['latitude']
            ax.plot(lon, lat, 'ro', markersize=5, transform=ccrs.Geodetic())
            label_text = str(int(float(tcc['tcc_id'].split('-')[1])))
            ax.text(lon + 0.5, lat + 0.5, label_text, transform=ccrs.Geodetic(),
                    color='white', fontsize=8, weight='bold', bbox=dict(facecolor='red', alpha=0.7, boxstyle='round,pad=0.2'))
        ax.set_title(f"Detected Tropical Cloud Clusters (N = {len(tcc_results)})")
        buf = io.BytesIO(); fig.savefig(buf, format='png', bbox_inches='tight', pad_inches=0.1)
        plt.close(fig); buf.seek(0); return buf
    except Exception:
        traceback.print_exc(); return None

# --- Main Analysis Function for a Single File ---
def analyze_data_from_file(file_path):
    with h5py.File(file_path, 'r') as hf:
        if 'TIR1_BT' in hf:
            tb_data = np.squeeze(hf['TIR1_BT'][()])
        elif 'IMG_TIR1' in hf and 'IMG_TIR1_TEMP' in hf:
            dn_image = np.squeeze(hf['IMG_TIR1'][:])
            lut = hf['IMG_TIR1_TEMP'][:]
            dn_fill_value = hf['IMG_TIR1'].attrs.get('_FillValue', 1023)
            tb_data = np.full(dn_image.shape, -999.0, dtype=np.float32) 
            valid_dn_mask = (dn_image != dn_fill_value)
            tb_data[valid_dn_mask] = lut[dn_image[valid_dn_mask]]
        else:
            raise ValueError("HDF5 file does not contain recognizable temperature data ('TIR1_BT' or 'IMG_TIR1'/'IMG_TIR1_TEMP').")
        
        y_coords_meters, x_coords_meters = hf['Y'][()], hf['X'][()]
        proj_info = hf['Projection_Information']
        insat_mercator_proj = pyproj.Proj(proj='merc', lon_0=proj_info.attrs['longitude_of_projection_origin'][0], lat_ts=proj_info.attrs['standard_parallel'][0], x_0=0, y_0=0, a=proj_info.attrs['semi_major_axis'][0], b=proj_info.attrs['semi_minor_axis'][0], units='m')
        wgs84_proj = pyproj.Proj(proj='latlong', datum='WGS84')
        transformer = pyproj.Transformer.from_proj(insat_mercator_proj, wgs84_proj, always_xy=True)
        x_grid_meters, y_grid_meters = np.meshgrid(np.squeeze(x_coords_meters), np.squeeze(y_coords_meters))
        lon_data, lat_data = transformer.transform(x_grid_meters, y_grid_meters)
    
    # MODIFICATION: More robust masking to filter out data artifacts (e.g., 0 Kelvin)
    invalid_mask = (tb_data == -999.0) | (tb_data < 150) # Any temp below 150K is invalid
    tb_data_masked = np.ma.masked_where(invalid_mask, tb_data)
    
    cold_pixels_mask = tb_data_masked <= 235
    all_labeled_clusters = label(cold_pixels_mask)
    properties_df = pd.DataFrame(regionprops_table(all_labeled_clusters, properties=('label', 'area')))
    
    preliminary_candidates = []
    final_labels = np.zeros_like(all_labeled_clusters)
    
    for index, cluster in properties_df.iterrows():
        cluster_mask = all_labeled_clusters == cluster['label']
        cluster_area_km2 = cluster['area'] * 16.0
        temp_data_for_min = np.where(cluster_mask, tb_data_masked.filled(np.inf), np.inf)
        coldest_pixel_indices = np.unravel_index(np.argmin(temp_data_for_min), tb_data.shape)
        center_lat, center_lon = lat_data[coldest_pixel_indices], lon_data[coldest_pixel_indices]
        pixel_indices = np.argwhere(cluster_mask)
        if len(pixel_indices) == 0: continue
        distances_km = [haversine_distance(center_lat, center_lon, lat_data[y,x], lon_data[y,x]) for y,x in pixel_indices]
        max_radius_km = max(distances_km) if distances_km else 0
        region = classify_region_by_latitude(center_lat)
        if (cluster_area_km2 >= 34800 and max_radius_km >= 111 and region == "Tropical"):
            final_labels[cluster_mask] = cluster['label']
            cluster_pixels_tb = tb_data_masked[cluster_mask]
            cluster_heights_m = [estimate_cloud_top_height(temp) for temp in cluster_pixels_tb if np.isfinite(temp)]
            contours = find_contours(cluster_mask, 0.5)
            contour_coords = []
            if contours:
                main_contour = sorted(contours, key=len, reverse=True)[0]
                contour_pixels = np.round(main_contour).astype(int)
                contour_pixels[:, 0] = np.clip(contour_pixels[:, 0], 0, lat_data.shape[0] - 1)
                contour_pixels[:, 1] = np.clip(contour_pixels[:, 1], 0, lat_data.shape[1] - 1)
                lats = lat_data[contour_pixels[:, 0], contour_pixels[:, 1]]
                lons = lon_data[contour_pixels[:, 0], contour_pixels[:, 1]]
                contour_coords = list(zip(lats, lons))
            preliminary_candidates.append({
                'tcc_id': f"TCC-{cluster['label']}", 'latitude': round(center_lat, 4), 'longitude': round(center_lon, 4),
                'area_km2': round(cluster_area_km2), 'pixel_count': int(cluster['area']), 
                'mean_tb_c': round(float(cluster_pixels_tb.mean() - 273.15), 2),
                'min_tb_c': round(float(cluster_pixels_tb.min() - 273.15), 2), 'median_tb_c': round(float(np.ma.median(cluster_pixels_tb) - 273.15), 2),
                'std_dev_tb_c': round(float(cluster_pixels_tb.std()), 2), 'max_radius_km': round(max_radius_km, 2),
                'min_radius_km': round(min(d for d in distances_km if d > 0), 2) if any(d > 0 for d in distances_km) else 0, 
                'mean_radius_km': round(np.mean(distances_km), 2),
                'max_cloud_height_m': round(max(cluster_heights_m)) if cluster_heights_m else 0,
                'mean_cloud_height_m': round(np.mean(cluster_heights_m)) if cluster_heights_m else 0,
                'contour_coords': contour_coords, 'region': region
            })
    if not preliminary_candidates: return [], tb_data_masked, all_labeled_clusters, final_labels
    unassigned_tccs = set(c['tcc_id'] for c in preliminary_candidates)
    tcc_map = {c['tcc_id']: c for c in preliminary_candidates}
    final_results = []
    group_counter = 1
    while unassigned_tccs:
        largest_remaining_id = max(unassigned_tccs, key=lambda tcc_id: tcc_map[tcc_id]['area_km2'])
        current_group_ids = set()
        queue = [largest_remaining_id]
        while queue:
            current_id = queue.pop(0)
            if current_id in unassigned_tccs:
                current_group_ids.add(current_id)
                unassigned_tccs.remove(current_id)
                current_tcc = tcc_map[current_id]
                for other_id in list(unassigned_tccs):
                    other_tcc = tcc_map[other_id]
                    distance = haversine_distance(current_tcc['latitude'], current_tcc['longitude'], other_tcc['latitude'], other_tcc['longitude'])
                    if distance <= 1200:
                        queue.append(other_id)
        group_tccs = [tcc_map[tcc_id] for tcc_id in current_group_ids]
        if len(group_tccs) == 1:
            group_tccs[0]['independence_status'] = "INDEPENDENT"
        else:
            group_tccs.sort(key=lambda x: x['area_km2'], reverse=True)
            parent = group_tccs[0]
            parent['independence_status'] = f"PARENT (Group {group_counter})"
            for child in group_tccs[1:]:
                child['independence_status'] = f"CHILD (Group {group_counter})"
            group_counter += 1
        final_results.extend(group_tccs)
    final_results.sort(key=lambda x: int(float(x['tcc_id'].split('-')[1])))
    return final_results, tb_data_masked, all_labeled_clusters, final_labels

# --- Single-file processing API ---
@app.post("/process/detect/")
async def create_upload_file(file: UploadFile = File(...)):
    try:
        temp_file_path = None
        with tempfile.NamedTemporaryFile(delete=False, suffix=".h5") as temp:
            content = await file.read(); temp.write(content); temp_file_path = temp.name
        tcc_results, tb_data, candidate_labels, final_labels = analyze_data_from_file(temp_file_path)
        request_id = str(uuid.uuid4())
        CACHE[request_id] = {"tb_data": tb_data, "candidate_labels": candidate_labels, "final_labels": final_labels, "tcc_results": tcc_results}
        return {"filename": file.filename, "request_id": request_id, "tcc_results": tcc_results}
    except Exception as e:
        traceback.print_exc(); raise HTTPException(status_code=500, detail=f"An error occurred during file processing: {e}")
    finally:
        if temp_file_path and os.path.exists(temp_file_path): os.remove(temp_file_path)

# --- TCC TRACKING LOGIC ---
class TCCTracker:
    def __init__(self, distance_threshold=200):
        self.next_track_id = 1
        self.active_tracks = {}
        self.finished_tracks = {}
        self.distance_threshold = distance_threshold

    def get_new_track_id(self):
        track_id = self.next_track_id
        self.next_track_id += 1
        return f"Track-{track_id}"

    def update(self, tccs_in_frame, timestamp):
        unmatched_tccs = list(tccs_in_frame)
        unmatched_track_ids = set(self.active_tracks.keys())

        for track_id, last_tcc in self.active_tracks.items():
            best_match = None
            min_dist = float('inf')
            for new_tcc in unmatched_tccs:
                dist = haversine_distance(last_tcc['latitude'], last_tcc['longitude'], new_tcc['latitude'], new_tcc['longitude'])
                if dist < self.distance_threshold and dist < min_dist:
                    min_dist = dist
                    best_match = new_tcc
            if best_match:
                best_match['track_id'] = track_id
                best_match['track_status'] = 'PERSISTED'
                best_match['timestamp'] = timestamp
                self.active_tracks[track_id] = best_match
                self.finished_tracks.setdefault(track_id, []).append(best_match)
                unmatched_tccs.remove(best_match)
                unmatched_track_ids.remove(track_id)
        
        for track_id in unmatched_track_ids:
            last_tcc = self.active_tracks[track_id]
            last_tcc['track_status'] = 'DISSIPATED'
            del self.active_tracks[track_id]

        for new_tcc in unmatched_tccs:
            track_id = self.get_new_track_id()
            new_tcc['track_id'] = track_id
            new_tcc['track_status'] = 'NEWLY_FORMED'
            new_tcc['timestamp'] = timestamp
            self.active_tracks[track_id] = new_tcc
            self.finished_tracks.setdefault(track_id, []).append(new_tcc)

def get_timestamp_from_filename(filename: str):
    try:
        parts = filename.split('_')
        date_str = parts[1]
        time_str = parts[2]
        dt_str = f"{date_str}-{time_str}"
        try:
            return datetime.strptime(dt_str, '%d%b%Y-%H%M').isoformat()
        except ValueError:
            return datetime.strptime(dt_str, '%Y%m%d-%H%M').isoformat()
    except Exception:
        return datetime.now().isoformat()

# --- NEW TRACKING API ENDPOINT ---
@app.post("/process/tracking/")
async def process_tracking(files: List[UploadFile] = File(...)):
    temp_dir = tempfile.mkdtemp()
    results_by_timestamp = {}
    
    try:
        file_paths = []
        for file in files:
            temp_file_path = os.path.join(temp_dir, file.filename)
            with open(temp_file_path, "wb") as buffer:
                buffer.write(await file.read())
            file_paths.append((get_timestamp_from_filename(file.filename), temp_file_path))
        
        file_paths.sort(key=lambda x: x[0])

        for timestamp, path in file_paths:
            tcc_results, _, _, _ = analyze_data_from_file(path)
            results_by_timestamp[timestamp] = tcc_results

        tracker = TCCTracker()
        for timestamp in sorted(results_by_timestamp.keys()):
            tracker.update(results_by_timestamp[timestamp], timestamp)
        
        return {"track_data": tracker.finished_tracks, "raw_data": results_by_timestamp}

    except Exception as e:
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        for f in os.listdir(temp_dir):
            os.remove(os.path.join(temp_dir, f))
        os.rmdir(temp_dir)

# --- Image Endpoints for single-file analysis ---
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

@app.get("/image/world_map/{request_id}")
def get_world_map_image(request_id: str):
    cached_data = CACHE.get(request_id)
    if not cached_data: raise HTTPException(status_code=404, detail="Request ID not found.")
    image_buffer = create_world_map_image(cached_data["tcc_results"])
    if not image_buffer: raise HTTPException(status_code=500, detail="Failed to generate image.")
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