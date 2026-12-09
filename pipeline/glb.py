"""Minimal glTF 2.0 binary writer: one mesh, one primitive, the attributes we need."""
from __future__ import annotations

import json
import struct

import numpy as np

_COMPONENT = {np.dtype("float32"): 5126, np.dtype("uint8"): 5121, np.dtype("uint16"): 5123,
              np.dtype("uint32"): 5125, np.dtype("int8"): 5120, np.dtype("int16"): 5122}
_TYPE = {1: "SCALAR", 2: "VEC2", 3: "VEC3", 4: "VEC4"}


def write_glb(path, attributes: dict[str, np.ndarray], indices: np.ndarray, normalized=(), extras=None) -> int:
    """attributes: name -> (n, k) array. Returns the file size."""
    bin_parts, views, accessors = [], [], []
    offset = 0

    def add(arr: np.ndarray, target: int | None, norm=False, minmax=False):
        nonlocal offset
        arr = np.ascontiguousarray(arr)
        data = arr.tobytes()
        pad = (-len(data)) % 4
        bin_parts.append(data + b"\0" * pad)
        view = {"buffer": 0, "byteOffset": offset, "byteLength": len(data)}
        if target:
            view["target"] = target
        views.append(view)
        offset += len(data) + pad
        k = 1 if arr.ndim == 1 else arr.shape[1]
        acc = {"bufferView": len(views) - 1, "componentType": _COMPONENT[arr.dtype], "count": int(arr.shape[0]),
               "type": _TYPE[k]}
        if norm:
            acc["normalized"] = True
        if minmax:
            acc["min"] = arr.min(0).tolist() if arr.ndim > 1 else [arr.min().item()]
            acc["max"] = arr.max(0).tolist() if arr.ndim > 1 else [arr.max().item()]
        accessors.append(acc)
        return len(accessors) - 1

    attrs = {}
    for name, arr in attributes.items():
        attrs[name] = add(arr, 34962, norm=name in normalized, minmax=name == "POSITION")
    idx = add(indices.astype(np.uint32 if indices.max() > 65535 else np.uint16), 34963)
    gltf = {
        "asset": {"version": "2.0", "generator": "sanpietro-pipeline"},
        "scene": 0, "scenes": [{"nodes": [0]}], "nodes": [{"mesh": 0}],
        "meshes": [{"primitives": [{"attributes": attrs, "indices": idx, "mode": 4}]}],
        "buffers": [{"byteLength": offset}], "bufferViews": views, "accessors": accessors,
    }
    if extras:
        gltf["meshes"][0]["extras"] = extras
    js = json.dumps(gltf, separators=(",", ":")).encode()
    js += b" " * ((-len(js)) % 4)
    binary = b"".join(bin_parts)
    total = 12 + 8 + len(js) + 8 + len(binary)
    with open(path, "wb") as f:
        f.write(struct.pack("<III", 0x46546C67, 2, total))
        f.write(struct.pack("<II", len(js), 0x4E4F534A)); f.write(js)
        f.write(struct.pack("<II", len(binary), 0x004E4942)); f.write(binary)
    return total


_DTYPE = {v: k for k, v in _COMPONENT.items()}
_WIDTH = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4}


def read_glb(path) -> tuple[dict[str, np.ndarray], np.ndarray, tuple[str, ...], dict | None]:
    """The reverse of write_glb (one mesh, one primitive): attributes, indices, the normalized attribute names and
    the mesh's extras."""
    data = open(path, "rb").read()
    jlen, = struct.unpack_from("<I", data, 12)
    gltf = json.loads(data[20:20 + jlen])
    off = 20 + jlen
    blen, = struct.unpack_from("<I", data, off)
    binary = data[off + 8:off + 8 + blen]

    def accessor(i):
        a = gltf["accessors"][i]
        v = gltf["bufferViews"][a["bufferView"]]
        k = _WIDTH[a["type"]]
        arr = np.frombuffer(binary, _DTYPE[a["componentType"]], a["count"] * k, v.get("byteOffset", 0) + a.get("byteOffset", 0))
        return (arr.reshape(a["count"], k) if k > 1 else arr).copy(), a.get("normalized", False)

    mesh = gltf["meshes"][0]
    prim = mesh["primitives"][0]
    attrs, normalized = {}, []
    for name, i in prim["attributes"].items():
        attrs[name], norm = accessor(i)
        if norm:
            normalized.append(name)
    indices, _ = accessor(prim["indices"])
    return attrs, indices, tuple(normalized), mesh.get("extras")
