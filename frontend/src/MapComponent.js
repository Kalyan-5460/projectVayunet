// frontend/src/MapComponent.js

import React from 'react';
import { MapContainer, TileLayer, Polygon, Polyline, Tooltip, CircleMarker, useMap } from 'react-leaflet';
import ArrowDecorator from './ArrowDecorator';
import LockControl from './LockControl';
import L from 'leaflet';

// Fix for default marker icon
delete L.Icon.Default.prototype._getIconUrl;
L.Icon.Default.mergeOptions({
  iconRetinaUrl: require('leaflet/dist/images/marker-icon-2x.png'),
  iconUrl: require('leaflet/dist/images/marker-icon.png'),
  shadowUrl: require('leaflet/dist/images/marker-shadow.png'),
});

// "Smart View" controller component that respects the lock state
function ChangeView({ center, zoom, isLocked }) {
  const map = useMap();
  React.useEffect(() => {
    // Only fly to the new view if the map is NOT locked
    if (!isLocked && center) {
      map.flyTo(center, zoom, {
        animate: true,
        duration: 1.0,
      });
    }
  }, [center, zoom, map, isLocked]); // Add isLocked to dependency array
  return null;
}

const trackColors = ['#e6194B', '#3cb44b', '#ffe119', '#4363d8', '#f58231', '#911eb4', '#42d4f4', '#f032e6', '#bfef45', '#fabed4', '#469990', '#dcbeff', '#9A6324', '#fffac8', '#800000', '#aaffc3', '#808000', '#ffd8b1', '#000075', '#a9a9a9'];
const getColorForTrack = (trackId) => {
    const idNum = parseInt(trackId.split('-')[1], 10);
    return trackColors[idNum % trackColors.length];
};

function MapComponent({ trackData, currentFrameTCCs, timestamps, currentTimeIndex, onTrackSelect, selectedTrackId, trackingDirection, isViewLocked, toggleViewLock }) {
  const initialPosition = [10, 80];
  const currentTimestamp = timestamps[currentTimeIndex];

  const view = React.useMemo(() => {
    if (selectedTrackId && trackData && trackData[selectedTrackId]) {
      const history = trackData[selectedTrackId];
      const currentStepData = history.find(step => step.timestamp === currentTimestamp);
      if (currentStepData) {
        return { center: [currentStepData.latitude, currentStepData.longitude], zoom: 6 };
      }
    }
    return { center: initialPosition, zoom: 4 };
  }, [selectedTrackId, currentTimeIndex, trackData, timestamps]);

  return (
    <MapContainer center={view.center} zoom={view.zoom} style={{ height: '100%', width: '100%' }}>
      <ChangeView center={view.center} zoom={view.zoom} isLocked={isViewLocked} />
      <TileLayer url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png" />
      <LockControl isLocked={isViewLocked} toggleLock={toggleViewLock} />

      {trackData && Object.entries(trackData).map(([trackId, history]) => {
          const currentIndexInHistory = history.findIndex(h => h.timestamp === currentTimestamp);
          if (currentIndexInHistory === -1) return null; 

          // Smart path and arrow rendering based on direction
          let trackPath, arrowPath;
          if (trackingDirection === 'forward') {
            // Path from the beginning of time to the current frame
            trackPath = history.slice(0, currentIndexInHistory + 1).map(h => [h.latitude, h.longitude]);
            arrowPath = trackPath;
          } else { // Backward tracking
            // Path from the current frame to the end of time
            trackPath = history.slice(currentIndexInHistory).map(h => [h.latitude, h.longitude]);
            // For backward arrow, we need to point from the *next* step (in the full history) to the *current* one
            if (currentIndexInHistory < history.length - 1) {
              const currentPoint = history[currentIndexInHistory];
              const nextPoint = history[currentIndexInHistory + 1];
              arrowPath = [
                [nextPoint.latitude, nextPoint.longitude], 
                [currentPoint.latitude, currentPoint.longitude]
              ];
            } else {
              arrowPath = []; // No arrow at the very beginning of the track
            }
          }
          
          return (
            <React.Fragment key={`track-group-${trackId}`}>
              <Polyline positions={trackPath} color="black" weight={2} opacity={0.8} dashArray="8, 12" />
              {trackPath.map((point, index) => (
                <CircleMarker
                  key={`dot-${trackId}-${index}`}
                  center={point}
                  radius={4}
                  pathOptions={{ color: 'black', fillColor: 'black', fillOpacity: 1 }}
                />
              ))}
              {arrowPath.length > 1 && (
                <ArrowDecorator positions={arrowPath} color="black" />
              )}
            </React.Fragment>
          );
      })}

      {currentFrameTCCs.map(tcc => {
        const trackColor = getColorForTrack(tcc.track_id);
        const isSelected = tcc.track_id === selectedTrackId;
        return (
          <Polygon
            key={tcc.tcc_id}
            positions={tcc.contour_coords}
            pathOptions={{ color: trackColor, weight: isSelected ? 5 : 3, fillOpacity: isSelected ? 0.6 : 0.4 }}
            eventHandlers={{ click: () => onTrackSelect(tcc.track_id) }}
          >
            <Tooltip permanent direction="center" className="tcc-label" opacity={0.9}>
              {tcc.track_id.split('-')[1]}
            </Tooltip>
          </Polygon>
        );
      })}
    </MapContainer>
  );
}

export default MapComponent;