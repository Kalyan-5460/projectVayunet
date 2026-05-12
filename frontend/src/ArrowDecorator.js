// frontend/src/ArrowDecorator.js

import { useEffect } from 'react';
import { useMap } from 'react-leaflet';
import 'leaflet-polylinedecorator';
import L from 'leaflet';

function ArrowDecorator({ positions, color }) {
  const map = useMap();

  useEffect(() => {
    if (!map || positions.length < 2) return;

    const decorator = L.polylineDecorator(positions, {
      patterns: [
        {
          offset: '100%',
          repeat: 0,
          symbol: L.Symbol.arrowHead({
            // MODIFICATION: Increased arrow size
            pixelSize: 20,
            pathOptions: {
              fillOpacity: 1,
              weight: 0,
              color: color,
            },
          }),
        },
      ],
    });

    decorator.addTo(map);

    return () => {
      map.removeLayer(decorator);
    };
  }, [map, positions, color]);

  return null;
}

export default ArrowDecorator;