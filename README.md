# ⚡ PathForge CNC Nesting OS

> **Industrial-Grade 2D/3D CAM Nesting, STL Relief Carving & Spindle Simulation Operating System**

[![FastAPI](https://img.shields.io/badge/FastAPI-0.110+-009688.svg?logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com)
[![Three.js](https://img.shields.io/badge/Three.js-r128-black.svg?logo=three.js&logoColor=white)](https://threejs.org)
[![Docker](https://img.shields.io/badge/Docker-Compose-2496ED.svg?logo=docker&logoColor=white)](https://www.docker.com)
[![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB.svg?logo=python&logoColor=white)](https://www.python.org)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

---

## 🌟 Overview

**PathForge CNC Nesting OS** is an end-to-end Computer-Aided Manufacturing (CAM) and Nesting Web Platform designed for multi-axis CNC routers, plasma cutters, and laser engravers. It combines real-time 2D irregular shape packing with interactive 3D WebGL toolpath simulation, 3D relief carving kinematics, and an operator safety interlock system.

---

## 🚀 Key Features

### 1. 2D Irregular Nesting Engine
- **High-Yield Packing**: Optimized placement of DXF/SVG geometries onto stock sheets.
- **Interactive 2D CAD Canvas**: Pan, zoom, inspect bounding boxes, clearance tolerances, and sheet utilization percentage.
- **Instant Demo Loading**: Pre-configured demo parts ("Fit Demo" and "Overfill Demo") with immediate nesting visualization.

### 2. 3D WebGL Viewport & Relief CAM
- **PBR Metallic Rendering**: Three.js stock plate with realistic metallic sheen, grid guides, and glare-free directional lighting.
- **3D Relief Carving**: Full support for 3D STL reliefs (e.g. Lord Ganesh relief idol) oriented upright and centered flush on stock.
- **Dedicated 2-Step Carving Flow**:
  1. `1. Place 3D Ganesh on Bed`: Centers and mounts the 3D relief on the workpiece.
  2. `⚡ 2. START 3D CARVE / CUT`: Triggers real-time toolhead movement, raster toolpath carving, and G-Code streaming.
- **Live DRO HUD & Kinematics**: Real-time Digital Readout (X, Y, Z coordinates, Feed Rate, Spindle RPM) synchronized with physical spindle kinematics.

### 3. Safety Gate & Operator Interlocks
- Two-stage safety interlock enforcing enclosure closure, vacuum hold-down verification, and emergency stop readiness before spindle spin-up.

### 4. Distributed Microservice Architecture
- **FastAPI Core**: Async SSE (Server-Sent Events) live coordinate streaming.
- **Redis & RQ Worker Queue**: Distributed CAM computation with graceful in-memory ThreadPool fallback.
- **Docker Compose**: Production-ready Nginx reverse proxy, multi-worker Gunicorn/Uvicorn web tier, and Redis broker.

### 5. Technical Documentation & PDF Export
- Live interactive specification portal at `/specification.html`.
- High-resolution, vector engineering specification document (`docs/PathForge_CNC_Product_Specification.pdf`).

---

## 🛠️ Quick Start

### Prerequisites
- Python 3.10+
- Node.js (optional, for Playwright testing)
- Docker & Docker Compose (optional, for containerized deployment)

### Local Setup

1. **Clone the repository:**
   ```bash
   git clone https://github.com/sashi299/pathforge-cnc.git
   cd pathforge-cnc
   ```

2. **Install Python dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

3. **Start the FastAPI backend server:**
   ```bash
   python -m uvicorn backend.main:app --host 0.0.0.0 --port 8000 --reload
   ```

4. **Launch the Web App:**
   Open your browser and navigate to:
   - **Dashboard**: [http://localhost:8000](http://localhost:8000)
   - **Product Specification**: [http://localhost:8000/specification.html](http://localhost:8000/specification.html)
   - **Download Spec PDF**: [http://localhost:8000/specification.pdf](http://localhost:8000/specification.pdf)

### Docker Deployment

Run the complete multi-service stack (Nginx + FastAPI + Redis + Worker Pool):
```bash
docker compose up --build
```

---

## 📁 Repository Structure

```
├── backend/
│   ├── main.py              # FastAPI server, endpoints, SSE streams, static routes
│   ├── worker.py            # Async CAM execution and G-code generator
│   └── freecad_cam.py       # STL slicing, contour extraction, and 3D toolpath planner
├── frontend/
│   ├── index.html           # Main SPA (2D CAD Canvas, Three.js 3D Viewport, DRO HUD)
│   ├── specification.html   # Technical specification portal
│   ├── static/
│   │   └── natural_theme.css # Natural design system color tokens & styles
│   └── models/
│       └── ganesh_relief.stl # Default 3D STL relief model
├── docs/
│   ├── PathForge_CNC_Product_Specification.pdf # Official 9-page vector engineering PDF
│   └── project_specification.md               # Markdown product specification
├── nginx/
│   └── nginx.conf           # High-concurrency reverse proxy configuration
├── docker-compose.yml       # Multi-container orchestration
├── Dockerfile               # Production container image
├── requirements.txt         # Python package dependencies
└── README.md                # Project documentation
```

---

## 🧪 Testing & Verification

Run automated Playwright and integration test suites:
```bash
# Run headless UI and CAM workflow verification
pytest test_ui_playwright.py
```

---

## 📄 License

Distributed under the MIT License. See `LICENSE` for details.
