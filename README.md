# TDM Repair Quest

An offline, browser-based repair game for TDM (Technology Devices Maintenance, 15.1202.00) high school CTE.

## Run it
Open `index.html` in any modern browser. No server or install is needed. All images are embedded in the file.

## How it plays
You are a technician in a repair shop you can walk around in 3D: service desk, three benches, parts room, break room and the training plan on the wall. Jobs come in at the service desk (the training job, where the lead tech talks you through it) and from customers on the town map (solo jobs). Carry the tower to a bench, do the work, then hand it back to the customer. Everything can also be reached from the Go to list, and Simple view (or a device without WebGL) drops the 3D and keeps the same buttons. three.js (MIT) is bundled inline, so there are still no network requests. On the bench you pick a tool from the tray (Look, Hands, drivers, ESD-safe vacuum, “Do not use” tag, cable cover, and some wrong-for-the-job tools) and use it on the object itself: carry the cup to the break-room shelf, pull the plug, clip the strap to wrist and mat, back out each panel screw with the driver that fits, tag out a frayed strip, then slide the panel off. Mistakes play out as they would at a real bench, and the shop lead stops any attempt to open a powered case. Every action works by click, by keyboard (tool button, then object) or by dragging a tool onto an object. Teacher presets, evidence logging and files work as before; the evidence evaluator reads the bench actions.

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
