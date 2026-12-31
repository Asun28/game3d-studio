"""Check only the two pinned, local GNM v4 NumPy specimens."""
import hashlib
import json
from pathlib import Path, PurePosixPath, PureWindowsPath
import sys
import tempfile
import time
import zipfile

MODELS = {
    "head": (53_838_789, "89bfb586614cf9baf7afbbe552877d6e96ea9d1877117fb8d01ebca0b0a2fc44"),
    "body": (78_725_750, "262c7a3ff1a3b28926b3b251324a58c465eace7a8d1950c9da28f41db3556353"),
}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def verify_copy(source, dest, expected):
    size, digest = expected
    require(source.is_file(), f"missing local file: {source.name}")
    with source.open("rb") as stream:
        data = stream.read(size + 1)
    require(len(data) == size and hashlib.sha256(data).hexdigest() == digest,
            f"{source.name}: size or SHA-256 mismatch")
    dest.write_bytes(data)
    with zipfile.ZipFile(dest) as archive:
        entries = archive.infolist()
        require(0 < len(entries) < 100 and sum(i.file_size for i in entries) < 500_000_000,
                "unexpected archive size or member count")
        require(len(set(archive.namelist())) == len(entries), "duplicate archive member")
        for item in entries:
            path = PurePosixPath(item.filename)
            require(not PureWindowsPath(item.filename).anchor and "\\" not in item.filename
                    and ".." not in path.parts and path.suffix == ".npy", "invalid NPZ entry")


def exercise(name, path):
    import numpy as np
    from gnm.shape import gnm_numpy

    with np.load(path, allow_pickle=False) as arrays:
        for key in arrays.files:
            require(not arrays[key].dtype.hasobject, f"{name}: object array in {key}")
    start = time.monotonic()
    model = gnm_numpy.GNM.from_custom_file(str(path))
    identity = np.zeros(model.identity_dim, np.float32)
    expression = np.zeros(model.expression_dim, np.float32)
    rotation = np.zeros((model.num_joints, 3), np.float32)
    translation = np.zeros(3, np.float32)

    def sample():
        mesh = model(identity, expression, rotation, translation)
        require(mesh.shape == (model.num_vertices, 3) and np.isfinite(mesh).all(),
                f"{name}: vertex dimensions or coordinates invalid")
        return mesh.copy()

    base = sample()
    require(np.array_equal(base, sample()), f"{name}: nondeterministic neutral pose")
    faces = np.asarray(model.triangles)
    require(faces.ndim == 2 and faces.shape[1] == 3 and len(faces)
            and np.issubdtype(faces.dtype, np.integer) and faces.min() >= 0 and faces.max() < len(base),
            f"{name}: invalid mesh topology")
    deltas = {}
    for label, array, index, amount in (
        ("identity", identity, 0, .5), ("expression", expression, 0, .4), ("pose", rotation, (1, 0), .1),
    ):
        array[index] = amount
        delta = float(np.max(np.abs(sample() - base)))
        require(np.isfinite(delta) and delta > 1e-6, f"{name}: {label} did not deform the mesh")
        deltas[label + "_delta_max"] = delta
        array[index] = 0
    translation[:] = [.10, -.02, .03]
    require(np.allclose(sample() - base, translation, atol=2e-5), f"{name}: translation mismatch")
    return dict(model=name, vertices=int(model.num_vertices), triangles=len(faces), **deltas,
                joints=int(model.num_joints), duration_s=round(time.monotonic() - start, 2),
                checks="hash,nonpickle,finite,index,determinism,identity,expression,pose,translation")


def main():
    require(len(sys.argv) == 2, "expected LOCAL_MODEL_DIRECTORY")
    root = Path(sys.argv[1])
    with tempfile.TemporaryDirectory() as tmp:
        paths = {name: Path(tmp) / f"gnm_{name}.npz" for name in MODELS}
        for name, path in paths.items():
            verify_copy(root / path.name, path, MODELS[name])
        results = [exercise(name, path) for name, path in paths.items()]
    for result in results:
        print(json.dumps(result, allow_nan=False))


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        raise SystemExit(f"FAIL gnm_probe: {exc}") from exc
