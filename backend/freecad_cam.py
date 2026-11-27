"""
FreeCAD CAM Engine Bridge for PathForge CNC OS
Inspired by FreeCAD's CAM / Path Workbench (Path.Op.Surface, Path.Op.Waterline, Path.Post):
1. 3D Surface Patterns: ZigZag (Raster), Waterline (Constant-Z Contours), Concentric Spiral
2. Drop-Cutter Tool Compensation: Ball-End Mill spherical offset, V-Bit conical depth, Flat Endmill
3. Multi-Controller Post-Processors: GRBL 1.1, LinuxCNC (G64 blending), Mach3/Mach4, Marlin
"""

import io
import math
import time
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import numpy as np
from scipy.spatial import cKDTree

OUTPUT_DIR = Path(__file__).resolve().parent.parent / "output"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)


class FreeCADCAMProcessor:
    """
    High-performance Python implementation of FreeCAD CAM surface and postprocessing algorithms.
    Directly processes 3D STL meshes with 3-axis continuous spatial toolpaths.
    """

    @staticmethod
    def generate_toolpath(
        stl_bytes: bytes,
        job_id: str,
        target_width: float = 100.0,
        target_height: float = 100.0,
        target_depth: float = 16.0,
        stepover: float = 1.5,
        step_sample: float = 1.0,
        feed_rate: float = 1500.0,
        safe_z: float = 5.0,
        origin_x: float = 50.0,
        origin_y: float = 50.0,
        strategy: str = "zigzag",          # "zigzag", "waterline", "spiral"
        tool_type: str = "ball_end",        # "ball_end", "v_bit_60", "flat_end"
        tool_diameter: float = 3.175,       # 1/8 inch / 3.175mm default
        controller: str = "grbl",           # "grbl", "linuxcnc", "mach3", "marlin"
    ) -> Dict[str, Any]:
        import trimesh
        mesh = trimesh.load(io.BytesIO(stl_bytes), file_type="stl")
        if hasattr(mesh, "dump"):
            mesh = mesh.dump().sum()

        extents = mesh.extents
        scale_x = target_width / max(extents[0], 1e-4)
        scale_y = target_height / max(extents[1], 1e-4)
        scale_z = target_depth / max(extents[2], 1e-4)
        uniform_scale = min(scale_x, scale_y)
        mesh.apply_scale([uniform_scale, uniform_scale, scale_z])

        bounds = mesh.bounds
        min_pt, max_pt = bounds[0], bounds[1]
        mesh.apply_translation([-min_pt[0] + origin_x, -min_pt[1] + origin_y, -max_pt[2]])

        pts = mesh.vertices
        tree = cKDTree(pts[:, :2])

        w = float(max_pt[0] - min_pt[0])
        h = float(max_pt[1] - min_pt[1])
        d = float(max_pt[2] - min_pt[2])

        tool_radius = max(0.2, tool_diameter / 2.0)
        r2 = tool_radius ** 2

        def sample_z(qx: float, qy: float) -> float:
            if tool_type == "ball_end":
                idxs = tree.query_ball_point([qx, qy], r=tool_radius)
                if len(idxs) > 0:
                    nbrs = pts[idxs]
                    d2 = (nbrs[:, 0] - qx)**2 + (nbrs[:, 1] - qy)**2
                    z_contacts = nbrs[:, 2] - (tool_radius - np.sqrt(np.maximum(0.0, r2 - d2)))
                    return round(float(np.max(z_contacts)), 3)
                else:
                    dists, idxs_nn = tree.query([qx, qy], k=min(3, len(pts)))
                    if len(dists) > 0 and dists[0] < stepover * 2.5:
                        return round(float(np.max(pts[idxs_nn, 2])), 3)
                    return 0.0

            elif tool_type == "v_bit_60":
                idxs = tree.query_ball_point([qx, qy], r=tool_radius)
                if len(idxs) > 0:
                    nbrs = pts[idxs]
                    dists = np.sqrt((nbrs[:, 0] - qx)**2 + (nbrs[:, 1] - qy)**2)
                    v_drops = nbrs[:, 2] - (dists / 0.57735)
                    return round(float(np.max(v_drops)), 3)
                else:
                    return 0.0

            else:
                dists, idxs = tree.query([qx, qy], k=min(4, len(pts)))
                if len(dists) > 0 and dists[0] < stepover * 3:
                    return round(float(np.max(pts[idxs, 2])), 3)
                return 0.0

        raw_passes = []

        if strategy == "waterline":
            z_levels = np.arange(0.0, -d - stepover, -stepover)
            center_x = origin_x + w / 2.0
            center_y = origin_y + h / 2.0
            for z_level in z_levels:
                pass_pts = []
                num_pts = 72
                for i in range(num_pts + 1):
                    theta = (i / num_pts) * 2.0 * math.pi
                    for r_dist in np.linspace(min(w, h) * 0.48, 0, 16):
                        rx = center_x + r_dist * math.cos(theta)
                        ry = center_y + r_dist * math.sin(theta)
                        model_z = sample_z(rx, ry)
                        if model_z <= z_level:
                            pass_pts.append((round(rx, 2), round(ry, 2), round(float(z_level), 3)))
                            break
                if len(pass_pts) > 4:
                    raw_passes.append(pass_pts)

        elif strategy == "spiral":
            center_x = origin_x + w / 2.0
            center_y = origin_y + h / 2.0
            max_r = math.hypot(w / 2.0, h / 2.0)
            pass_pts = []
            theta = 0.0
            r_curr = 1.0
            while r_curr <= max_r:
                sx = center_x + r_curr * math.cos(theta)
                sy = center_y + r_curr * math.sin(theta)
                if origin_x <= sx <= origin_x + w and origin_y <= sy <= origin_y + h:
                    sz = sample_z(sx, sy)
                    pass_pts.append((round(sx, 2), round(sy, 2), sz))
                theta += 0.15
                r_curr += (stepover / (2.0 * math.pi)) * 0.15
            if pass_pts:
                raw_passes.append(pass_pts)

        else:
            y_vals = np.arange(origin_y, origin_y + h + stepover, stepover)
            direction = 1
            for y in y_vals:
                xs = np.arange(origin_x, origin_x + w + step_sample, step_sample)
                if direction == -1:
                    xs = xs[::-1]
                direction *= -1

                pass_pts = []
                for x in xs:
                    sz = sample_z(float(x), float(y))
                    pass_pts.append((round(float(x), 2), round(float(y), 2), sz))
                if pass_pts:
                    raw_passes.append(pass_pts)

        gcode_lines = []
        waypoints = []
        total_points = 0
        total_dist_mm = 0.0
        last_pt = (origin_x, origin_y, safe_z)

        if controller == "linuxcnc":
            gcode_lines.extend([
                "%",
                f"(FreeCAD CAM LinuxCNC Post-Processor: {job_id})",
                f"(Strategy: {strategy.upper()} | Tool: {tool_type.upper()} {tool_diameter}mm)",
                "G21 (Metric mm)",
                "G90 (Absolute coordinates)",
                "G17 (XY plane)",
                "G64 P0.05 (Continuous Path Blending with 0.05mm tolerance)",
                "G40 (Cutter compensation OFF)",
                "G49 (Tool length compensation CANCEL)",
                f"G0 Z{safe_z:.3f}",
                "M03 S12000",
                "G04 P1.0",
            ])
        elif controller == "mach3":
            gcode_lines.extend([
                "%",
                f"(FreeCAD CAM Mach3/Mach4 Post-Processor: {job_id})",
                f"(Strategy: {strategy.upper()} | Tool: {tool_type.upper()} {tool_diameter}mm)",
                "G21",
                "G90",
                "G17",
                "G40 G49 G80",
                f"G0 Z{safe_z:.3f}",
                "M03 S12000",
            ])
        elif controller == "marlin":
            gcode_lines.extend([
                f"; FreeCAD CAM Marlin CNC Post: {job_id}",
                "G21 ; Millimeters",
                "G90 ; Absolute",
                "M106 S255 ; Spindle ON",
                f"G0 Z{safe_z:.3f} F3000",
            ])
        else:
            gcode_lines.extend([
                "%",
                f"(--- FreeCAD CAM True 3D Relief Surface Carving: {job_id} ---)",
                f"(--- Strategy: {strategy.upper()} | Tool: {tool_type.upper()} {tool_diameter}mm ---)",
                f"(--- Dimensions: {w:.1f} x {h:.1f} x {d:.1f} mm | Stepover: {stepover}mm ---)",
                "G21 (Metric mm)",
                "G90 (Absolute coordinates)",
                "G17 (XY Plane)",
                f"G94 F{feed_rate:.1f}",
                "M05",
                f"G0 Z{safe_z:.3f}",
                f"G0 X{origin_x:.3f} Y{origin_y:.3f}",
                "M03 S12000",
                "G04 X1.0",
            ])

        for p_points in raw_passes:
            if not p_points:
                continue
            first = p_points[0]
            gcode_lines.append(f"G0 X{first[0]:.3f} Y{first[1]:.3f}")
            gcode_lines.append(f"G1 Z{first[2]:.3f} F{feed_rate * 0.4:.1f}")

            for pt in p_points:
                gcode_lines.append(f"G1 X{pt[0]:.3f} Y{pt[1]:.3f} Z{pt[2]:.3f} F{feed_rate:.1f}")
                waypoints.append({"x": pt[0], "y": pt[1], "z": pt[2]})
                seg_d = math.hypot(pt[0] - last_pt[0], pt[1] - last_pt[1], pt[2] - last_pt[2])
                total_dist_mm += seg_d
                last_pt = pt
                total_points += 1

            gcode_lines.append(f"G0 Z{safe_z:.3f}")
            last_pt = (last_pt[0], last_pt[1], safe_z)

        if controller == "linuxcnc":
            gcode_lines.extend([f"G0 Z{safe_z + 10.0:.3f}", "M05", "G0 X0.000 Y0.000", "M2 (Program End)", "%"])
        elif controller == "mach3":
            gcode_lines.extend([f"G0 Z{safe_z + 10.0:.3f}", "M05", "G0 X0.000 Y0.000", "M30", "%"])
        elif controller == "marlin":
            gcode_lines.extend([f"G0 Z{safe_z + 10.0:.3f}", "M107 ; Spindle OFF", "G28 X Y ; Home XY", "M84 ; Disable Steppers"])
        else:
            gcode_lines.extend([f"G0 Z{safe_z + 10.0:.3f} (Tool Retract Clearance)", "M05 (Spindle OFF)", "G0 X0.000 Y0.000 (Return Home)", "M30 (Program Complete)", "%"])

        gcode_text = "\n".join(gcode_lines) + "\n"
        gcode_path = OUTPUT_DIR / f"{job_id}.nc"
        with open(gcode_path, "w", encoding="utf-8") as f:
            f.write(gcode_text)

        stl_out_path = OUTPUT_DIR / f"{job_id}_model.stl"
        mesh.export(str(stl_out_path))

        return {
            "job_id": job_id,
            "type": "freecad_cam_relief",
            "strategy": strategy,
            "tool_type": tool_type,
            "tool_diameter": tool_diameter,
            "controller": controller,
            "dimensions": {"width": round(w, 2), "height": round(h, 2), "depth": round(d, 2)},
            "total_points": total_points,
            "total_distance_mm": round(total_dist_mm, 1),
            "estimated_cut_time_s": round(total_dist_mm / (feed_rate / 60.0), 1),
            "gcode_preview": "\n".join(gcode_lines[:70]),
            "gcode_full": gcode_text,
            "waypoints": waypoints[::2],
            "gcode_lines_count": len(gcode_lines),
            "gcode_path": str(gcode_path),
            "stl_path": str(stl_out_path),
            "stl_filename": f"{job_id}_model.stl",
            "gcode_filename": f"{job_id}.nc",
        }
