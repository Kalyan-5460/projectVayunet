// frontend/src/LockControl.js

import { useEffect } from 'react';
import { useMap } from 'react-leaflet';
import L from 'leaflet';
import { FaLock, FaLockOpen } from 'react-icons/fa';
import ReactDOM from 'react-dom/client';

function LockControl({ isLocked, toggleLock }) {
  const map = useMap();

  useEffect(() => {
    const control = L.control({ position: 'topleft' });

    control.onAdd = () => {
      const div = L.DomUtil.create('div', 'leaflet-bar leaflet-control leaflet-control-custom');
      
      const LockButton = () => (
        <button
          onClick={(e) => {
            // Stop propagation to prevent map click events
            L.DomEvent.stopPropagation(e);
            toggleLock();
          }}
          title={isLocked ? "Unlock Map View" : "Lock Map View"}
          className={isLocked ? 'locked' : ''}
        >
          {isLocked ? <FaLock /> : <FaLockOpen />}
        </button>
      );

      // Use React to render the button
      const root = ReactDOM.createRoot(div);
      root.render(<LockButton />);
      
      return div;
    };

    control.addTo(map);

    return () => {
      map.removeControl(control);
    };
  }, [map, isLocked, toggleLock]); // Re-create control if state changes

  return null;
}

export default LockControl;