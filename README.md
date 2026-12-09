# TDM Repair Quest

An offline, browser-based repair game for TDM (Technology Devices Maintenance, 15.1202.00) high school CTE.

## Run it
Open `index.html` in any modern browser. No server or install is needed. All images are embedded in the file.

## Layout
- `index.html`: the whole game (HTML, CSS, JS, embedded WebP images).
- `assets/`: source WebP images and `CREDITS.json` (openly licensed photos with attribution).
- `previews/`: screenshots.
- `tools/blender/scene.py`: Blender (bpy 4.x/5.x) scene for the 3D-rendered workbench, in progress. Run with
  `python scene.py -- preview <layer,layer,...> <samples>` using a Python that has `bpy` (`pip install bpy`).
- `tools/blender/tex.py`: generates the procedural textures the scene uses (Pillow, numpy). Writes to `/tmp/b3d/tex/`.
- `tools/photos/`: scripts from the earlier photo version (Commons search, background removal, asset build).

## Data and privacy
Use fictional student data only. Save files are plain JSON on the teacher's machine.
