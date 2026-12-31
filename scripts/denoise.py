"""Cycles multilayer EXR -> Intel OIDN -> scene-linear EXR and AgX PNG.

Tested on Linux, CPython 3.12, Blender 4.3.2. From PyPI:
  python -m pip install pyoidn==2.5.1.0 OpenEXR==3.5.5 numpy==2.3.5 cffi==2.1.1
  python denoise.py render.exr clean.exr final.png --exposure 0

PyOIDN (https://pypi.org/project/pyoidn/2.5.1.0/) bundles Intel Open Image
Denoise 2.5.1 (https://www.openimagedenoise.org/). OpenEXR Python bindings
(https://pypi.org/project/OpenEXR/3.5.5/) read/write linear, float channels.
Blender's own OCIO configuration supplies AgX and its contrast look.

In Cycles, enable View Layer > Passes > Data > Denoising Data, turn off
render-time denoising, then save an OpenEXR Multilayer file (RGBA, float32,
ZIP). All three inputs must come from the same view layer. Uses OIDN's RT
filter with HDR color and noisy albedo/normal guide handling. No display
transform is baked into the EXR. Alpha is copied from the Combined pass.
"""
import argparse
import os
from pathlib import Path
import subprocess
import sys


def write_png():
    import bpy
    src, dst, look, exposure, bits, color_mode = sys.argv[sys.argv.index('--') + 1:]
    scene = bpy.context.scene
    scene.display_settings.display_device = 'sRGB'
    view = scene.view_settings
    view.view_transform = 'AgX'
    view.look = look
    view.exposure = float(exposure)
    view.gamma = 1.0
    fmt = scene.render.image_settings
    fmt.file_format = 'PNG'
    fmt.color_mode = color_mode
    fmt.color_depth = bits
    fmt.compression = 20
    image = bpy.data.images.load(src, check_existing=False)
    print('Input', list(image.size), image.colorspace_settings.name,
          'Output', view.view_transform, view.look, 'EV', view.exposure, bits, 'bit')
    image.save_render(filepath=dst, scene=scene)


def denoise(src, dst, layer, quality):
    sys.path.insert(0, str(Path(__file__).resolve().parent / 'local'))
    import numpy as np
    import OpenEXR
    import pyoidn

    with OpenEXR.File(str(src), separate_channels=True) as f:
        channels = f.channels()
        layers = [k[:-len('.Combined.R')] for k in channels if k.endswith('.Combined.R')]
        if layer is None and len(layers) == 1:
            layer = layers[0]
        if layer not in layers:
            raise ValueError(f'Select one view layer with --layer. Found {layers}')
        def read(pass_name, suffix):
            names = [f'{layer}.{pass_name}.{c}' for c in suffix]
            arr = np.stack([channels[n].pixels for n in names], axis=-1, dtype=np.float32)
            if not np.isfinite(arr).all():
                raise ValueError(f'Non-finite values in {pass_name}')
            return arr
        rgb = read('Combined', 'RGB')
        albedo = read('Denoising Albedo', 'RGB')
        normal = read('Denoising Normal', 'XYZ')
        alpha = channels.get(f'{layer}.Combined.A')
        alpha = None if alpha is None else alpha.pixels.astype(np.float32, copy=True)
        del channels
    np.clip(albedo, 0, 1, out=albedo)
    np.clip(normal, -1, 1, out=normal)
    print(f'OIDN 2.5.1, {quality}, HDR RT with albedo and normal, {layer} {rgb.shape}', flush=True)
    out = pyoidn.denoise(rgb, albedo=albedo, normal=normal,
                         hdr=True, clean_aux=False, quality=quality)
    if not np.isfinite(out).all():
        raise ValueError('Non-finite denoised output')
    print('RGB mean before / after', float(rgb.mean()), float(out.mean()),
          'mean absolute difference', float(np.abs(out-rgb).mean()), flush=True)
    result = {c: np.ascontiguousarray(out[..., i]) for i, c in enumerate('RGB')}
    if alpha is not None:
        result['A'] = alpha
    with OpenEXR.File({'compression': OpenEXR.ZIP_COMPRESSION}, result) as f:
        f.write(str(dst))
    return 'RGBA' if alpha is not None and np.any(alpha < 1) else 'RGB'


def main():
    parser = argparse.ArgumentParser(description='Denoise a Cycles multilayer EXR, then apply Blender AgX to the PNG.')
    parser.add_argument('input', type=Path)
    parser.add_argument('clean_exr', type=Path)
    parser.add_argument('png', type=Path)
    parser.add_argument('--layer')
    parser.add_argument('--look', default='AgX - Medium High Contrast')
    parser.add_argument('--exposure', default=0., type=float)
    parser.add_argument('--bits', default='16', choices=['8', '16'])
    parser.add_argument('--quality', default='high', choices=['high', 'balanced', 'fast'])
    parser.add_argument('--blender', default=os.environ.get('BLENDER_BIN', 'blender'))
    args = parser.parse_args()
    src, dst, png = [p.resolve() for p in (args.input, args.clean_exr, args.png)]
    if len({src, dst, png}) < 3:
        parser.error('Use different paths for input EXR, clean EXR and PNG.')
    for path in (dst, png):
        path.parent.mkdir(parents=True, exist_ok=True)
    mode = denoise(src, dst, args.layer, args.quality)
    subprocess.run([args.blender, '--background', '--factory-startup',
                    '--python-exit-code', '1', '--python', str(Path(__file__).resolve()),
                    '--', str(dst), str(png), args.look, str(args.exposure),
                    args.bits, mode], check=True)
    if not png.exists():
        raise FileNotFoundError(png)
    print(f'Wrote {dst} and {png}')


if __name__ == '__main__':
    if 'bpy' in sys.modules and '--' in sys.argv:
        write_png()
    else:
        main()
