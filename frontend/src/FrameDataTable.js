import React from 'react';

function FrameDataTable({ tccsForFrame, selectedTrackId, onTrackSelect }) {
  const headers = [
    'Track ID', 'TCC ID', 'Independence', 'Lat', 'Lon', 'Pixel Count', 'Mean Temp (°C)', 'Min Temp (°C)', 
    'Median Temp (°C)', 'Std Dev Temp', 'Max Radius (km)', 'Min Radius (km)', 
    'Mean Radius (km)', 'Max Height (m)', 'Mean Height (m)', 'Area (km²)'
  ];

  const getStatusClass = (status) => {
    if (!status) return '';
    if (status.includes('PARENT')) return 'status-parent';
    if (status.includes('CHILD')) return 'status-child';
    if (status.includes('INDEPENDENT')) return 'status-independent';
    return '';
  };
  
  if (!tccsForFrame || tccsForFrame.length === 0) {
      return (
          <div className="card frame-data-table">
              <h3>Detections in Current Frame</h3>
              <p className="placeholder">No TCCs detected at this timestamp.</p>
          </div>
      )
  }

  return (
    <div className="card frame-data-table">
      <h3>Detections in Current Frame ({tccsForFrame.length})</h3>
      <div className="table-wrapper">
        <table className="results-table">
          <thead>
            <tr>
              {headers.map(header => <th key={header}>{header}</th>)}
            </tr>
          </thead>
          <tbody>
            {tccsForFrame.map(tcc => (
              <tr 
                key={tcc.tcc_id} 
                onClick={() => onTrackSelect(tcc.track_id)}
                className={selectedTrackId === tcc.track_id ? 'active' : ''}
              >
                <td>{tcc.track_id.split('-')[1]}</td>
                <td>{tcc.tcc_id.split('-')[1]}</td>
                <td className={getStatusClass(tcc.independence_status)}>
                  {tcc.independence_status}
                </td>
                <td>{tcc.latitude.toFixed(4)}</td>
                <td>{tcc.longitude.toFixed(4)}</td>
                <td>{tcc.pixel_count.toLocaleString()}</td>
                <td>{tcc.mean_tb_c}</td>
                <td>{tcc.min_tb_c}</td>
                <td>{tcc.median_tb_c}</td>
                <td>{tcc.std_dev_tb_c}</td>
                <td>{tcc.max_radius_km}</td>
                <td>{tcc.min_radius_km}</td>
                <td>{tcc.mean_radius_km}</td>
                <td>{tcc.max_cloud_height_m.toLocaleString()}</td>
                <td>{tcc.mean_cloud_height_m.toLocaleString()}</td>
                <td>{tcc.area_km2.toLocaleString()}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}

export default FrameDataTable;