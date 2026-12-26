import math
import os
import bmesh
import bpy

BASE_DIR = os.path.join(os.path.expanduser("~"), "Desktop", "octopus_test")
VOICE_PATH = os.path.join(BASE_DIR, "voice.mp3")

scene = bpy.context.scene

# تنظيف المشهد
for obj in list(bpy.data.objects):
  bpy.data.objects.remove(obj, do_unlink=True)
for mesh in list(bpy.data.meshes):
  bpy.data.meshes.remove(mesh, do_unlink=True)

FPS = 24
DURATION_SEC = 33
TOTAL_FRAMES = FPS * DURATION_SEC

scene.frame_start = 1
scene.frame_end = TOTAL_FRAMES
scene.render.fps = FPS
scene.render.engine = 'CYCLES'
scene.cycles.samples = 32  # للتجربة السريعة؛ ارفعها لـ 64-128 للنهائي
scene.render.resolution_x = 1080
scene.render.resolution_y = 1920
scene.render.resolution_percentage = 50  # 50% لاختبار الحركة بسرعة

# خلفية أعماق المحيط
world = bpy.data.worlds.get("OceanWorld") or bpy.data.worlds.new("OceanWorld")
scene.world = world
world.use_nodes = True
nodes = world.node_tree.nodes
links = world.node_tree.links
nodes.clear()
out_node = nodes.new("ShaderNodeOutputWorld")
bg_node = nodes.new("ShaderNodeBackground")
bg_node.inputs["Color"].default_value = (0.005, 0.020, 0.056, 1.0)
bg_node.inputs["Strength"].default_value = 0.72
links.new(bg_node.outputs["Background"], out_node.inputs["Surface"])

# خامة الأخطبوط
mat = bpy.data.materials.get("OctopusMat") or bpy.data.materials.new(
    "OctopusMat"
)
mat.use_nodes = True
m_nodes = mat.node_tree.nodes
m_links = mat.node_tree.links
m_nodes.clear()
m_out = m_nodes.new("ShaderNodeOutputMaterial")
bsdf = m_nodes.new("ShaderNodeBsdfPrincipled")
tex_coord = m_nodes.new("ShaderNodeTexCoord")
noise_skin = m_nodes.new("ShaderNodeTexNoise")
noise_skin.inputs["Scale"].default_value = 18.0
noise_skin.inputs["Detail"].default_value = 10.0
noise_skin.inputs["Roughness"].default_value = 0.68
ramp = m_nodes.new("ShaderNodeValToRGB")
ramp.color_ramp.elements[0].position = 0.25
ramp.color_ramp.elements[0].color = (0.10, 0.026, 0.017, 1.0)
ramp.color_ramp.elements[1].position = 0.82
ramp.color_ramp.elements[1].color = (0.34, 0.090, 0.045, 1.0)
bump = m_nodes.new("ShaderNodeBump")
bump.inputs["Strength"].default_value = 0.22
bump.inputs["Distance"].default_value = 0.02
bsdf.inputs["Roughness"].default_value = 0.56
if "Specular IOR Level" in bsdf.inputs:
  bsdf.inputs["Specular IOR Level"].default_value = 0.28
if "Subsurface Weight" in bsdf.inputs:
  bsdf.inputs["Subsurface Weight"].default_value = 0.16
m_links.new(tex_coord.outputs["Object"], noise_skin.inputs["Vector"])
m_links.new(noise_skin.outputs["Fac"], ramp.inputs["Fac"])
m_links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
m_links.new(noise_skin.outputs["Fac"], bump.inputs["Height"])
m_links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
m_links.new(bsdf.outputs["BSDF"], m_out.inputs["Surface"])

# خامة العيون
eye_mat = bpy.data.materials.get("EyeMat") or bpy.data.materials.new("EyeMat")
eye_mat.use_nodes = True
eye_bsdf = eye_mat.node_tree.nodes.get("Principled BSDF")
if eye_bsdf:
  eye_bsdf.inputs["Base Color"].default_value = (0.012, 0.012, 0.016, 1.0)
  eye_bsdf.inputs["Roughness"].default_value = 0.08

# Root Empty لتحريك الأخطبوط ككتلة واحدة
hero_root = bpy.data.objects.new("HeroRoot", None)
scene.collection.objects.link(hero_root)

# الجسم (Mantle)
bm = bmesh.new()
bmesh.ops.create_uvsphere(bm, u_segments=72, v_segments=48, radius=1.0)
for v in bm.verts:
  z = v.co.z
  taper = 1.0 - 0.24 * math.exp(-((z + 0.72) ** 2) / 0.18)
  top_bulge = 1.0 + 0.14 * math.exp(-((z - 0.45) ** 2) / 0.25)
  base_flare = 1.0 + 0.12 * math.exp(-((z + 0.92) ** 2) / 0.06)
  v.co.x *= 0.78 * taper * top_bulge * base_flare
  v.co.y *= 0.76 * taper * top_bulge * base_flare
  v.co.z = z * 1.48 + 1.55
for f in bm.faces:
  f.smooth = True
mantle_mesh = bpy.data.meshes.new("MantleMesh")
bm.to_mesh(mantle_mesh)
bm.free()
mantle = bpy.data.objects.new("Mantle", mantle_mesh)
scene.collection.objects.link(mantle)
mantle.parent = hero_root
mantle.data.materials.append(mat)

# العيون + الجفون
for side in (-1.0, 1.0):
  bm_e = bmesh.new()
  bmesh.ops.create_uvsphere(bm_e, u_segments=28, v_segments=20, radius=0.17)
  bmesh.ops.scale(bm_e, vec=(0.82, 1.0, 0.68), verts=bm_e.verts)
  bmesh.ops.translate(bm_e, vec=(side * 0.65, -0.34, 0.60), verts=bm_e.verts)
  for f in bm_e.faces:
    f.smooth = True
  eye_mesh = bpy.data.meshes.new(f"EyeMesh_{side}")
  bm_e.to_mesh(eye_mesh)
  bm_e.free()
  eye_obj = bpy.data.objects.new(f"Eye_{side}", eye_mesh)
  scene.collection.objects.link(eye_obj)
  eye_obj.parent = hero_root
  eye_obj.data.materials.append(eye_mat)

  bm_lid = bmesh.new()
  bmesh.ops.create_uvsphere(bm_lid, u_segments=28, v_segments=20, radius=0.205)
  for v in bm_lid.verts:
    if v.co.y < -0.05 and -0.08 < v.co.z < 0.09:
      v.co.y += 0.06
  bmesh.ops.scale(bm_lid, vec=(0.88, 1.06, 0.76), verts=bm_lid.verts)
  bmesh.ops.translate(bm_lid, vec=(side * 0.65, -0.30, 0.62), verts=bm_lid.verts)
  for f in bm_lid.faces:
    f.smooth = True
  lid_mesh = bpy.data.meshes.new(f"LidMesh_{side}")
  bm_lid.to_mesh(lid_mesh)
  bm_lid.free()
  lid_obj = bpy.data.objects.new(f"Lid_{side}", lid_mesh)
  scene.collection.objects.link(lid_obj)
  lid_obj.parent = hero_root
  lid_obj.data.materials.append(mat)

# 8 أذرع
arm_count = 8
rings = 44
segs = 18
arms = []

for i in range(arm_count):
  angle = (2.0 * math.pi * i) / arm_count
  dir_x, dir_y = math.cos(angle), math.sin(angle)
  perp_x, perp_y = -dir_y, dir_x
  bm_arm = bmesh.new()
  ring_verts = []
  for r in range(rings):
    t = r / (rings - 1)
    reach = 0.12 + 1.88 * math.sin(t * math.pi * 0.62)
    curl = 0.72 * (t**1.8) * math.sin(i * 1.15 + t * 3.4)
    z_pos = 0.22 - 1.15 * (t**0.78) + 0.42 * math.sin(t * math.pi * 1.45)
    cx, cy = dir_x * reach + perp_x * curl, dir_y * reach + perp_y * curl
    radius = 0.23 * ((1.0 - t) ** 1.05) + 0.045
    if r >= rings - 3:
      radius *= max(0.25, (rings - 1 - r) / 2.0)
    row = []
    for s in range(segs):
      theta = (2.0 * math.pi * s) / segs
      sucker_bump = (
          0.038 * (1.0 - t * 0.55)
          if (5 < r < rings - 5 and r % 3 == 0 and math.sin(theta) < -0.55)
          else 0.0
      )
      rad_s = radius + sucker_bump
      vx = cx + (dir_x * math.cos(theta) * 0.75 + perp_x * math.sin(theta)) * rad_s
      vy = cy + (dir_y * math.cos(theta) * 0.75 + perp_y * math.sin(theta)) * rad_s
      vz = z_pos + math.cos(theta) * rad_s
      row.append(bm_arm.verts.new((vx, vy, vz)))
    ring_verts.append(row)
  for r in range(rings - 1):
    for s in range(segs):
      s_next = (s + 1) % segs
      bm_arm.faces.new((
          ring_verts[r][s],
          ring_verts[r][s_next],
          ring_verts[r + 1][s_next],
          ring_verts[r + 1][s],
      ))
  bm_arm.faces.new(ring_verts[-1])
  for f in bm_arm.faces:
    f.smooth = True
  arm_mesh = bpy.data.meshes.new(f"ArmMesh_{i}")
  bm_arm.to_mesh(arm_mesh)
  bm_arm.free()
  arm_obj = bpy.data.objects.new(f"Arm_{i}", arm_mesh)
  scene.collection.objects.link(arm_obj)
  arm_obj.parent = hero_root
  arm_obj.data.materials.append(mat)
  arms.append((i, arm_obj))

# إضاءة
key_data = bpy.data.lights.new("KeyLight", type='AREA')
key_data.shape, key_data.size, key_data.energy = 'DISK', 4.8, 1050
key_data.color = (0.42, 0.78, 1.0)
key_obj = bpy.data.objects.new("KeyLight", key_data)
scene.collection.objects.link(key_obj)
key_obj.location = (1.4, -3.6, 6.2)
key_obj.rotation_euler = (math.radians(32), 0, math.radians(-18))

rim_data = bpy.data.lights.new("RimLight", type='AREA')
rim_data.shape, rim_data.size, rim_data.energy = 'RECTANGLE', 3.0, 520
rim_data.color = (0.15, 0.85, 0.95)
rim_obj = bpy.data.objects.new("RimLight", rim_data)
scene.collection.objects.link(rim_obj)
rim_obj.location = (-2.8, 2.5, 2.4)
rim_obj.rotation_euler = (math.radians(115), 0, math.radians(35))

# كاميرا + هدف تتبع لضمان بقاء الأخطبوط داخل الكادر
cam_data = bpy.data.cameras.new("Camera")
cam_obj = bpy.data.objects.new("Camera", cam_data)
scene.collection.objects.link(cam_obj)
scene.camera = cam_obj

aim_target = bpy.data.objects.new("CameraAim", None)
scene.collection.objects.link(aim_target)
aim_target.parent = hero_root
aim_target.location = (0.0, 0.0, 0.75)

track_con = cam_obj.constraints.new(type='TRACK_TO')
track_con.target = aim_target
track_con.track_axis = 'TRACK_NEGATIVE_Z'
track_con.up_axis = 'UP_Y'

# تحريك التنفّس والأذرع (كل 4 فريمات لسرعة التنفيذ)
for f in range(1, TOTAL_FRAMES + 1, 4):
  t = f / FPS
  pulse = 1.0 + 0.035 * math.sin(t * 2.4)
  mantle.scale = (pulse, pulse, 1.0 + 0.045 * math.sin(t * 2.4))
  mantle.keyframe_insert(data_path="scale", frame=f)

  hero_root.location = (0.0, 0.0, 0.14 * math.sin(t * 1.1))
  hero_root.keyframe_insert(data_path="location", frame=f)

  for i, arm_obj in arms:
    arm_obj.rotation_euler = (
        0.05 * math.sin(t * 1.7 + i * 0.8),
        0.05 * math.cos(t * 1.5 + i * 0.8),
        0.03 * math.sin(t * 1.2 + i),
    )
    arm_obj.keyframe_insert(data_path="rotation_euler", frame=f)

# حركة الكاميرا عبر اللقطات الرئيسية (توجيه تلقائي عبر Track To)
shots = [
    (1, (0.0, -9.8, 1.05)),
    (108, (3.2, -9.0, 1.45)),
    (230, (0.0, -7.8, 1.25)),
    (360, (-3.0, -8.8, 2.65)),
    (520, (0.0, -10.8, 1.15)),
    (680, (2.4, -8.2, 0.65)),
    (TOTAL_FRAMES, (0.0, -9.6, 1.1)),
]
for frame, loc in shots:
  cam_obj.location = loc
  cam_obj.keyframe_insert(data_path="location", frame=frame)

# إضافة الصوت للـ Video Sequencer لو موجود (متوافق مع Blender 5.x + أمان)
if os.path.exists(VOICE_PATH):
  try:
    if not scene.sequence_editor:
      scene.sequence_editor_create()
    se = scene.sequence_editor
    strips = getattr(se, "strips", None) or getattr(se, "sequences", None)
    if strips is not None and hasattr(strips, "new_sound"):
      if not any(s.name == "VoiceOver" for s in strips):
        strips.new_sound(
            "VoiceOver", filepath=VOICE_PATH, channel=1, frame_start=1
        )
    else:
      print("Warning: Sound strip API not found in this Blender build; skipping.")
  except Exception as exc:
    print(f"Warning: Could not attach voice.mp3 ({exc}); continuing.")

# حفظ ملف Blender للتحكم اليدوي أو الرندر
os.makedirs(BASE_DIR, exist_ok=True)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(BASE_DIR, "octopus_anim.blend"))

# رندر 3 فريمات اختبارية سريعة (بداية / منتصف / نهاية)
test_frames = [1, 230, 680]
for tf in test_frames:
  scene.frame_set(tf)
  scene.render.filepath = os.path.join(BASE_DIR, f"shot_{tf}.png")
  bpy.ops.render.render(write_still=True)