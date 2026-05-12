// frontend/src/ResultsTable.js

import React from 'react';

function ResultsTable({ tccData, selectedTcc, onRowClick }) {
  const headers = [
    'ID', 'Independence', 'Lat', 'Lon', 'Pixel Count', 'Mean Temp (°C)', 'Min Temp (°C)', 
    'Median Temp (°C)', 'Std Dev Temp', 'Max Radius (km)', 'Min Radius (km)', 
    'Mean Radius (km)', 'Max Height (m)', 'Mean Height (m)', 'Area (km²)'
  ];

  // Helper function to get the correct CSS class for the status
  const getStatusClass = (status) => {
    if (!status) return '';
    if (status.includes('PARENT')) return 'status-parent';
    if (status.includes('CHILD')) return 'status-child';
    if (status.includes('INDEPENDENT')) return 'status-independent';
    return '';
  };

  return (
    <div className="results-container">
      <h3>Detection Summary</h3>
      <p className="found-count">Found {tccData.length} TCCs.</p>
      <div className="table-wrapper">
        <table className="results-table">
          <thead>
            <tr>
              {headers.map(header => <th key={header}>{header}</th>)}
            </tr>
          </thead>
          <tbody>
            {tccData.map(tcc => (
              <tr 
                key={tcc.tcc_id} 
                onClick={() => onRowClick(tcc)}
                className={selectedTcc?.tcc_id === tcc.tcc_id ? 'active' : ''}
              >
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

export default ResultsTable;