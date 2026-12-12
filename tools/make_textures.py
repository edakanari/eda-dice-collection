"""Deterministic original PBR maps. Run with Python, NumPy and Pillow."""
from pathlib import Path
import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'textures'
OUT.mkdir(exist_ok=True)
rng = np.random.default_rng(19790522)
n = 512
y, x = np.mgrid[0:n, 0:n] / n
noise = rng.normal(0, 1, (n, n))
height = noise * .004 + .0018 * np.sin(x * 1770 + y * 31)
dy, dx = np.gradient(height)
normal = np.stack([-dx * 8, -dy * 8, np.ones_like(x)], -1)
normal /= np.linalg.norm(normal, axis=-1, keepdims=True)
Image.fromarray(np.uint8(np.clip(normal * .5 + .5, 0, 1) * 255)).save(OUT/'metal-normal.png')
# R = ambient occlusion, G = roughness, B = metallic (glTF ORM convention).
orm = np.stack([np.ones_like(x), np.clip(.235 + noise*.012, .18, .3), np.ones_like(x)], -1)
Image.fromarray(np.uint8(orm*255)).save(OUT/'scales-orm.png')
gold = orm.copy(); gold[:,:,1] = np.clip(.205+noise*.009, .17,.25)
Image.fromarray(np.uint8(gold*255)).save(OUT/'rose-gold-orm.png')
phase = np.clip(x*.75 + .1*np.sin(y*4),0,1)[...,None]
colour = (1-phase)*np.array([19,71,145]) + phase*np.array([107,31,153])
Image.fromarray(np.uint8(colour)).save(OUT/'scales-colour.png')
print('Four original 512 × 512 maps generated.')
