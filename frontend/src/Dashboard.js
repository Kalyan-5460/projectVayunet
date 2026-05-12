import React, { useState, useCallback } from 'react';
import axios from 'axios';
import MapComponent from './MapComponent';
import ResultsTable from './ResultsTable';
import './Dashboard.css'; 
import { FaCloudUploadAlt, FaCogs, FaRulerCombined } from 'react-icons/fa';
// MODIFICATION 2: Import the image viewer
import ImageViewer from 'react-simple-image-viewer'; 

// Define the base URL for your backend
const API_URL = 'http://127.0.0.1:8000';

function Dashboard() {
  // State Management
  const [file, setFile] = useState(null);
  const [fileName, setFileName] = useState('');
  const [tccData, setTccData] = useState([]);
  const [selectedTcc, setSelectedTcc] = useState(null);
  const [requestId, setRequestId] = useState(null);
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState(null);

  // MODIFICATION 2: State for the image viewer
  const [currentImage, setCurrentImage] = useState(0);
  const [isViewerOpen, setIsViewerOpen] = useState(false);
  const [images, setImages] = useState([]);


  const handleFileChange = (e) => {
    const selectedFile = e.target.files[0];
    if (selectedFile) {
      setFile(selectedFile);
      setFileName(selectedFile.name);
    }
  };

  const handleProcessClick = async () => {
    if (!file) {
      setError('Please select a file first.');
      return;
    }

    setIsLoading(true);
    setError(null);
    setTccData([]);
    setSelectedTcc(null);
    setRequestId(null);
    setImages([]); // Clear old images

    const formData = new FormData();
    formData.append('file', file);

    try {
      const response = await axios.post(`${API_URL}/process/detect/`, formData);
      const results = response.data.tcc_results;
      const reqId = response.data.request_id;
      
      setTccData(results);
      setRequestId(reqId);

      if (results.length > 0) {
        setSelectedTcc(results[0]); 
      }
      
      // MODIFICATION 2: Set up image URLs for the viewer
      setImages([
          `${API_URL}/image/thermal_base/${reqId}`,
          `${API_URL}/image/filtered/${reqId}`
      ]);

    } catch (err) {
      console.error('Error processing file:', err);
      const detail = err.response?.data?.detail || 'An unknown error occurred.';
      setError(`Error: ${detail}`);
    } finally {
      setIsLoading(false);
    }
  };
  
  // MODIFICATION 2: Functions to open and close the image viewer
  const openImageViewer = useCallback((index) => {
    setCurrentImage(index);
    setIsViewerOpen(true);
  }, []);

  const closeImageViewer = () => {
    setCurrentImage(0);
    setIsViewerOpen(false);
  };

  const handleRowClick = (tcc) => {
    setSelectedTcc(tcc);
  };
  
  const handleMarkerClick = (tccId) => {
      const tcc = tccData.find(t => t.tcc_id === tccId);
      setSelectedTcc(tcc);
  }

  return (
    <div className="dashboard-page">
      <header className="dashboard-header">
        <h1>ISRO TCC Detection System</h1>
      </header>
      
      <main className="dashboard-main">
        <section className="top-section">
          <div className="info-card">
            <h3><FaCloudUploadAlt /> INSAT-3D Data Upload</h3>
            <p>Select an HDF5 (.h5) file.</p>
            <div className="file-upload-wrapper">
                <input type="file" id="file-input" onChange={handleFileChange} accept=".h5,.hdf5" hidden />
                <label htmlFor="file-input" className="file-label">Choose File</label>
                <span className="file-name">{fileName || 'No file selected'}</span>
            </div>
            <button onClick={handleProcessClick} disabled={isLoading || !file}>
              {isLoading ? 'Processing...' : 'Start TCC Detection'}
            </button>
            {error && <p className="error-message">{error}</p>}
          </div>

          <div className="info-card">
            <h3><FaCogs /> Processing Pipeline</h3>
            <ul>
              <li>Data Upload</li>
              <li>Temp Filtering</li>
              <li>Cloud Segmentation</li>
              <li>Size Filtering</li>
              <li>Feature Extraction</li>
            </ul>
          </div>

          <div className="info-card">
            <h3><FaRulerCombined /> Detection Parameters</h3>
            {/* MODIFICATION 1: Added Min Radius and Region Filter */}
            <div className="param-grid">
              <span>IRBT Threshold:</span><strong>≤ 235K</strong>
              <span>Min Area:</span><strong>≥ 34,800 km²</strong>
              <span>Min Radius:</span><strong>≥ 111 km</strong>
              <span>Region Filter:</span><strong>Tropical</strong>
            </div>
          </div>
        </section>
        
        {tccData.length > 0 && (
          <section className="summary-section">
            <ResultsTable 
              tccData={tccData}
              selectedTcc={selectedTcc}
              onRowClick={handleRowClick}
            />
          </section>
        )}

        {requestId && (
          <>
            <section className="image-section">
              {/* MODIFICATION 2: Added onClick handlers to open the viewer */}
              <div className="image-container clickable" onClick={() => openImageViewer(0)}>
                <h4>INSAT-3D Thermal (TIR1) Image</h4>
                <img src={images[0]} alt="Base Thermal Satellite"/>
              </div>
              <div className="image-container clickable" onClick={() => openImageViewer(1)}>
                <h4>Filtered TCCs on Thermal Image</h4>
                <img src={images[1]} alt="Filtered TCCs Overlay"/>
              </div>
            </section>

            <section className="map-section">
              {/* MODIFICATION 3: Updated the heading */}
              <h4>TCCs Detection on World Map</h4>
              <MapComponent
                  tccs={tccData}
                  selectedTcc={selectedTcc}
                  onMarkerClick={handleMarkerClick}
              />
            </section>
          </>
        )}
      </main>
      
      {/* MODIFICATION 2: The Image Viewer component itself */}
      {isViewerOpen && (
        <ImageViewer
          src={images}
          currentIndex={currentImage}
          onClose={closeImageViewer}
          disableScroll={true}
          backgroundStyle={{
            backgroundColor: 'rgba(0,0,0,0.9)'
          }}
          closeOnClickOutside={true}
        />
      )}
    </div>
  );
}

export default Dashboard;