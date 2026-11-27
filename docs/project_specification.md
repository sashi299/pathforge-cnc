# PathForge CNC Nesting OS & 3D CAM SaaS Platform
## Product Specification & Technical Capability Document

**Prepared by:** Sasi & Advanced Engineering Team  
**System Architecture:** PathForge CNC OS v2.0  
**Target Deployment:** Cloud SaaS & On-Premises Industrial Edge  
**Classification:** Client-Facing Commercial & Technical Specification  

---

## 1. Scope of the Project

### 1.1 Executive Overview
**PathForge CNC Nesting OS** is an enterprise-grade, cloud-native CAD/CAM software platform engineered to bridge the gap between digital designs (2D CAD drawings and 3D STL sculptural models) and industrial CNC machine controllers (Laser Cutters, Plasma Cutters, CNC Routers, and 3-Axis Milling Centers). 

The platform eliminates the need for fragmented, expensive desktop CAM software licenses by delivering a browser-based, high-throughput nesting and toolpath generation engine with built-in hardware safety interlocks and real-time machine streaming.

```
       [ 2D CAD Files (DXF/SVG) ]       [ 3D Meshes (STL / Relieves) ]
                    │                                   │
                    ▼                                   ▼
        ┌────────────────────────────────────────────────────────┐
        │       PathForge CNC Nesting OS (Cloud / Edge)          │
        │  ────────────────────────────────────────────────────  │
        │  • High-Density 2D Nesting Engine (Shelf & Heuristic)  │
        │  • FreeCAD CAM 3-Axis Relief Topography Engine         │
        │  • Strict Safety Gate Hardware Interlock Architecture   │
        │  • WebGL 3D Kinematics & Interactive DRO Simulator     │
        │  • Multi-Controller Post-Processor (GRBL, LinuxCNC)    │
        └────────────────────────────────────────────────────────┘
                                    │
                                    ▼
       [ Direct Hardware Stream (stream.py) / G-Code Export (.NC) ]
                                    │
              ┌─────────────────────┼─────────────────────┐
              ▼                     ▼                     ▼
       [ CNC Routers ]       [ Laser Cutters ]     [ Plasma / Mills ]
```

### 1.2 In-Scope Core Functional Domains
1. **Automated 2D Sheet Nesting & CAD Synthesis**:
   - Automated layout optimization for rectangular, circular, L-bracket, flange, and custom polygonal geometries onto standard raw material sheets.
   - Dynamic kerf compensation, margin offsets, and inter-part spacing controls.
   - Direct export to standard 2D DXF files via `ezdxf` with distinct cutting layers (`CUT_OUTER`, `CUT_INNER`).
   - Browser-based 2D CAD canvas powered by Paper.js with real-time vector zoom, pan, and coordinate tracking.

2. **True 3D Surface Relief Carving & FreeCAD CAM Integration**:
   - Direct ingestion of complex 3D STL meshes (e.g., sculptural bas-reliefs, religious idols, decorative architectural panels, moulds) **without 2D flattening or silhouette degradation**.
   - Multiple 3D surface machining strategies derived from the **FreeCAD CAM / Path Workbench**:
     - *ZigZag Raster* (`FreeCAD Op.Surface`): Continuous bi-directional 3D spatial scanning along primary axes.
     - *Waterline* (`FreeCAD Op.Waterline`): Constant-Z contour slicing for steep vertical walls.
     - *Concentric Spiral* (`FreeCAD Op.Spiral`): Archimedean outward spiral originating from model center of mass.
   - Automated **Drop-Cutter Tool Compensation**:
     - Ball-End Mill spherical radius compensation ($\Delta Z = R - \sqrt{R^2 - d^2}$) eliminating scallop stepping.
     - $60^\circ$ V-Bit conical depth tracking for decorative engraving.
     - Flat Endmill conventional clearance.

3. **Strict Safety Gate Hardware Interlock (Zero-Accident Design)**:
   - Automated boundary checking against usable sheet envelopes and material thickness.
   - Quarantine quarantine zone: parts exceeding sheet dimensions are barred from fabrication.
   - Cryptographic/Strict software interlock: G-Code download and hardware streaming are **strictly locked (HTTP 403)** until an authorized operator submits verified sign-off justification via `/acknowledge-rejections`.

4. **WebGL 3D Kinematics & Real-Time DRO Simulator**:
   - Interactive Three.js 3D viewport rendering aluminum slat machine beds, WCS G54 datum origins, and material stock plates.
   - Dual-mode toolpath visualization: Rapid transit moves ($Z > 0$) in red dashed vectors and cutting moves ($Z \le 0$) in illuminated cyan vectors.
   - High-fidelity spindle assembly with animated kinematics, active plasma tip illumination, and digital readout (DRO: X, Y, Z coordinates, cycle progress, speed multipliers $1\times - 15\times$).

5. **Multi-Controller Post-Processing & Real-Time Hardware Bridge**:
   - Formatted G-Code generation across leading industrial CNC controllers:
     - **GRBL 1.1** (Arduino/ESP32 CNC Shields).
     - **LinuxCNC / EMC2** (with `G64 P0.05` path blending).
     - **Mach3 / Mach4** (Industrial mill modal structure with `G40 G49 G80`).
     - **Marlin** (3D printer-based CNC conversions).
   - Direct USB/Serial hardware link via `stream.py` with character-counting buffer management (128-byte RX buffer).

6. **Enterprise High-Concurrency Infrastructure**:
   - Scalable containerized microservice backend (FastAPI + Gunicorn + Uvicorn).
   - High-throughput Redis connection pooling (500 persistent connections) and multi-process background worker queues (RQ).
   - Reverse-proxy caching and tuned TCP buffers configured for 2,000+ concurrent enterprise users.

---

## 2. Target Audience

| Segment | Ideal Profile | Pain Point Solved |
| :--- | :--- | :--- |
| **Industrial Sheet Metal & Fabrication Units** | Laser, plasma, and waterjet cutting job shops handling 50-500 part runs daily. | Eliminates expensive per-seat CAM software; automates scrap reduction and enforces operator safety. |
| **Woodworking & Furniture Manufacturers** | Cabinet makers, architectural millwork shops, and panel processors. | One-click sheet nesting, automatic inner hole piercing before perimeter profiling, and DXF/G-code pipeline. |
| **Stone & Wood Relief Artisans** | Sculptors, sign makers, and religious idol manufacturers (e.g., Ganesh/Temple carvings). | True 3D carving from raw STL files without 2D silhouette distortion; FreeCAD drop-cutter ball-end mill finish. |
| **CNC Machine Builders & OEMs** | Hardware manufacturers looking to bundle a branded, turnkey web CAM control suite with their routers. | Cloud-native, zero-install software running directly in any modern browser with direct GRBL/USB machine link. |
| **Makerspaces, FabLabs & Universities** | Educational workshops and shared prototyping facilities. | Multi-user web access with hardware safety interlocks preventing unapproved machine overtravel crashes. |

---

## 3. Requirements

### 3.1 Functional Requirements

#### 3.1.1 2D CAD & Automated Nesting
- **FR-2D-01**: System shall accept stock material dimensions: Width ($X$), Height ($Y$), Thickness ($Z$), and Sheet Margin ($0 - 50\text{ mm}$).
- **FR-2D-02**: System shall accept parts input via interactive UI or API with customizable shapes: Rectangle, Circle, L-Bracket, Flange Plate (with inner holes), and custom vertices.
- **FR-2D-03**: System shall calculate optimal 2D nesting placement using shelf-fit and collision-avoidance algorithms while respecting inter-part spacing and tool kerf.
- **FR-2D-04**: System shall generate standard 2D DXF files with layers `CUT_OUTER` and `CUT_INNER`.
- **FR-2D-05**: System shall compile multi-pass Z-level G-Code with programmable pass depths, feed rates, plunge rates, and safe retracts ($Z > 0$).

#### 3.1.2 True 3D Relief Carving & FreeCAD CAM
- **FR-3D-01**: System shall accept binary and ASCII `.stl` 3D CAD files via upload or integrated library presets.
- **FR-3D-02**: System shall render full 3D polygon meshes in Three.js on the machine bed using authentic bronze/gold materials without 2D projection or silhouette flattening.
- **FR-3D-03**: System shall implement FreeCAD CAM toolpath strategies: *ZigZag Raster*, *Waterline (Constant-Z)*, and *Concentric Spiral*.
- **FR-3D-04**: System shall apply drop-cutter spherical compensation for Ball-End Mills and conical depth tracking for $60^\circ$ V-Bits using high-speed $k$-d tree spatial interpolation.
- **FR-3D-05**: System shall export modal 3-axis G-Code (`G1 X... Y... Z... F...`) tailored to GRBL 1.1, LinuxCNC, Mach3/4, or Marlin.

#### 3.1.3 Safety Gate Interlock Architecture
- **FR-SG-01**: System shall automatically evaluate every part dimension against usable sheet envelopes ($W - 2\times\text{margin}, H - 2\times\text{margin}$).
- **FR-SG-02**: If any part exceeds envelope boundaries or cannot be placed, the system shall mark the job as `LOCKED` with explicit rejection reasons.
- **FR-SG-03**: System shall deny G-Code download (`/download-gcode`) and hardware streaming (`/stream-grbl`) with `HTTP 403 Forbidden` while `export_locked == true`.
- **FR-SG-04**: System shall unlock export capabilities only upon receiving authenticated operator sign-off via `POST /api/acknowledge-rejections` containing `operator_id`, `job_id`, and `reason`.

#### 3.1.4 WebGL Kinematics Simulation & Hardware Link
- **FR-SIM-01**: System shall render a 3D animated CNC toolhead with collet, nozzle, and glowing plasma/cutting tip.
- **FR-SIM-02**: System shall provide interactive simulation playback controls: Play/Pause, Rewind, and Speed Multipliers ($1\times, 2\times, 5\times, 15\times$).
- **FR-SIM-03**: Simulation HUD shall display real-time Digital Readout (DRO: $X, Y, Z\text{ mm}$), cycle completion percentage, and active progress bar.
- **FR-SIM-04**: System shall provide hardware streaming to GRBL controllers over serial ports with character-counting buffer management and dry-run safety modes.

---

### 3.2 Non-Functional & Scalability Requirements

- **NFR-PERF-01 (Concurrent Capacity)**: Backend architecture shall sustain 2,000 concurrent active users with response latencies under 250ms for telemetry and job polling.
- **NFR-PERF-02 (Toolpath Generation Speed)**: 3D surface relief toolpath computation for meshes with up to 30,000 faces shall execute in under 3.0 seconds.
- **NFR-RELI-01 (High Availability & Fallback)**: System shall maintain full functionality via in-process ThreadPool execution and local disk caching if external Redis clusters are offline.
- **NFR-COMP-01 (Browser Compatibility)**: Client UI shall operate natively without plugins on Chromium (v110+), Firefox (v110+), Safari (v16+), and Edge across Windows, macOS, and Linux.
- **NFR-SEC-01 (Audit Trail)**: Every Safety Gate override shall be permanently logged with operator identification, timestamp, and justification.

---

## 4. Acceptance Criteria

A deployment is deemed production-ready and acceptable to clients when all of the following criteria are validated:

| ID | Category | Test Condition | Expected Acceptance Outcome | Status |
| :--- | :--- | :--- | :--- | :--- |
| **AC-01** | **System Startup** | Launch application on host or Docker cluster. | Server responds with `HTTP 200 OK` on port 8000; telemetry badge confirms `API: ONLINE`. | **VERIFIED** |
| **AC-02** | **Clean 2D Nesting** | Ingest 5 standard parts fitting within $600\times 400\text{mm}$ sheet. | All parts nested cleanly on sheet; utilization calculated; Safety Gate reports `CLEAR`; G-Code unlocked. | **VERIFIED** |
| **AC-03** | **Safety Interlock** | Ingest oversized part ($580\times 350\text{mm}$ on $500\times 300\text{mm}$ sheet). | Rejection flagged; Safety Gate triggers `LOCKED`; G-code download blocked with `HTTP 403 Forbidden`. | **VERIFIED** |
| **AC-04** | **Operator Override** | Authorized operator submits sign-off to `/acknowledge-rejections`. | Status transitions to `OVERRIDDEN`; G-Code download and GRBL streaming immediately unblocked. | **VERIFIED** |
| **AC-05** | **3D Viewport & Sim** | Toggle to 3D View mode (`#btn-mode-3d`) and initiate simulation. | 3D aluminum bed rendered; spindle toolhead travels across toolpath; DRO ($X, Y, Z$) updates in real-time. | **VERIFIED** |
| **AC-06** | **True 3D Relief Carve** | Load 3D Ganesh STL mesh ($28,322$ faces, $80\times 80\times 17.6\text{mm}$). | Full 3D gold mesh rendered on bed; 3-axis toolpath generated ($6,800+$ points); spindle contours exact curves without 2D flattening. | **VERIFIED** |
| **AC-07** | **FreeCAD CAM Engine** | Switch between ZigZag, Waterline, and Spiral patterns with Ball-End Mill. | Toolpaths regenerate dynamically; Ball-End drop-cutter compensation eliminates step ridges; modal G-code reflects selected controller. | **VERIFIED** |
| **AC-08** | **Automated E2E Suite** | Execute `test_ui_playwright.py` test automation suite. | 100% test assertions pass with `Exit Code: 0`; visual verification screenshots captured. | **VERIFIED** |

---

## 5. Out of Scope

To maintain rigorous production reliability, the following capabilities are explicitly defined as outside the scope of the current release (v2.0):

1. **5-Axis Continuous Simultaneous Machining**:
   - The current engine is strictly architected for **3-Axis ($X, Y, Z$) continuous spatial carving** and **2.5D multi-pass planar milling**. Rotary 4th axis ($A/B$) and simultaneous 5-axis continuous tool vectoring (RTCP) are out of scope.
2. **Proprietary Encrypted Controller Post-Processors**:
   - Controllers requiring closed-source, proprietary encrypted protocols (e.g., Heidenhain Klartext proprietary binaries, Siemens Sinumerik ShopMill proprietary conversational cycles) are out of scope. The platform outputs standard ISO/DIN 6983 G-Code and open-architecture dialects (GRBL, LinuxCNC, Mach3/4, Marlin).
3. **Physical CNC Sensor Hardware Manufacturing**:
   - The platform provides standard software interfaces (RS232/USB Serial stream via `stream.py`) but does not include physical stepper motor drivers, breakout boards, limit switches, or hardware spindle inverters (VFDs).
4. **Direct Solid Modeling / Parametric CAD Authoring**:
   - PathForge is an advanced **CAM and Nesting Engine**, not a full mechanical design modeler like SolidWorks or FreeCAD PartDesign. Geometric shapes are defined parametrically or ingested via standard DXF/SVG/STL files; raw CSG boolean sketching from scratch is out of scope.
5. **On-Device Firmware Flashing**:
   - The system connects to already-flashed GRBL/Marlin controller boards over serial COM ports; flashing bootloaders or compiling `.hex` firmware onto microcontrollers is out of scope.

---

## 6. Summary for Client Demonstrations

When presenting this solution to prospective clients, follow this standard demonstration flow:
1. **Hand over this Project Specification Document** to establish engineering rigor, scope, and safety boundaries.
2. **Open the Live System Dashboard** (`http://localhost:8000`) and demonstrate the clean, dark industrial UI.
3. **Demonstrate 2D Nesting & Safety Interlock**: Run `Fit Demo` followed by `Rejection Demo` to prove how the Safety Gate protects client equipment from expensive tool crashes.
4. **Demonstrate True 3D Relief Carving**: Click `🌟 3D Ganesh Carve` to showcase real 3D mesh rendering, FreeCAD CAM drop-cutter algorithms, and live spindle simulation with DRO tracking.
5. **Demonstrate Production Export**: Show the generated G-Code, DXF layout export, and live GRBL controller streaming link.
