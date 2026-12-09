# TDM Repair Quest

An offline, browser-based repair game for TDM (Technology Devices Maintenance, 15.1202.00) high school CTE.

## Run it
Open `index.html` in any modern browser. No server or install is needed. All images are embedded in the file.

## Layout
- `index.html`: the whole game (HTML, CSS, JS, embedded WebP images).
- `assets/render/`: the Blender render layers used by the game.
- `assets/`: source WebP images and `CREDITS.json` (openly licensed photos with attribution).
- `previews/`: screenshots.
- `tools/blender/scene.py`: Blender (bpy 5.x) model of the workbench. One camera and one light rig; every changeable object is its own collection.
  - Preview: `python scene.py -- preview <collection,collection,...> 1600 48`
  - All game layers: `python scene.py -- layers 48` (writes PNGs and `meta.json` hit boxes to `/tmp/b3d/layers/`; add a comma list to render only some)
- `tools/blender/integrate.py`: crops the layers to WebP, writes `assets/render/`, and embeds them, the hit boxes and `scene3d.js` into `index.html`.
- `tools/blender/scene3d.js`: the in-game scene module that stacks the render layers.
- `tools/test-playthrough.js`: headless Chrome playthrough (playwright-core): `node test-playthrough.js /path/to/index.html`.
- `tools/blender/tex.py` and `tex2.py`: generate the textures the scene uses (Pillow, numpy). Run both before the scene. They write to `/tmp/b3d/tex/`.
- `tools/photos/`: scripts from the earlier photo version (Commons search, background removal, asset build).

## Data and privacy
Use fictional student data only. Save files are plain JSON on the teacher's machine.
