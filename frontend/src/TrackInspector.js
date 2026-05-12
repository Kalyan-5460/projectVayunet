// frontend/src/TrackInspector.js

import React from 'react';
import { FaInfoCircle, FaRuler, FaThermometerHalf, FaWind } from 'react-icons/fa';

function TrackInspector({ trackId, trackHistory }) {
  if (!trackHistory) return null;

  return (
    <div className="card track-inspector">
      <h3><FaInfoCircle /> Track Inspector: {trackId}</h3>
      <div className="track-history-list">
        {trackHistory.map((step, index) => (
          <div key={index} className="history-step">
            <div className="history-header">
              {/* MODIFICATION: Use toUTCString() here as well */}
              <strong>{new Date(step.timestamp).toUTCString().replace(' GMT', '')}</strong>
              <span className={`status-badge status-${step.track_status.toLowerCase()}`}>{step.track_status}</span>
            </div>
            <div className="history-details">
              <div><FaRuler /> Area: {step.area_km2.toLocaleString()} km²</div>
              <div><FaThermometerHalf /> Min Temp: {step.min_tb_c}°C</div>
              <div><FaWind /> Max Height: {step.max_cloud_height_m.toLocaleString()} m</div>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}

export default TrackInspector;