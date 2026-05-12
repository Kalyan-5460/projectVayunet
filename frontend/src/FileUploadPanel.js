import React, { useState, useMemo } from 'react';
import { FaCloudUploadAlt, FaRocket } from 'react-icons/fa';

function FileUploadPanel({ onProcess, isLoading, setFiles: setParentFiles }) {
  const [localFiles, setLocalFiles] = useState([]);

  const handleFileChange = (e) => {
    const newFiles = Array.from(e.target.files);
    setLocalFiles(prevFiles => {
        const allFiles = [...prevFiles, ...newFiles];
        // Remove duplicates based on name
        const uniqueFiles = allFiles.filter((file, index, self) =>
            index === self.findIndex((f) => f.name === file.name)
        );
        return uniqueFiles;
    });
  };

  const sortedFiles = useMemo(() => {
    // A simple sort based on filename, assuming format like '..._YYYYMMDD_HHMM_...'
    return [...localFiles].sort((a, b) => a.name.localeCompare(b.name));
  }, [localFiles]);
  
  const handleProcessClick = () => {
      setParentFiles(sortedFiles);
      onProcess(sortedFiles);
  }

  return (
    <div className="card">
      <h3><FaCloudUploadAlt /> Upload Time Series Data</h3>
      <p>Select multiple HDF5 (.h5) files to track TCCs over time.</p>
      <input
        type="file"
        id="multi-file-input"
        multiple
        onChange={handleFileChange}
        accept=".h5,.hdf5"
        hidden
      />
      <label htmlFor="multi-file-input" className="file-label">
        Select Files
      </label>

      <div className="file-list">
        {sortedFiles.length > 0 ? (
          <ul>
            {sortedFiles.map(file => (
              <li key={file.name}>{file.name}</li>
            ))}
          </ul>
        ) : (
          <p className="placeholder">No files selected.</p>
        )}
      </div>

      <button onClick={handleProcessClick} disabled={isLoading || localFiles.length < 2}>
        <FaRocket /> {isLoading ? 'Processing...' : `Track ${localFiles.length} Files`}
      </button>
    </div>
  );
}

export default FileUploadPanel;