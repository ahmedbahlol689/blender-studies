# Blender studies

Python experiments in procedural modeling, scene lighting and animation for short educational videos.

- build_octopus.py and animate_octopus.py explore octopus modeling and motion.
- camel_video.py builds and renders a camel sequence.
- rhino_still.py renders a still scene.

Use Blender's Python runtime and a new, empty project. These scripts can clear the scene and write rendered files. Check the output paths before running. Optional voice recordings and generated frames are excluded.


## Larger scenes

Run each script from its own empty working directory. Both reset the scene, save a Blender file and render previews.

- `blender --background --factory-startup --python reef_studio.py` builds a reef environment and octopus.
- `blender --background --factory-startup --python apple_market.py` builds an animated market scene.
