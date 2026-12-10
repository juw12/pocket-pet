"""Shaded previews of the Kedip model (numpy z-buffer, no GPU). Run: python render_views.py"""
import math
from pathlib import Path

import numpy as np
from matplotlib import pyplot as plt
from OCP.BRep import BRep_Tool
from OCP.BRepBuilderAPI import BRepBuilderAPI_Transform
from OCP.BRepMesh import BRepMesh_IncrementalMesh
from OCP.TopAbs import TopAbs_FACE, TopAbs_REVERSED
from OCP.TopExp import TopExp_Explorer
from OCP.TopLoc import TopLoc_Location
from OCP.TopoDS import TopoDS
from OCP.gp import gp_Trsf, gp_Vec

import build_pet


def triangles_of(shape, deflection=0.08):
    BRepMesh_IncrementalMesh(shape, deflection, False, 0.3, True)
    result = []
    explorer = TopExp_Explorer(shape, TopAbs_FACE)
    while explorer.More():
        face = TopoDS.Face(explorer.Current())
        location = TopLoc_Location()
        mesh = BRep_Tool.Triangulation_s(face, location)
        if mesh is not None:
            transform = location.Transformation()
            nodes = []
            for index in range(1, mesh.NbNodes() + 1):
                point = mesh.Node(index).Transformed(transform)
                nodes.append((point.X(), point.Y(), point.Z()))
            flip = face.Orientation() == TopAbs_REVERSED
            for index in range(1, mesh.NbTriangles() + 1):
                tri = mesh.Triangle(index)
                a, b, c = tri.Value(1) - 1, tri.Value(2) - 1, tri.Value(3) - 1
                if flip:
                    b, c = c, b
                result.append((nodes[a], nodes[b], nodes[c]))
        explorer.Next()
    return np.array(result, dtype=float)


def moved(shape, dx=0.0, dy=0.0, dz=0.0):
    transform = gp_Trsf()
    transform.SetTranslation(gp_Vec(dx, dy, dz))
    return BRepBuilderAPI_Transform(shape, transform, True).Shape()


def rotation(yaw_deg, pitch_deg):
    yaw, pitch = math.radians(yaw_deg), math.radians(pitch_deg)
    rot_y = np.array([[math.cos(yaw), 0, math.sin(yaw)], [0, 1, 0], [-math.sin(yaw), 0, math.cos(yaw)]])
    rot_x = np.array([[1, 0, 0], [0, math.cos(pitch), -math.sin(pitch)], [0, math.sin(pitch), math.cos(pitch)]])
    return rot_x @ rot_y


def render(items, yaw, pitch, size=(900, 760), background=(0.96, 0.96, 0.97)):
    """items: list of (triangles Nx3x3, rgb, emissive). Camera looks along +Z of the rotated frame."""
    rot = rotation(yaw, pitch)
    all_points = np.concatenate([tris.reshape(-1, 3) for tris, _, _ in items]) @ rot.T
    low, high = all_points.min(axis=0), all_points.max(axis=0)
    width, height = size
    scale = 0.86 * min(width / (high[0] - low[0]), height / (high[1] - low[1]))
    centre = (low + high) / 2
    image = np.ones((height, width, 3)) * np.array(background)
    depth = np.full((height, width), np.inf)
    light = np.array([-0.35, 0.55, -0.76])
    light = light / np.linalg.norm(light)

    for tris, rgb, emissive in items:
        pts = tris @ rot.T
        sx = (pts[:, :, 0] - centre[0]) * scale + width / 2
        sy = height / 2 - (pts[:, :, 1] - centre[1]) * scale
        sz = pts[:, :, 2]
        normals = np.cross(pts[:, 1] - pts[:, 0], pts[:, 2] - pts[:, 0])
        lengths = np.linalg.norm(normals, axis=1)
        for i in range(len(tris)):
            if lengths[i] < 1e-12:
                continue
            normal = normals[i] / lengths[i]
            shade = 1.0 if emissive else 0.38 + 0.62 * abs(float(normal @ light))
            x0, x1 = int(max(0, math.floor(sx[i].min()))), int(min(width - 1, math.ceil(sx[i].max())))
            y0, y1 = int(max(0, math.floor(sy[i].min()))), int(min(height - 1, math.ceil(sy[i].max())))
            if x1 < x0 or y1 < y0:
                continue
            grid_x, grid_y = np.meshgrid(np.arange(x0, x1 + 1) + 0.5, np.arange(y0, y1 + 1) + 0.5)
            ax, ay, bx, by, cx, cy = sx[i, 0], sy[i, 0], sx[i, 1], sy[i, 1], sx[i, 2], sy[i, 2]
            denominator = (by - cy) * (ax - cx) + (cx - bx) * (ay - cy)
            if abs(denominator) < 1e-12:
                continue
            w_a = ((by - cy) * (grid_x - cx) + (cx - bx) * (grid_y - cy)) / denominator
            w_b = ((cy - ay) * (grid_x - cx) + (ax - cx) * (grid_y - cy)) / denominator
            w_c = 1 - w_a - w_b
            inside = (w_a >= -1e-4) & (w_b >= -1e-4) & (w_c >= -1e-4)
            z = w_a * sz[i, 0] + w_b * sz[i, 1] + w_c * sz[i, 2]
            region_depth = depth[y0:y1 + 1, x0:x1 + 1]
            visible = inside & (z < region_depth)
            region_depth[visible] = z[visible]
            image[y0:y1 + 1, x0:x1 + 1][visible] = np.array(rgb) * shade
    return np.clip(image, 0, 1)


def eye_quads(layout, z):
    """Two rounded 'eyes' drawn on the OLED so the preview shows the character."""
    cy = layout["aa_center_y"]
    tris = []
    for cx in (-5.2, 5.2):
        ring = [(cx + 2.4 * math.cos(t) * (1 + 0.15 * abs(math.cos(t))), cy + 3.6 * math.sin(t), z) for t in np.linspace(0, 2 * math.pi, 28)]
        for i in range(len(ring) - 1):
            tris.append(((cx, cy, z), ring[i], ring[i + 1]))
    return np.array(tris, dtype=float)


def main():
    out_dir = Path(__file__).parent / "out"
    d, layout, tub, lid, parts, _ = build_pet.build(export=False)
    colors = build_pet.COLORS
    tub_tris = triangles_of(tub)
    lid_tris = triangles_of(lid)
    part_tris = {name: triangles_of(shape, 0.15) for name, shape in parts.items()}
    eyes = eye_quads(layout, d["front_t"] - 0.05)
    flip = np.array([1.0, 1.0, -1.0])  # camera looks along +Z, we want the front (Z = 0) facing the viewer

    def scene(entries):
        return [(tris * flip, rgb, emissive) for tris, rgb, emissive in entries]

    assembled = [(tub_tris, colors["tub"], False), (lid_tris, colors["lid"], False)]
    assembled += [(part_tris[name], build_pet.color_for(name), False) for name in ("oled_glass", "oled_pcb", "mcu_usb_c", "slide_switch_lever")]
    assembled += [(eyes, (0.55, 0.95, 1.0), True)]

    plt.imsave(out_dir / "kedip_front.png", render(scene(assembled), yaw=180 + 24, pitch=-14))
    plt.imsave(out_dir / "kedip_back.png", render(scene(assembled), yaw=-28, pitch=-16))
    plt.imsave(out_dir / "kedip_face.png", render(scene(assembled), yaw=180, pitch=0))

    inside = [(tub_tris, colors["tub"], False)]
    inside += [(tris, build_pet.color_for(name), False) for name, tris in part_tris.items()]
    plt.imsave(out_dir / "kedip_inside.png", render(scene(inside), yaw=-18, pitch=-24))

    gap = 16.0
    layers = {
        "oled_glass": 1, "oled_pcb": 1, "oled_back_parts": 1,
        "battery_502030": 2, "touch_ttp223": 2, "shake_sw18010p": 2, "haptic_motor_1027": 2,
        "mcu_pcb": 3, "mcu_parts": 3, "mcu_usb_c": 3, "charger_pcb": 3, "charger_parts": 3,
        "charger_usb_c_unused": 3, "slide_switch_body": 3, "slide_switch_lever": 3,
    }
    exploded = [(tub_tris, colors["tub"], False)]
    for name, tris in part_tris.items():
        exploded.append((tris + np.array([0, 0, gap * layers[name]]), build_pet.color_for(name), False))
    exploded.append((lid_tris + np.array([0, 0, gap * 4]), colors["lid"], False))
    plt.imsave(out_dir / "kedip_exploded.png", render(scene(exploded), yaw=-58, pitch=-20, size=(1100, 700)))
    print("renders written")


if __name__ == "__main__":
    main()
