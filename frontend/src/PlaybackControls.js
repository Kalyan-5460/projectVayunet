// frontend/src/PlaybackControls.js

import React from 'react';
import { FaPlay, FaPause, FaStepBackward, FaStepForward } from 'react-icons/fa';

function PlaybackControls({
  currentTimeIndex,
  timestamps,
  isPlaying,
  onPlayPause,
  onSliderChange,
  onSetIndex,
  trackingDirection,
  onDirectionChange // MODIFICATION: Receive new handler
}) {
  const handlePrev = () => {
    onSetIndex(prev => (prev > 0 ? prev - 1 : timestamps.length - 1));
  };

  const handleNext = () => {
    onSetIndex(prev => (prev < timestamps.length - 1 ? prev + 1 : 0));
  };
  
  const currentTimestamp = timestamps[currentTimeIndex] 
    ? new Date(timestamps[currentTimeIndex]).toLocaleString('en-US', {
        year: 'numeric', month: '2-digit', day: '2-digit',
        hour: '2-digit', minute: '2-digit', second: '2-digit',
        hour12: true, timeZone: 'UTC'
      }) + ' UTC'
    : 'N/A';

  return (
    <div className="card playback-controls">
      <h3>Animation Controls</h3>
      <div className="timestamp-display">{currentTimestamp}</div>
      <input
        type="range"
        min="0"
        max={timestamps.length - 1}
        value={currentTimeIndex}
        onChange={onSliderChange}
        className="time-slider"
      />
      <div className="buttons-container">
        <button onClick={handlePrev} title="Previous Frame"><FaStepBackward /></button>
        <button onClick={onPlayPause} className="play-pause-btn" title={isPlaying ? 'Pause' : 'Play'}>
          {isPlaying ? <FaPause /> : <FaPlay />}
        </button>
        <button onClick={handleNext} title="Next Frame"><FaStepForward /></button>
      </div>
      
      {/* MODIFICATION: Replace toggle button with a dropdown */}
      <div className="direction-control">
        <label htmlFor="direction-select">Tracking Mode:</label>
        <select 
          id="direction-select"
          value={trackingDirection} 
          onChange={(e) => onDirectionChange(e.target.value)}
          className="direction-select"
        >
          <option value="forward">Forward</option>
          <option value="backward">Backward</option>
        </select>
      </div>
    </div>
  );
}

export default PlaybackControls;