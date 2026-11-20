"""
Pure-Python GLTF 2.0 Binary (.glb) Generator for Low-Poly 3D Traffic Models
Generates low-poly vehicles:
- Car (sedan with cabin, hood, trunk, wheels)
- Bus (MTC transit bus with windshield, windows, chassis)
- Truck (Commercial freight truck with cab and cargo box)
- Motorcycle (Two-wheeler with chassis, seat, handlebar, wheels)
- Auto-rickshaw (Chennai yellow 3-wheeler with canopy and open cabin)
- Ambulance (Emergency vehicle with roof lightbar)
All models have forward facing along +Y or +X, origin at ground center (Z=0).
"""

import struct
import json
import os
import math

def build_glb(vertices, normals, indices, color_rgba=(0.0, 0.9, 1.0, 1.0), metallic=0.3, roughness=0.6):
    """
    Assembles a binary GLTF 2.0 (.glb) container from mesh vertex/normal/index arrays.
    """
    # 1. Binary buffer layout:
    # BufferView 0: Vertex positions (float32 * 3 * N)
    # BufferView 1: Vertex normals (float32 * 3 * N)
    # BufferView 2: Indices (uint16 * M)

    pos_bytes = bytearray()
    min_pos = [float('inf')] * 3
    max_pos = [float('-inf')] * 3
    for x, y, z in vertices:
        pos_bytes.extend(struct.pack('<fff', x, y, z))
        min_pos[0] = min(min_pos[0], x)
        min_pos[1] = min(min_pos[1], y)
        min_pos[2] = min(min_pos[2], z)
        max_pos[0] = max(max_pos[0], x)
        max_pos[1] = max(max_pos[1], y)
        max_pos[2] = max(max_pos[2], z)

    norm_bytes = bytearray()
    for nx, ny, nz in normals:
        norm_bytes.extend(struct.pack('<fff', nx, ny, nz))

    idx_bytes = bytearray()
    for idx in indices:
        idx_bytes.extend(struct.pack('<H', idx))

    # Pad pos_bytes, norm_bytes, idx_bytes to 4-byte alignment
    def pad(b):
        rem = len(b) % 4
        if rem != 0:
            b.extend(b'\x00' * (4 - rem))
        return b

    pos_bytes = pad(pos_bytes)
    norm_bytes = pad(norm_bytes)
    idx_bytes = pad(idx_bytes)

    bin_data = pos_bytes + norm_bytes + idx_bytes

    offset_pos = 0
    len_pos = len(pos_bytes)

    offset_norm = len_pos
    len_norm = len(norm_bytes)

    offset_idx = len_pos + len_norm
    len_idx = len(idx_bytes)

    # 2. JSON Chunk
    gltf_dict = {
        "asset": {"version": "2.0", "generator": "ITS-Traffic-Model-Builder-v1.0"},
        "scene": 0,
        "scenes": [{"nodes": [0]}],
        "nodes": [{"mesh": 0, "name": "vehicle_root"}],
        "materials": [{
            "pbrMetallicRoughness": {
                "baseColorFactor": list(color_rgba),
                "metallicFactor": metallic,
                "roughnessFactor": roughness
            },
            "doubleSided": True
        }],
        "meshes": [{
            "primitives": [{
                "attributes": {
                    "POSITION": 0,
                    "NORMAL": 1
                },
                "indices": 2,
                "material": 0
            }]
        }],
        "accessors": [
            {
                "bufferView": 0,
                "byteOffset": 0,
                "componentType": 5126,  # FLOAT
                "count": len(vertices),
                "type": "VEC3",
                "max": max_pos,
                "min": min_pos
            },
            {
                "bufferView": 1,
                "byteOffset": 0,
                "componentType": 5126,  # FLOAT
                "count": len(normals),
                "type": "VEC3"
            },
            {
                "bufferView": 2,
                "byteOffset": 0,
                "componentType": 5123,  # UNSIGNED_SHORT
                "count": len(indices),
                "type": "SCALAR",
                "max": [max(indices)],
                "min": [min(indices)]
            }
        ],
        "bufferViews": [
            {
                "buffer": 0,
                "byteOffset": offset_pos,
                "byteLength": len_pos,
                "target": 34962  # ARRAY_BUFFER
            },
            {
                "buffer": 0,
                "byteOffset": offset_norm,
                "byteLength": len_norm,
                "target": 34962  # ARRAY_BUFFER
            },
            {
                "buffer": 0,
                "byteOffset": offset_idx,
                "byteLength": len_idx,
                "target": 34963  # ELEMENT_ARRAY_BUFFER
            }
        ],
        "buffers": [{"byteLength": len(bin_data)}]
    }

    json_bytes = json.dumps(gltf_dict).encode('utf-8')
    rem = len(json_bytes) % 4
    if rem != 0:
        json_bytes += b' ' * (4 - rem)

    # 3. Header & Chunks assembly
    total_len = 12 + 8 + len(json_bytes) + 8 + len(bin_data)
    header = struct.pack('<4sII', b'glTF', 2, total_len)
    chunk0_hdr = struct.pack('<I4s', len(json_bytes), b'JSON')
    chunk1_hdr = struct.pack('<I4s', len(bin_data), b'BIN\0')

    return header + chunk0_hdr + json_bytes + chunk1_hdr + bin_data


class MeshBuilder:
    def __init__(self):
        self.vertices = []
        self.normals = []
        self.indices = []

    def add_quad(self, v0, v1, v2, v3, normal=None):
        """Adds a quad from 4 counter-clockwise vertices."""
        if normal is None:
            # Compute face normal
            ax, ay, az = v1[0] - v0[0], v1[1] - v0[1], v1[2] - v0[2]
            bx, by, bz = v2[0] - v0[0], v2[1] - v0[1], v2[2] - v0[2]
            nx = ay * bz - az * by
            ny = az * bx - ax * bz
            nz = ax * by - ay * bx
            mag = math.sqrt(nx*nx + ny*ny + nz*nz) or 1.0
            normal = (nx/mag, ny/mag, nz/mag)

        base_idx = len(self.vertices)
        self.vertices.extend([v0, v1, v2, v3])
        self.normals.extend([normal, normal, normal, normal])
        self.indices.extend([base_idx, base_idx + 1, base_idx + 2,
                             base_idx, base_idx + 2, base_idx + 3])

    def add_box(self, cx, cy, cz, dx, dy, dz):
        """Adds an axis-aligned box centered at (cx, cy, cz)."""
        hx, hy, hz = dx*0.5, dy*0.5, dz*0.5
        # 8 corners
        # Bottom: z - hz, Top: z + hz
        # +Z (Top)
        self.add_quad(
            (cx - hx, cy - hy, cz + hz),
            (cx + hx, cy - hy, cz + hz),
            (cx + hx, cy + hy, cz + hz),
            (cx - hx, cy + hy, cz + hz),
            (0, 0, 1)
        )
        # -Z (Bottom)
        self.add_quad(
            (cx - hx, cy + hy, cz - hz),
            (cx + hx, cy + hy, cz - hz),
            (cx + hx, cy - hy, cz - hz),
            (cx - hx, cy - hy, cz - hz),
            (0, 0, -1)
        )
        # +Y (Front / Head)
        self.add_quad(
            (cx - hx, cy + hy, cz - hz),
            (cx + hx, cy + hy, cz - hz),
            (cx + hx, cy + hy, cz + hz),
            (cx - hx, cy + hy, cz + hz),
            (0, 1, 0)
        )
        # -Y (Rear)
        self.add_quad(
            (cx + hx, cy - hy, cz - hz),
            (cx - hx, cy - hy, cz - hz),
            (cx - hx, cy - hy, cz + hz),
            (cx + hx, cy - hy, cz + hz),
            (0, -1, 0)
        )
        # -X (Left)
        self.add_quad(
            (cx - hx, cy - hy, cz - hz),
            (cx - hx, cy + hy, cz - hz),
            (cx - hx, cy + hy, cz + hz),
            (cx - hx, cy - hy, cz + hz),
            (-1, 0, 0)
        )
        # +X (Right)
        self.add_quad(
            (cx + hx, cy + hy, cz - hz),
            (cx + hx, cy - hy, cz - hz),
            (cx + hx, cy - hy, cz + hz),
            (cx + hx, cy + hy, cz + hz),
            (1, 0, 0)
        )


def make_car():
    """Passenger sedan (Length 4.5m along Y, Width 1.8m along X, Height 1.5m along Z)."""
    m = MeshBuilder()
    # Chassis / lower body
    m.add_box(0, 0, 0.45, 1.8, 4.4, 0.5)
    # Cabin / greenhouse (set back towards rear)
    m.add_box(0, -0.2, 0.95, 1.5, 2.2, 0.55)
    # Hood slope hint
    m.add_box(0, 1.4, 0.58, 1.6, 1.0, 0.12)
    # Wheels (4 black cylinders/boxes)
    m.add_box(-0.92,  1.2, 0.25, 0.15, 0.6, 0.5)
    m.add_box( 0.92,  1.2, 0.25, 0.15, 0.6, 0.5)
    m.add_box(-0.92, -1.2, 0.25, 0.15, 0.6, 0.5)
    m.add_box( 0.92, -1.2, 0.25, 0.15, 0.6, 0.5)
    # Headlights (bright front indicators)
    m.add_box(-0.65, 2.21, 0.5, 0.35, 0.05, 0.15)
    m.add_box( 0.65, 2.21, 0.5, 0.35, 0.05, 0.15)
    return build_glb(m.vertices, m.normals, m.indices, (0.0, 0.85, 1.0, 1.0))


def make_auto():
    """Chennai Auto-Rickshaw (3-wheeler: Length 2.8m, Width 1.4m, Height 1.8m)."""
    m = MeshBuilder()
    # Lower chassis
    m.add_box(0, 0, 0.35, 1.35, 2.7, 0.35)
    # Cabin roof / canopy (distinct yellow hood)
    m.add_box(0, -0.15, 1.15, 1.38, 2.0, 0.75)
    # Front angled nose
    m.add_box(0, 1.05, 0.65, 0.9, 0.65, 0.6)
    # Front single wheel
    m.add_box(0, 1.1, 0.22, 0.15, 0.45, 0.44)
    # Rear two wheels
    m.add_box(-0.7, -0.7, 0.22, 0.15, 0.45, 0.44)
    m.add_box( 0.7, -0.7, 0.22, 0.15, 0.45, 0.44)
    # Front headlight
    m.add_box(0, 1.39, 0.7, 0.25, 0.04, 0.2)
    return build_glb(m.vertices, m.normals, m.indices, (1.0, 0.76, 0.0, 1.0), metallic=0.1, roughness=0.7)


def make_bus():
    """MTC Transit Bus (Length 11.5m, Width 2.6m, Height 3.2m)."""
    m = MeshBuilder()
    # Main bus body
    m.add_box(0, 0, 1.6, 2.6, 11.2, 2.6)
    # Roof AC / vent unit
    m.add_box(0, 0.5, 3.0, 1.6, 3.5, 0.25)
    # 6 wheels
    for wy in [3.5, -3.2, -4.6]:
        m.add_box(-1.32, wy, 0.45, 0.18, 0.9, 0.9)
        m.add_box( 1.32, wy, 0.45, 0.18, 0.9, 0.9)
    # Front windshield visor
    m.add_box(0, 5.62, 2.1, 2.4, 0.05, 1.1)
    return build_glb(m.vertices, m.normals, m.indices, (0.96, 0.62, 0.07, 1.0), metallic=0.2, roughness=0.5)


def make_truck():
    """Commercial Truck (Length 8.5m, Width 2.5m, Height 3.2m)."""
    m = MeshBuilder()
    # Front cab
    m.add_box(0, 2.5, 1.45, 2.4, 2.2, 2.2)
    # Rear cargo container box
    m.add_box(0, -1.0, 1.75, 2.5, 5.8, 2.6)
    # 6 wheels
    m.add_box(-1.25,  2.5, 0.45, 0.18, 0.85, 0.9)
    m.add_box( 1.25,  2.5, 0.45, 0.18, 0.85, 0.9)
    m.add_box(-1.25, -2.5, 0.45, 0.18, 0.85, 0.9)
    m.add_box( 1.25, -2.5, 0.45, 0.18, 0.85, 0.9)
    m.add_box(-1.25, -3.6, 0.45, 0.18, 0.85, 0.9)
    m.add_box( 1.25, -3.6, 0.45, 0.18, 0.85, 0.9)
    return build_glb(m.vertices, m.normals, m.indices, (0.93, 0.27, 0.27, 1.0), metallic=0.3, roughness=0.6)


def make_motorcycle():
    """Two-Wheeler / Motorcycle (Length 2.0m, Width 0.8m, Height 1.2m)."""
    m = MeshBuilder()
    # Frame / body
    m.add_box(0, 0, 0.55, 0.35, 1.3, 0.45)
    # Seat
    m.add_box(0, -0.2, 0.75, 0.38, 0.65, 0.15)
    # Handlebar
    m.add_box(0, 0.45, 0.95, 0.8, 0.1, 0.08)
    # Front wheel
    m.add_box(0, 0.75, 0.35, 0.12, 0.65, 0.7)
    # Rear wheel
    m.add_box(0, -0.75, 0.35, 0.12, 0.65, 0.7)
    return build_glb(m.vertices, m.normals, m.indices, (0.65, 0.33, 0.97, 1.0), metallic=0.4, roughness=0.4)


def make_ambulance():
    """Emergency Ambulance (Length 5.6m, Width 2.2m, Height 2.6m)."""
    m = MeshBuilder()
    # Van body
    m.add_box(0, 0, 1.2, 2.15, 5.4, 1.8)
    # Cab windshield slant
    m.add_box(0, 1.8, 1.3, 2.05, 1.4, 1.5)
    # 4 wheels
    m.add_box(-1.1,  1.6, 0.4, 0.16, 0.75, 0.8)
    m.add_box( 1.1,  1.6, 0.4, 0.16, 0.75, 0.8)
    m.add_box(-1.1, -1.6, 0.4, 0.16, 0.75, 0.8)
    m.add_box( 1.1, -1.6, 0.4, 0.16, 0.75, 0.8)
    # Red roof lightbar
    m.add_box(0, 1.1, 2.22, 1.4, 0.35, 0.16)
    return build_glb(m.vertices, m.normals, m.indices, (1.0, 0.15, 0.15, 1.0), metallic=0.1, roughness=0.5)


def generate_all_models(out_dir):
    os.makedirs(out_dir, exist_ok=True)
    models = {
        "car.glb": make_car(),
        "auto.glb": make_auto(),
        "bus.glb": make_bus(),
        "truck.glb": make_truck(),
        "motorcycle.glb": make_motorcycle(),
        "ambulance.glb": make_ambulance(),
    }
    for fname, data in models.items():
        path = os.path.join(out_dir, fname)
        with open(path, "wb") as f:
            f.write(data)
        print(f"[ModelGen] Generated {fname}: {len(data)} bytes ({len(data)//1024} KB)")

if __name__ == "__main__":
    target = os.path.join(os.path.dirname(__file__), "dashboard", "static", "models")
    generate_all_models(target)
