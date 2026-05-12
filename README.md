# ISRO TCC Detection & Tracking System 🛰️

React + FastAPI based project for Tropical Cloud Cluster (TCC) detection and tracking using `.h5` / `.hdf5` satellite data files.

---

# 📁 Project Structure

```text
projectVayunet/
│
├── backend/      # FastAPI backend
├── frontend/     # React frontend
└── data/         # HDF5 satellite files
```

---

# 🚀 1. Clone the Project

```bash
git clone YOUR_GITHUB_REPO_LINK
cd projectVayunet
```

Example:

```bash
git clone https://github.com/your-username/your-repo-name.git
cd projectVayunet
```

---

# 🧹 2. Remove Old Generated Files

Before running the project, delete old virtual environments and node modules.

## Windows PowerShell

```powershell
Remove-Item -Recurse -Force backend/venv
Remove-Item -Recurse -Force frontend/node_modules
Remove-Item -Force frontend/package-lock.json
```

If any folder does not exist, ignore the error.

## macOS / Linux

```bash
rm -rf backend/venv
rm -rf frontend/node_modules
rm -f frontend/package-lock.json
```

---

# ⚙️ 3. Backend Setup

Go to backend folder:

```bash
cd backend
```

## Create Virtual Environment

### Windows

```powershell
py -m venv venv
```

### macOS / Linux

```bash
python3 -m venv venv
```

---

## Activate Virtual Environment

### Windows PowerShell

```powershell
.\venv\Scripts\Activate.ps1
```

### macOS / Linux

```bash
source venv/bin/activate
```

---

## Install Backend Dependencies

```bash
pip install --upgrade pip
pip install -r requirements.txt
```

---

## Start Backend Server

```bash
python -m uvicorn main:app --reload --host 127.0.0.1 --port 8000
```

Backend URL:

```text
http://127.0.0.1:8000
```

Swagger API Docs:

```text
http://127.0.0.1:8000/docs
```

Keep this terminal running.

---

# 💻 4. Frontend Setup

Open a new terminal from the project root.

Go to frontend folder:

```bash
cd frontend
```

---

## Install Frontend Dependencies

```bash
npm install
```

If `react-scripts` error occurs:

```bash
npm install react-scripts@5.0.1 --save
```

---

## Start Frontend

```bash
npm start
```

Frontend URL:

```text
http://localhost:3000
```

---

# ▶️ 5. Run the Full Project

You need **2 terminals** running simultaneously.

---

## Terminal 1 → Backend

```bash
cd backend
```

### Windows

```powershell
.\venv\Scripts\Activate.ps1
python -m uvicorn main:app --reload --host 127.0.0.1 --port 8000
```

### macOS / Linux

```bash
source venv/bin/activate
python -m uvicorn main:app --reload --host 127.0.0.1 --port 8000
```

---

## Terminal 2 → Frontend

```bash
cd frontend
npm start
```

---

# 🌍 6. Open in Browser

Frontend:

```text
http://localhost:3000
```

Backend:

```text
http://127.0.0.1:8000
```

API Docs:

```text
http://127.0.0.1:8000/docs
```

---

# 📡 7. Upload Data Files

Use `.h5` or `.hdf5` satellite files inside the frontend UI.

---

# 📦 Backend Requirements

`requirements.txt`

```txt
fastapi
uvicorn[standard]
python-multipart

h5py
numpy
pandas
scipy

matplotlib
cartopy
pyproj

scikit-image
scikit-learn
opencv-python

ultralytics
supervision
```

---

# 🚫 Important GitHub Notes

Do NOT upload:

```text
backend/venv/
frontend/node_modules/
__pycache__/
data/
```

---

# 📝 .gitignore

Create a `.gitignore` file in project root:

```gitignore
# Python
backend/venv/
venv/
__pycache__/
*.pyc

# Node
frontend/node_modules/
node_modules/

# Data
data/
*.h5
*.hdf5

# Environment files
.env

# Build
frontend/build/
```

---

# 🛠️ Common Errors

## `react-scripts is not recognized`

Run:

```bash
cd frontend
npm install react-scripts@5.0.1 --save
npm start
```

---

## PowerShell Activation Error

Run:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\venv\Scripts\Activate.ps1
```

---

# ✨ Features

- TCC Detection
- TCC Tracking
- Satellite HDF5 File Processing
- Interactive Map Visualization
- FastAPI Backend
- React Frontend
- Real-time Tracking Visualization