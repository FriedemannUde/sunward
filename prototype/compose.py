import numpy as np
from PIL import Image, ImageEnhance
o = '../out/'
dark = np.asarray(Image.open(o+'dark_raw.png')).astype(float)/255
rel = np.asarray(Image.open(o+'relief_raw.png').convert('L')).astype(float)/255
# hillshade as light modulation on the dark base: lift ridges, deepen shadows
shade = (rel - rel.mean()) * 0.55
base = np.clip(dark * 1.15 + shade[..., None] * np.array([0.55, 0.62, 0.70]) + np.array([0.02, 0.03, 0.04]), 0, 1)
Image.fromarray((base*255).astype('uint8')).save(o+'karte.jpg', quality=86)
sat = Image.open(o+'sat_raw.png')
sat = ImageEnhance.Brightness(sat).enhance(0.78); sat = ImageEnhance.Color(sat).enhance(0.9)
sat.save(o+'satellit.jpg', quality=84)
topo = Image.open(o+'topo_raw.png'); topo.save(o+'gelaende.jpg', quality=86)
for n in ['karte','satellit','gelaende']:
    Image.open(o+n+'.jpg').resize((910, 563)).save(o+n+'_preview.jpg', quality=80)
