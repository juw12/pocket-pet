"""Clink pocket pet - parametric shell (OpenCascade via OCP).

Run:  python build_pet.py            -> STEP + STL + check report in ./out
Axes: X = width, Y = up, Z = depth. Z = 0 is the front face (print-bed side of the tub).
All dimensions in millimetres. Edit PARAMS, re-run, read out/check_report.json.
"""
import json
import math
import sys
from pathlib import Path

from OCP.BRep import BRep_Tool
from OCP.BRepAdaptor import BRepAdaptor_Curve
from OCP.BRepAlgoAPI import BRepAlgoAPI_Common, BRepAlgoAPI_Cut, BRepAlgoAPI_Fuse
from OCP.BRepBndLib import BRepBndLib
from OCP.BRepBuilderAPI import (
    BRepBuilderAPI_MakeEdge,
    BRepBuilderAPI_MakeFace,
    BRepBuilderAPI_MakePolygon,
    BRepBuilderAPI_MakeWire,
    BRepBuilderAPI_Transform,
)
from OCP.BRepCheck import BRepCheck_Analyzer
from OCP.BRepExtrema import BRepExtrema_DistShapeShape
from OCP.BRepFilletAPI import BRepFilletAPI_MakeChamfer, BRepFilletAPI_MakeFillet
from OCP.BRepGProp import BRepGProp
from OCP.BRepMesh import BRepMesh_IncrementalMesh
from OCP.BRepPrimAPI import (
    BRepPrimAPI_MakeBox,
    BRepPrimAPI_MakeCone,
    BRepPrimAPI_MakeCylinder,
    BRepPrimAPI_MakePrism,
)
from OCP.Bnd import Bnd_Box
from OCP.GC import GC_MakeArcOfCircle
from OCP.GeomAPI import GeomAPI_ProjectPointOnSurf
from OCP.GeomLProp import GeomLProp_SLProps
from OCP.GProp import GProp_GProps
from OCP.ShapeUpgrade import ShapeUpgrade_UnifySameDomain
from OCP.StlAPI import StlAPI_Writer
from OCP.TopAbs import TopAbs_EDGE, TopAbs_FACE
from OCP.TopExp import TopExp, TopExp_Explorer
from OCP.TopoDS import TopoDS
from OCP.collections import (
    IndexedDataMap_TopoDS_Shape_List_TopoDS_Shape_TopTools_ShapeMapHasher as EdgeFaceMap,
)
from OCP.gp import gp_Ax1, gp_Ax2, gp_Dir, gp_Pnt, gp_Trsf, gp_Vec

# --------------------------------------------------------------------------------------
# Parameters (single source of truth)
# --------------------------------------------------------------------------------------
PARAMS = {
    # cavity and walls
    "cavity_w": 42.0,          # inside width  (X)
    "cavity_h": 34.0,          # inside height (Y)
    "cavity_r": 5.0,           # inside corner radius
    "wall": 1.8,               # side wall thickness
    "front_t": 1.6,            # front face thickness (OLED glass rests on it)
    "lid_t": 2.0,              # back lid thickness
    "depth": 19.5,             # total depth front face to lid outside
    # cartoon features
    "ear_x": 13.0,             # ear / foot / screw X position (+/-)
    "ear_half_base": 6.5,
    "ear_height": 7.7,         # above the body top
    "ear_tip_out": 1.5,        # tip leans outward by this much
    "foot_w": 9.0,
    "foot_h": 3.5,             # below the body bottom
    "edge_fillet": 1.5,        # vertical edges of ears / feet / tab
    "front_chamfer": 1.2,
    "lid_chamfer": 0.8,
    "tab_w": 9.0,              # lanyard tab on the lid
    "tab_h": 7.2,
    "lanyard_d": 3.5,
    # fasteners: 4x M2 x 8 countersunk self-tapping screws
    "screw_offset": 2.5,       # screw axis beyond the cavity wall (into ear / foot)
    "pilot_d": 1.7,
    "pilot_depth": 8.0,
    "clear_d": 2.3,
    "csk_d": 4.2,
    "csk_depth": 1.0,
    # OLED 0.96" SSD1306 I2C module (assumed; measure yours)
    "oled_pcb_w": 27.3,
    "oled_pcb_h": 27.8,
    "oled_pcb_t": 1.2,
    "oled_glass_w": 26.7,
    "oled_glass_h": 19.26,
    "oled_glass_t": 1.5,
    "oled_aa_w": 21.74,        # active (lit) area
    "oled_aa_h": 10.86,
    "oled_aa_offset_y": 2.0,   # active-area centre above PCB centre  (ASSUMED +/-1.5)
    "oled_clear": 0.25,        # pocket clearance per side
    "window_margin_x": 0.9,
    "window_margin_y": 1.6,
    # ESP32-C3 SuperMini
    "mcu_l": 22.52,
    "mcu_w": 18.0,
    "mcu_pcb_t": 1.0,
    "usb_w": 8.94,             # USB-C receptacle shell
    "usb_h": 3.26,
    "usb_overhang": 1.0,       # receptacle mouth beyond PCB edge (ASSUMED; typ. 0.8-1.3)
    "usb_clear": 0.33,
    # TP4056 USB-C charger module
    "chg_l": 26.0,
    "chg_w": 17.0,
    "chg_pcb_t": 1.2,
    # LiPo 502030 with protection board
    "bat_w": 32.0,
    "bat_h": 20.5,
    "bat_t": 5.3,
}


def derived(p):
    d = dict(p)
    d["outer_w"] = p["cavity_w"] + 2 * p["wall"]
    d["outer_h"] = p["cavity_h"] + 2 * p["wall"]
    d["outer_r"] = p["cavity_r"] + p["wall"]
    d["tub_depth"] = p["depth"] - p["lid_t"]
    d["screw_y"] = p["cavity_h"] / 2 + p["screw_offset"]
    return d


# --------------------------------------------------------------------------------------
# Small OCP helpers
# --------------------------------------------------------------------------------------
def box(x0, x1, y0, y1, z0, z1):
    return BRepPrimAPI_MakeBox(gp_Pnt(x0, y0, z0), gp_Pnt(x1, y1, z1)).Shape()


def cyl_z(cx, cy, z0, z1, dia):
    axis = gp_Ax2(gp_Pnt(cx, cy, z0), gp_Dir(0, 0, 1))
    return BRepPrimAPI_MakeCylinder(axis, dia / 2, z1 - z0).Shape()


def cyl_x(x0, x1, cy, cz, dia):
    axis = gp_Ax2(gp_Pnt(x0, cy, cz), gp_Dir(1, 0, 0))
    return BRepPrimAPI_MakeCylinder(axis, dia / 2, x1 - x0).Shape()


def fuse(a, b):
    return BRepAlgoAPI_Fuse(a, b).Shape()


def cut(a, b):
    return BRepAlgoAPI_Cut(a, b).Shape()


def unify(shape):
    tool = ShapeUpgrade_UnifySameDomain(shape, True, True, True)
    tool.Build()
    return tool.Shape()


def volume(shape):
    props = GProp_GProps()
    BRepGProp.VolumeProperties_s(shape, props)
    return props.Mass()


def common_volume(a, b):
    return volume(BRepAlgoAPI_Common(a, b).Shape())


def min_distance(a, b):
    dist = BRepExtrema_DistShapeShape(a, b)
    return dist.Value()


def bbox(shape):
    b = Bnd_Box()
    BRepBndLib.Add_s(shape, b)
    low, high = b.CornerMin(), b.CornerMax()
    return low.X(), low.Y(), low.Z(), high.X(), high.Y(), high.Z()


def rounded_rect_prism(cx, cy, w, h, r, z0, z1):
    x0, x1 = cx - w / 2, cx + w / 2
    y0, y1 = cy - h / 2, cy + h / 2
    k = r * (1 - math.sqrt(0.5))

    def pt(x, y):
        return gp_Pnt(x, y, z0)

    def line(a, b):
        return BRepBuilderAPI_MakeEdge(pt(*a), pt(*b)).Edge()

    def arc(a, mid, b):
        return BRepBuilderAPI_MakeEdge(GC_MakeArcOfCircle(pt(*a), pt(*mid), pt(*b)).Value()).Edge()

    wire = BRepBuilderAPI_MakeWire()
    wire.Add(line((x0 + r, y0), (x1 - r, y0)))
    wire.Add(arc((x1 - r, y0), (x1 - k, y0 + k), (x1, y0 + r)))
    wire.Add(line((x1, y0 + r), (x1, y1 - r)))
    wire.Add(arc((x1, y1 - r), (x1 - k, y1 - k), (x1 - r, y1)))
    wire.Add(line((x1 - r, y1), (x0 + r, y1)))
    wire.Add(arc((x0 + r, y1), (x0 + k, y1 - k), (x0, y1 - r)))
    wire.Add(line((x0, y1 - r), (x0, y0 + r)))
    wire.Add(arc((x0, y0 + r), (x0 + k, y0 + k), (x0 + r, y0)))
    face = BRepBuilderAPI_MakeFace(wire.Wire()).Face()
    return BRepPrimAPI_MakePrism(face, gp_Vec(0, 0, z1 - z0)).Shape()


def polygon_prism(points, z0, z1):
    poly = BRepBuilderAPI_MakePolygon()
    for x, y in points:
        poly.Add(gp_Pnt(x, y, z0))
    poly.Close()
    face = BRepBuilderAPI_MakeFace(poly.Wire()).Face()
    return BRepPrimAPI_MakePrism(face, gp_Vec(0, 0, z1 - z0)).Shape()


def edges_of(shape):
    explorer = TopExp_Explorer(shape, TopAbs_EDGE)
    seen = []
    while explorer.More():
        edge = TopoDS.Edge(explorer.Current())
        if not any(edge.IsSame(other) for other in seen):
            seen.append(edge)
        explorer.Next()
    return seen


def edge_ends(edge):
    curve = BRepAdaptor_Curve(edge)
    first, last = curve.FirstParameter(), curve.LastParameter()
    return curve.Value(first), curve.Value(last), curve.Value((first + last) / 2)


def face_normal_at(face, point):
    surface = BRep_Tool.Surface_s(face)
    projector = GeomAPI_ProjectPointOnSurf(point, surface)
    u, v = projector.LowerDistanceParameters()
    props = GeomLProp_SLProps(surface, u, v, 1, 1e-6)
    return props.Normal()


def sharp_vertical_edges(shape, min_angle_deg=8.0):
    """Edges parallel to Z whose two faces meet at a real angle (not tangent seams)."""
    edge_faces = EdgeFaceMap()
    TopExp.MapShapesAndAncestors_s(shape, TopAbs_EDGE, TopAbs_FACE, edge_faces)
    result = []
    for index in range(1, edge_faces.Extent() + 1):
        edge = TopoDS.Edge(edge_faces.FindKey(index))
        start, end, middle = edge_ends(edge)
        if abs(start.X() - end.X()) > 1e-6 or abs(start.Y() - end.Y()) > 1e-6:
            continue
        if abs(start.Z() - end.Z()) < 1e-6:
            continue
        faces = edge_faces.FindFromIndex(index)
        if faces.Extent() != 2:
            continue
        normal_a = face_normal_at(TopoDS.Face(faces.First()), middle)
        normal_b = face_normal_at(TopoDS.Face(faces.Last()), middle)
        cos_angle = abs(normal_a.Dot(normal_b))
        if cos_angle < math.cos(math.radians(min_angle_deg)):
            result.append(edge)
    return result


def fillet_edges(shape, edges, radius):
    maker = BRepFilletAPI_MakeFillet(shape)
    for edge in edges:
        maker.Add(radius, edge)
    maker.Build()
    if not maker.IsDone():
        raise RuntimeError("fillet failed")
    return maker.Shape()


def chamfer_plane_edges(shape, z_plane, distance):
    """Chamfer every edge lying in the plane Z = z_plane."""
    maker = BRepFilletAPI_MakeChamfer(shape)
    count = 0
    for edge in edges_of(shape):
        start, end, middle = edge_ends(edge)
        if all(abs(point.Z() - z_plane) < 1e-6 for point in (start, end, middle)):
            maker.Add(distance, edge)
            count += 1
    maker.Build()
    if not maker.IsDone() or count == 0:
        raise RuntimeError("chamfer failed")
    return maker.Shape()


# --------------------------------------------------------------------------------------
# Geometry
# --------------------------------------------------------------------------------------
def outline_solid(d, z0, z1, with_tab):
    """Body + ears + feet (+ lanyard tab) as one prism between z0 and z1."""
    half_h = d["outer_h"] / 2
    solid = rounded_rect_prism(0, 0, d["outer_w"], d["outer_h"], d["outer_r"], z0, z1)
    for side in (-1, 1):
        x = side * d["ear_x"]
        base_y = half_h - 1.3
        ear = polygon_prism(
            [
                (x - d["ear_half_base"], base_y),
                (x + d["ear_half_base"], base_y),
                (x + side * d["ear_tip_out"], half_h + d["ear_height"]),
            ],
            z0,
            z1,
        )
        solid = fuse(solid, ear)
        foot = box(x - d["foot_w"] / 2, x + d["foot_w"] / 2, -half_h - d["foot_h"], -half_h + 2.0, z0, z1)
        solid = fuse(solid, foot)
    if with_tab:
        tab = box(-d["tab_w"] / 2, d["tab_w"] / 2, half_h - 1.0, half_h + d["tab_h"], z0, z1)
        solid = fuse(solid, tab)
    solid = unify(solid)
    solid = fillet_edges(solid, sharp_vertical_edges(solid), d["edge_fillet"])
    return solid


def build_tub(d, layout):
    z_rim = d["tub_depth"]
    tub = outline_solid(d, 0.0, z_rim, with_tab=False)
    tub = chamfer_plane_edges(tub, 0.0, d["front_chamfer"])

    cavity = rounded_rect_prism(0, 0, d["cavity_w"], d["cavity_h"], d["cavity_r"], d["front_t"], z_rim + 1)
    tub = cut(tub, cavity)

    # display window, centred on the OLED active area
    win = layout["window"]
    tub = cut(tub, box(win["x0"], win["x1"], win["y0"], win["y1"], -1, d["front_t"] + 1))

    # OLED corner locators (L-shaped ribs rising from the front wall)
    rib_t, rib_len = 1.2, 4.0
    rib_top = d["front_t"] + d["oled_glass_t"] + d["oled_pcb_t"] + 0.5
    px = d["oled_pcb_w"] / 2 + d["oled_clear"]
    py = d["oled_pcb_h"] / 2 + d["oled_clear"]
    for sx in (-1, 1):
        for sy in (-1, 1):
            rib_x = box(*sorted((sx * px, sx * (px + rib_t))), *sorted((sy * (py - rib_len), sy * (py + rib_t))), d["front_t"] - 0.2, rib_top)
            rib_y = box(*sorted((sx * (px - rib_len), sx * (px + rib_t))), *sorted((sy * py, sy * (py + rib_t))), d["front_t"] - 0.2, rib_top)
            tub = fuse(tub, fuse(rib_x, rib_y))

    # USB-C: thin the wall so the receptacle mouth sits flush, then an open notch to the rim
    usb = layout["usb_notch"]
    rec = layout["usb_recess"]
    tub = cut(tub, box(rec["x0"], rec["x1"], rec["y0"], rec["y1"], rec["z0"], z_rim + 1))
    tub = cut(tub, box(usb["x0"], usb["x1"], usb["y0"], usb["y1"], usb["z0"], z_rim + 1))

    # slide-switch lever notch in the bottom wall
    sw = layout["switch_notch"]
    tub = cut(tub, box(sw["x0"], sw["x1"], sw["y0"], sw["y1"], sw["z0"], z_rim + 1))

    # screw pilot holes in ears and feet
    for sx in (-1, 1):
        for sy in (-1, 1):
            tub = cut(tub, cyl_z(sx * d["ear_x"], sy * d["screw_y"], z_rim - d["pilot_depth"], z_rim + 1, d["pilot_d"]))
    return unify(tub)


def build_lid(d, layout):
    z0, z1 = d["tub_depth"], d["depth"]
    lid = outline_solid(d, z0, z1, with_tab=True)
    lid = chamfer_plane_edges(lid, z1, d["lid_chamfer"])

    for rib in layout["lid_ribs"]:
        lid = fuse(lid, box(rib["x0"], rib["x1"], rib["y0"], rib["y1"], rib["z0"], z0 + 0.2))

    for sx in (-1, 1):
        for sy in (-1, 1):
            x, y = sx * d["ear_x"], sy * d["screw_y"]
            lid = cut(lid, cyl_z(x, y, z0 - 1, z1 + 1, d["clear_d"]))
            cone_axis = gp_Ax2(gp_Pnt(x, y, z1 - d["csk_depth"]), gp_Dir(0, 0, 1))
            cone = BRepPrimAPI_MakeCone(cone_axis, d["clear_d"] / 2, d["csk_d"] / 2, d["csk_depth"]).Shape()
            lid = cut(lid, cone)

    tab_hole_y = d["outer_h"] / 2 + d["tab_h"] - 1.9 - d["lanyard_d"] / 2
    lid = cut(lid, cyl_z(0, tab_hole_y, z0 - 1, z1 + 1, d["lanyard_d"]))
    return unify(lid)


def build_layout(d):
    """Positions of everything inside, derived from the parameters."""
    half_w, half_h = d["cavity_w"] / 2, d["cavity_h"] / 2
    z_rim = d["tub_depth"]
    x_wall_out = -d["outer_w"] / 2

    # layer A - OLED against the front wall
    aa_cy = d["oled_aa_offset_y"]
    window = {
        "x0": -d["oled_aa_w"] / 2 - d["window_margin_x"],
        "x1": d["oled_aa_w"] / 2 + d["window_margin_x"],
        "y0": aa_cy - d["oled_aa_h"] / 2 - d["window_margin_y"],
        "y1": aa_cy + d["oled_aa_h"] / 2 + d["window_margin_y"],
    }
    z_glass0 = d["front_t"]
    z_pcb0 = z_glass0 + d["oled_glass_t"]
    z_pcb1 = z_pcb0 + d["oled_pcb_t"]

    # layer C - boards against the lid, components facing the battery
    mcu_x0 = x_wall_out + d["usb_overhang"]          # PCB edge so the USB mouth is flush outside
    mcu_x1 = mcu_x0 + d["mcu_l"]
    mcu_pcb_z0 = z_rim - d["mcu_pcb_t"]
    usb_z0 = mcu_pcb_z0 - d["usb_h"]
    chg_x0 = mcu_x1 + 2.3
    chg_x1 = chg_x0 + d["chg_w"]
    chg_pcb_z0 = z_rim - d["chg_pcb_t"]

    # layer B - battery between them
    bat_z0 = z_pcb1 + 1.5
    bat_y1 = 8.0

    components = {
        "oled_glass": ("box", -d["oled_glass_w"] / 2, d["oled_glass_w"] / 2, -d["oled_glass_h"] / 2, d["oled_glass_h"] / 2, z_glass0, z_pcb0),
        "oled_pcb": ("box", -d["oled_pcb_w"] / 2, d["oled_pcb_w"] / 2, -d["oled_pcb_h"] / 2, d["oled_pcb_h"] / 2, z_pcb0, z_pcb1),
        "oled_back_parts": ("box", -12.0, 12.0, -10.0, 10.0, z_pcb1, z_pcb1 + 1.0),
        "battery_502030": ("box", -d["bat_w"] / 2, d["bat_w"] / 2, bat_y1 - d["bat_h"], bat_y1, bat_z0, bat_z0 + d["bat_t"]),
        "mcu_pcb": ("box", mcu_x0, mcu_x1, -d["mcu_w"] / 2, d["mcu_w"] / 2, mcu_pcb_z0, z_rim),
        "mcu_parts": ("box", mcu_x0 + 7.5, mcu_x1, -d["mcu_w"] / 2 + 0.5, d["mcu_w"] / 2 - 0.5, mcu_pcb_z0 - 1.6, mcu_pcb_z0),
        "mcu_usb_c": ("box", x_wall_out, x_wall_out + 7.35, -d["usb_w"] / 2, d["usb_w"] / 2, usb_z0, mcu_pcb_z0),
        "charger_pcb": ("box", chg_x0, chg_x1, -d["chg_l"] / 2, d["chg_l"] / 2, chg_pcb_z0, z_rim),
        "charger_parts": ("box", chg_x0 + 0.5, chg_x1 - 0.5, -d["chg_l"] / 2 + 7.5, d["chg_l"] / 2, chg_pcb_z0 - 1.6, chg_pcb_z0),
        "charger_usb_c_unused": ("box", (chg_x0 + chg_x1) / 2 - 4.47, (chg_x0 + chg_x1) / 2 + 4.47, -d["chg_l"] / 2 - 1.0, -d["chg_l"] / 2 + 6.35, chg_pcb_z0 - 3.26, chg_pcb_z0),
        "touch_ttp223": ("box", -7.5, 7.5, half_h - 2.0, half_h, d["front_t"] + 0.2, d["front_t"] + 11.2),
        "shake_sw18010p": ("cyl_x", -5.75, 5.75, 11.3, bat_z0 + 2.6, 4.5),
        "haptic_motor_1027": ("cyl_x", 17.0, 19.7, -2.0, d["front_t"] + 0.5 + 5.0, 10.0),
        "slide_switch_body": ("box", -6.3, 2.3, -half_h, -half_h + 3.5, z_rim - 3.6, z_rim),
        "slide_switch_lever": ("box", -3.0, -1.0, -half_h - 4.0, -half_h, z_rim - 2.8, z_rim - 0.8),
    }

    usb_recess = {
        "x0": mcu_x0,
        "x1": -half_w + 0.01,
        "y0": -d["mcu_w"] / 2 - 0.4,
        "y1": d["mcu_w"] / 2 + 0.4,
        "z0": usb_z0 - 0.8,
    }
    usb_notch = {
        "x0": x_wall_out - 1,
        "x1": -half_w + 0.01,
        "y0": -d["usb_w"] / 2 - d["usb_clear"],
        "y1": d["usb_w"] / 2 + d["usb_clear"],
        "z0": usb_z0 - d["usb_clear"],
    }
    switch_notch = {"x0": -4.3, "x1": 0.3, "y0": -d["outer_h"] / 2 - 1, "y1": -half_h + 0.01, "z0": z_rim - 3.1}

    rib_z0 = z_rim - 3.2
    lid_ribs = [
        {"x0": mcu_x1 + 0.2, "x1": mcu_x1 + 1.4, "y0": -7.0, "y1": 7.0, "z0": rib_z0},                    # USB push-in stop
        {"x0": mcu_x0 + 8.0, "x1": mcu_x1 - 2.0, "y0": d["mcu_w"] / 2 + 0.25, "y1": d["mcu_w"] / 2 + 1.25, "z0": z_rim - 2.0},
        {"x0": mcu_x0 + 8.0, "x1": mcu_x1 - 2.0, "y0": -d["mcu_w"] / 2 - 1.25, "y1": -d["mcu_w"] / 2 - 0.25, "z0": z_rim - 2.0},
    ]
    return {
        "window": window,
        "components": components,
        "usb_recess": usb_recess,
        "usb_notch": usb_notch,
        "switch_notch": switch_notch,
        "lid_ribs": lid_ribs,
        "aa_center_y": aa_cy,
    }


def component_solid(spec):
    kind = spec[0]
    if kind == "box":
        return box(*spec[1:])
    if kind == "cyl_x":
        return cyl_x(*spec[1:])
    raise ValueError(kind)


# --------------------------------------------------------------------------------------
# Checks
# --------------------------------------------------------------------------------------
def run_checks(d, layout, tub, lid, parts):
    report = {"pass": True, "checks": [], "info": {}}

    def check(name, ok, detail):
        report["checks"].append({"name": name, "ok": bool(ok), "detail": detail})
        if not ok:
            report["pass"] = False

    check("tub is a valid solid", BRepCheck_Analyzer(tub).IsValid(), "BRepCheck")
    check("lid is a valid solid", BRepCheck_Analyzer(lid).IsValid(), "BRepCheck")

    # interference: every component against both shells, and against each other
    worst = 0.0
    clashes = []
    names = list(parts)
    for name in names:
        for shell_name, shell in (("tub", tub), ("lid", lid)):
            overlap = common_volume(parts[name], shell)
            worst = max(worst, overlap)
            if overlap > 0.01:
                clashes.append(f"{name} x {shell_name}: {overlap:.2f} mm3")
    same_assembly = [
        {"oled_glass", "oled_pcb", "oled_back_parts"},
        {"mcu_pcb", "mcu_parts", "mcu_usb_c"},
        {"charger_pcb", "charger_parts", "charger_usb_c_unused"},
        {"slide_switch_body", "slide_switch_lever"},
    ]
    for i, a in enumerate(names):
        for b in names[i + 1:]:
            if any(a in group and b in group for group in same_assembly):
                continue
            overlap = common_volume(parts[a], parts[b])
            worst = max(worst, overlap)
            if overlap > 0.01:
                clashes.append(f"{a} x {b}: {overlap:.2f} mm3")
    check("no interference (components vs shells vs each other)", not clashes, clashes or f"largest overlap {worst:.4f} mm3")

    # clearances that matter
    gaps = {
        "battery to MCU USB shell": min_distance(parts["battery_502030"], parts["mcu_usb_c"]),
        "battery to OLED back parts": min_distance(parts["battery_502030"], parts["oled_back_parts"]),
        "battery to haptic motor": min_distance(parts["battery_502030"], parts["haptic_motor_1027"]),
        "touch sensor to OLED PCB": min_distance(parts["touch_ttp223"], parts["oled_pcb"]),
        "touch sensor to charger": min_distance(parts["touch_ttp223"], parts["charger_parts"]),
        "charger PCB to tub wall": min_distance(parts["charger_pcb"], tub),
        "MCU PCB to charger PCB": min_distance(parts["mcu_pcb"], parts["charger_pcb"]),
        "shake switch to battery": min_distance(parts["shake_sw18010p"], parts["battery_502030"]),
        "slide switch to charger": min_distance(parts["slide_switch_body"], parts["charger_pcb"]),
        "haptic motor to tub wall": min_distance(parts["haptic_motor_1027"], tub),
    }
    report["info"]["clearances_mm"] = {key: round(value, 2) for key, value in gaps.items()}
    tight = {key: round(value, 2) for key, value in gaps.items() if value < 0.3}
    check("all listed clearances >= 0.3 mm", not tight, tight or "ok")

    # window shows the whole active area, with tolerance for the assumed offset
    win = layout["window"]
    aa_y0 = layout["aa_center_y"] - d["oled_aa_h"] / 2
    aa_y1 = layout["aa_center_y"] + d["oled_aa_h"] / 2
    margin_y = min(aa_y0 - win["y0"], win["y1"] - aa_y1)
    margin_x = win["x1"] - d["oled_aa_w"] / 2
    check("window covers OLED active area", margin_x > 0.5 and margin_y > 1.0, f"margin x {margin_x:.2f}, y {margin_y:.2f} mm")
    glass_cover = min(d["oled_glass_h"] / 2 - win["y1"], win["y0"] + d["oled_glass_h"] / 2, d["oled_glass_w"] / 2 - win["x1"])
    check("glass overlaps the window frame on every side", glass_cover > 0.4, f"smallest overlap {glass_cover:.2f} mm")

    # USB mouth flush with the outside wall
    usb_box = bbox(parts["mcu_usb_c"])
    flush = usb_box[0] + d["outer_w"] / 2
    check("USB-C mouth flush with outer wall (+/-0.3)", abs(flush) <= 0.3, f"offset {flush:+.2f} mm")
    remaining_wall = d["wall"] - (d["wall"] - d["usb_overhang"])
    check("wall left at USB recess >= 0.8", remaining_wall >= 0.8, f"{remaining_wall:.2f} mm")

    # fastener sanity
    material_to_cavity = d["screw_offset"] - d["pilot_d"] / 2
    material_to_foot_bottom = d["wall"] + d["foot_h"] - d["screw_offset"] - d["pilot_d"] / 2
    check("pilot hole wall to cavity >= 1.2", material_to_cavity >= 1.2, f"{material_to_cavity:.2f} mm")
    check("pilot hole wall to foot bottom >= 1.2", material_to_foot_bottom >= 1.2, f"{material_to_foot_bottom:.2f} mm")
    screw_engagement = 8.0 - d["lid_t"]
    check("M2x8 screw fits pilot depth", screw_engagement <= d["pilot_depth"] - 1.0, f"engagement {screw_engagement:.1f} of {d['pilot_depth']:.1f} mm")

    # depth stack
    free_depth = d["tub_depth"] - d["front_t"]
    stack = d["oled_glass_t"] + d["oled_pcb_t"] + 1.0 + d["bat_t"] + d["usb_h"] + d["mcu_pcb_t"]
    check("depth stack fits with >= 1.5 mm for tape and wires", free_depth - stack >= 1.5, f"cavity {free_depth:.1f}, parts {stack:.2f}, spare {free_depth - stack:.2f} mm")

    # size and mass
    pla_density = 1.24e-3  # g/mm3
    xmin, ymin, zmin, xmax, ymax, zmax = bbox(fuse(tub, lid))
    report["info"]["overall_mm"] = [round(xmax - xmin, 1), round(ymax - ymin, 1), round(zmax - zmin, 1)]
    report["info"]["body_mm"] = [d["outer_w"], d["outer_h"], d["depth"]]
    report["info"]["tub_volume_cm3"] = round(volume(tub) / 1000, 2)
    report["info"]["lid_volume_cm3"] = round(volume(lid) / 1000, 2)
    report["info"]["shell_mass_g_pla_solid"] = round((volume(tub) + volume(lid)) * pla_density, 1)
    return report


# --------------------------------------------------------------------------------------
# Export
# --------------------------------------------------------------------------------------
def write_stl(shape, path, flip=False):
    if flip:
        turn = gp_Trsf()
        turn.SetRotation(gp_Ax1(gp_Pnt(0, 0, 0), gp_Dir(1, 0, 0)), math.pi)
        shape = BRepBuilderAPI_Transform(shape, turn, True).Shape()
        zmin = bbox(shape)[2]
        lift = gp_Trsf()
        lift.SetTranslation(gp_Vec(0, 0, -zmin))
        shape = BRepBuilderAPI_Transform(shape, lift, True).Shape()
    BRepMesh_IncrementalMesh(shape, 0.03, False, 0.2, True)
    writer = StlAPI_Writer()
    writer.ASCIIMode = False
    if not writer.Write(shape, str(path)):
        raise RuntimeError(f"STL write failed: {path}")


def write_step(named_shapes, path):
    from OCP.Quantity import Quantity_Color, Quantity_TOC_RGB
    from OCP.STEPCAFControl import STEPCAFControl_Writer
    from OCP.STEPControl import STEPControl_AsIs
    from OCP.TCollection import TCollection_ExtendedString
    from OCP.TDataStd import TDataStd_Name
    from OCP.TDocStd import TDocStd_Document
    from OCP.XCAFApp import XCAFApp_Application
    from OCP.XCAFDoc import XCAFDoc_ColorSurf, XCAFDoc_DocumentTool

    doc = TDocStd_Document(TCollection_ExtendedString("XmlOcaf"))
    XCAFApp_Application.GetApplication_s().InitDocument(doc)
    shape_tool = XCAFDoc_DocumentTool.ShapeTool_s(doc.Main())
    color_tool = XCAFDoc_DocumentTool.ColorTool_s(doc.Main())
    for name, shape, rgb in named_shapes:
        label = shape_tool.AddShape(shape, False)
        TDataStd_Name.Set_s(label, TCollection_ExtendedString(name))
        color_tool.SetColor(label, Quantity_Color(rgb[0], rgb[1], rgb[2], Quantity_TOC_RGB), XCAFDoc_ColorSurf)
    writer = STEPCAFControl_Writer()
    writer.SetNameMode(True)
    writer.SetColorMode(True)
    writer.Transfer(doc, STEPControl_AsIs)
    if writer.Write(str(path)) != 1:
        raise RuntimeError(f"STEP write failed: {path}")


COLORS = {
    "tub": (0.98, 0.80, 0.30),
    "lid": (0.95, 0.62, 0.22),
    "oled": (0.05, 0.05, 0.07),
    "battery": (0.70, 0.72, 0.76),
    "mcu": (0.10, 0.35, 0.65),
    "charger": (0.15, 0.45, 0.80),
    "other": (0.80, 0.25, 0.25),
}


def color_for(name):
    for key in ("oled", "battery", "mcu", "charger"):
        if name.startswith(key):
            return COLORS[key]
    return COLORS["other"]


def build(params=None, out_dir=None, export=True):
    d = derived(params or PARAMS)
    layout = build_layout(d)
    tub = build_tub(d, layout)
    lid = build_lid(d, layout)
    parts = {name: component_solid(spec) for name, spec in layout["components"].items()}
    report = run_checks(d, layout, tub, lid, parts)
    if export:
        out_dir = Path(out_dir or Path(__file__).parent / "out")
        out_dir.mkdir(parents=True, exist_ok=True)
        write_stl(tub, out_dir / "clink_tub_print.stl")
        write_stl(lid, out_dir / "clink_lid_print.stl", flip=True)
        named = [("tub", tub, COLORS["tub"]), ("lid", lid, COLORS["lid"])]
        named += [(name, shape, color_for(name)) for name, shape in parts.items()]
        write_step(named, out_dir / "clink_assembly.step")
        write_step([("tub", tub, COLORS["tub"])], out_dir / "clink_tub.step")
        write_step([("lid", lid, COLORS["lid"])], out_dir / "clink_lid.step")
        (out_dir / "check_report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    return d, layout, tub, lid, parts, report


if __name__ == "__main__":
    _, _, _, _, _, result = build()
    for item in result["checks"]:
        print(("PASS " if item["ok"] else "FAIL ") + item["name"] + " - " + str(item["detail"]))
    print(json.dumps(result["info"], indent=2))
    sys.exit(0 if result["pass"] else 1)
