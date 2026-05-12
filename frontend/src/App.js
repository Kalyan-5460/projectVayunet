// frontend/src/App.js

import React, { useState, useEffect, useMemo } from 'react';
import axios from 'axios';
import FileUploadPanel from './FileUploadPanel';
import PlaybackControls from './PlaybackControls';
import MapComponent from './MapComponent';
import TrackInspector from './TrackInspector';
import FrameDataTable from './FrameDataTable';
import './App.css';

const API_URL = 'http://127.0.0.1:8000';

function App() {
  const [, setFiles] = useState([]);
  // const [files, setFiles] = useState([]);
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState(null);

  const [trackData, setTrackData] = useState(null);
  const [rawDataByTime, setRawDataByTime] = useState(null);
  
  const [currentTimeIndex, setCurrentTimeIndex] = useState(0);
  const [isPlaying, setIsPlaying] = useState(false);
  const [selectedTrackId, setSelectedTrackId] = useState(null);
  const [trackingDirection, setTrackingDirection] = useState('forward');

  const timestamps = useMemo(() => rawDataByTime ? Object.keys(rawDataByTime).sort() : [], [rawDataByTime]);
  const currentFrameTCCs = useMemo(() => {
    if (!rawDataByTime || timestamps.length === 0) return [];
    const currentTimestamp = timestamps[currentTimeIndex];
    return rawDataByTime[currentTimestamp] || [];
  }, [rawDataByTime, timestamps, currentTimeIndex]);

  useEffect(() => {
    if (isPlaying && timestamps.length > 0) {
      const interval = setInterval(() => {
        if (trackingDirection === 'forward') {
          setCurrentTimeIndex(prevIndex => (prevIndex + 1) % timestamps.length);
        } else {
          setCurrentTimeIndex(prevIndex => (prevIndex > 0 ? prevIndex - 1 : timestamps.length - 1));
        }
      }, 500); 
      return () => clearInterval(interval);
    }
  }, [isPlaying, timestamps.length, trackingDirection]);

  const handleProcess = async (selectedFiles) => {
    setIsLoading(true);
    setError(null);
    setTrackData(null);
    setRawDataByTime(null);
    setCurrentTimeIndex(0);
    setSelectedTrackId(null);
    setTrackingDirection('forward'); // Reset to forward on new process
    const formData = new FormData();
    selectedFiles.forEach(file => { formData.append('files', file); });
    try {
      const response = await axios.post(`${API_URL}/process/tracking/`, formData);
      setTrackData(response.data.track_data);
      const enrichedRawData = {};
      const trackMap = {};
      Object.entries(response.data.track_data).forEach(([trackId, history]) => {
          history.forEach(step => { trackMap[step.tcc_id] = trackId; });
      });
      Object.entries(response.data.raw_data).forEach(([timestamp, tccs]) => {
          enrichedRawData[timestamp] = tccs.map(tcc => ({ ...tcc, track_id: trackMap[tcc.tcc_id] || 'N/A' }));
      });
      setRawDataByTime(enrichedRawData);
    } catch (err) {
      setError(err.response?.data?.detail || 'An error occurred during tracking.');
    } finally {
      setIsLoading(false);
    }
  };

  const handleTrackSelect = (trackId) => {
    setSelectedTrackId(trackId);
    setIsViewLocked(false); 
    if (trackData && trackData[trackId]) {
        const firstTimestamp = trackData[trackId][0].timestamp;
        const index = timestamps.findIndex(ts => ts === firstTimestamp);
        if(index !== -1) setCurrentTimeIndex(index);
    }
  };
  
  // MODIFICATION: Handle direction change from the new dropdown
  const handleDirectionChange = (newDirection) => {
    setTrackingDirection(newDirection);
    // Reset the time slider to the appropriate end
    if (newDirection === 'forward') {
      setCurrentTimeIndex(0);
    } else {
      setCurrentTimeIndex(timestamps.length - 1);
    }
  };

  const [isViewLocked, setIsViewLocked] = useState(false);
  const toggleViewLock = () => setIsViewLocked(prev => !prev);

  return (
    <div className="app-container">
      <header className="app-header"><h1>ISRO TCC Detection & Tracking System</h1></header>
      <div className="main-content">
        <div className="left-panel">
          <FileUploadPanel onProcess={handleProcess} isLoading={isLoading} setFiles={setFiles} />
          {error && <p className="error-message">{error}</p>}
          {timestamps.length > 0 && (
            <PlaybackControls
              currentTimeIndex={currentTimeIndex} timestamps={timestamps}
              isPlaying={isPlaying} onPlayPause={() => setIsPlaying(!isPlaying)}
              onSliderChange={(e) => setCurrentTimeIndex(parseInt(e.target.value, 10))}
              onSetIndex={setCurrentTimeIndex}
              trackingDirection={trackingDirection} 
              onDirectionChange={handleDirectionChange} // Pass new handler
            />
          )}
          {selectedTrackId && trackData && (
             <TrackInspector trackId={selectedTrackId} trackHistory={trackData[selectedTrackId]} />
          )}
        </div>
        <div className="right-panel">
          <div className="map-container">
            <MapComponent
              trackData={trackData} currentFrameTCCs={currentFrameTCCs}
              timestamps={timestamps} currentTimeIndex={currentTimeIndex}
              onTrackSelect={handleTrackSelect} selectedTrackId={selectedTrackId}
              trackingDirection={trackingDirection}
              isViewLocked={isViewLocked} toggleViewLock={toggleViewLock}
            />
          </div>
          <div className="table-container">
            <FrameDataTable 
                tccsForFrame={currentFrameTCCs}
                selectedTrackId={selectedTrackId}
                onTrackSelect={handleTrackSelect}
            />
          </div>
        </div>
      </div>
    </div>
  );
}

export default App;