import bpy, bmesh, math, sys, json, random
from mathutils import Vector, Matrix
T = '/tmp/b3d/tex/'
random.seed(4)
bpy.ops.wm.read_factory_settings(use_empty=True)
S = bpy.context.scene
COLS = {}

def col(name):
    if name not in COLS:
        c = bpy.data.collections.new(name); S.collection.children.link(c); COLS[name] = c
    return COLS[name]

CUR = ['base']
def link(o):
    for c in o.users_collection: c.objects.unlink(o)
    col(CUR[0]).objects.link(o); return o

# ---------------- materials ----------------
def nodes(m):
    m.use_nodes = True; return m.node_tree.nodes, m.node_tree.links

def mat(name, color, rough=.5, metal=0., spec=.5, bump=0., bscale=200., coat=0., alpha=1., trans=0., emit=None, aniso=0.):
    m = bpy.data.materials.new(name); N, L = nodes(m); p = N['Principled BSDF']
    p.inputs['Base Color'].default_value = (*color, 1); p.inputs['Roughness'].default_value = rough
    p.inputs['Metallic'].default_value = metal
    if 'Coat Weight' in p.inputs: p.inputs['Coat Weight'].default_value = coat
    if alpha < 1: p.inputs['Alpha'].default_value = alpha
    if trans: p.inputs['Transmission Weight'].default_value = trans
    if aniso: p.inputs['Anisotropic'].default_value = aniso
    if emit: p.inputs['Emission Color'].default_value = (*emit, 1); p.inputs['Emission Strength'].default_value = 2
    if bump:
        nz = N.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = bscale; nz.inputs['Detail'].default_value = 8
        b = N.new('ShaderNodeBump'); b.inputs['Strength'].default_value = bump; b.inputs['Distance'].default_value = .002
        L.new(nz.outputs['Fac'], b.inputs['Height']); L.new(b.outputs['Normal'], p.inputs['Normal'])
        # subtle color variation
        mr = N.new('ShaderNodeMix'); mr.data_type = 'RGBA'; mr.inputs['Factor'].default_value = .08
        mr.inputs[6].default_value = (*color, 1); mr.inputs[7].default_value = (color[0]*.7, color[1]*.7, color[2]*.7, 1)
        nz2 = N.new('ShaderNodeTexNoise'); nz2.inputs['Scale'].default_value = bscale/20
        L.new(nz2.outputs['Fac'], mr.inputs['Factor']); L.new(mr.outputs[2], p.inputs['Base Color'])
    return m

def imgmat(name, path, rough=.5, metal=0., alpha=False, ext='CLIP', bump=0, mix_color=None):
    m = bpy.data.materials.new(name); N, L = nodes(m); p = N['Principled BSDF']
    t = N.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(path); t.extension = ext
    L.new(t.outputs['Color'], p.inputs['Base Color']); p.inputs['Roughness'].default_value = rough; p.inputs['Metallic'].default_value = metal
    if alpha: L.new(t.outputs['Alpha'], p.inputs['Alpha'])
    if bump:
        b = N.new('ShaderNodeBump'); b.inputs['Strength'].default_value = bump
        L.new(t.outputs['Color'], b.inputs['Height']); L.new(b.outputs['Normal'], p.inputs['Normal'])
    return m

def setmat(o, m):
    o.data.materials.clear(); o.data.materials.append(m); return o

def smooth(o, ang=35):
    for p in o.data.polygons: p.use_smooth = True
    try:
        mod = o.modifiers.new('ss', 'SMOOTH_BY_ANGLE')
    except Exception:
        pass
    return o

# ---------------- primitives ----------------
def box(name, size, loc, m, bev=.002, rot=(0, 0, 0), seg=2):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc, rotation=rot)
    o = bpy.context.object; o.name = name; o.scale = size
    bpy.ops.object.transform_apply(scale=True)
    if bev:
        b = o.modifiers.new('b', 'BEVEL'); b.width = bev; b.segments = seg; b.limit_method = 'ANGLE'
        for p in o.data.polygons: p.use_smooth = True
        o.data.shade_smooth() if hasattr(o.data, 'shade_smooth') else None
        wn = o.modifiers.new('wn', 'WEIGHTED_NORMAL'); wn.keep_sharp = True
    setmat(o, m); return link(o)

def cyl(name, r, h, loc, m, rot=(0, 0, 0), v=48, bev=.001, r2=None):
    if r2 is None:
        bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=h, location=loc, rotation=rot, vertices=v)
    else:
        bpy.ops.mesh.primitive_cone_add(radius1=r, radius2=r2, depth=h, location=loc, rotation=rot, vertices=v)
    o = bpy.context.object; o.name = name
    if bev:
        b = o.modifiers.new('b', 'BEVEL'); b.width = bev; b.segments = 2; b.limit_method = 'ANGLE'
    for p in o.data.polygons: p.use_smooth = True
    wn = o.modifiers.new('wn', 'WEIGHTED_NORMAL'); wn.keep_sharp = True
    setmat(o, m); return link(o)

def plane(name, size, loc, m, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_plane_add(size=1, location=loc, rotation=rot)
    o = bpy.context.object; o.name = name; o.scale = (size[0], size[1], 1); bpy.ops.object.transform_apply(scale=True)
    setmat(o, m); return link(o)

def tube(name, pts, r, m, res=10, handles='AUTO', twist=None):
    cu = bpy.data.curves.new(name, 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = r; cu.bevel_resolution = 4
    cu.resolution_u = res; cu.use_fill_caps = True
    sp = cu.splines.new('BEZIER'); sp.bezier_points.add(len(pts) - 1)
    for bp, p in zip(sp.bezier_points, pts):
        bp.co = p; bp.handle_left_type = bp.handle_right_type = handles
    o = bpy.data.objects.new(name, cu); S.collection.objects.link(o); o.data.materials.append(m)
    return link(o)

def poly_tube(name, pts, r, m):
    cu = bpy.data.curves.new(name, 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = r; cu.bevel_resolution = 3; cu.use_fill_caps = True
    sp = cu.splines.new('POLY'); sp.points.add(len(pts) - 1)
    for p, c in zip(sp.points, pts): p.co = (*c, 1)
    sp.use_smooth = True
    o = bpy.data.objects.new(name, cu); S.collection.objects.link(o); o.data.materials.append(m)
    return link(o)

def boolean(o, cutter, op='DIFFERENCE'):
    md = o.modifiers.new('bool', 'BOOLEAN'); md.object = cutter; md.operation = op; md.solver = 'EXACT'
    bpy.context.view_layer.objects.active = o
    # move bevel after boolean
    o.modifiers.move(len(o.modifiers) - 1, 0)
    bpy.ops.object.modifier_apply(modifier='bool')
    bpy.data.objects.remove(cutter)

def text(name, s, size, loc, m, rot=(0, 0, 0), align='CENTER', extrude=0.0002):
    cu = bpy.data.curves.new(name, 'FONT'); cu.body = s; cu.size = size; cu.align_x = align; cu.align_y = 'CENTER'; cu.extrude = extrude
    try:
        cu.font = bpy.data.fonts.load('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf')
    except Exception: pass
    o = bpy.data.objects.new(name, cu); S.collection.objects.link(o); o.location = loc; o.rotation_euler = rot
    o.data.materials.append(m); return link(o)

def parent_all(objs, parent):
    for o in objs: o.parent = parent

# ---------------- shared materials ----------------
M = {}
M['blackplastic'] = mat('blackplastic', (.018, .018, .02), .45, bump=.15, bscale=900)
M['rubber'] = mat('rubber', (.012, .012, .013), .62, bump=.2, bscale=600)
M['steelblack'] = mat('steelblack', (.02, .021, .024), .38, .6, bump=.05, bscale=1500, coat=.2)
M['steel'] = mat('steel', (.62, .63, .65), .28, 1.)
M['zinc'] = mat('zinc', (.55, .56, .58), .35, 1., bump=.1, bscale=3000)
M['copper'] = mat('copper', (.95, .5, .3), .3, 1.)
M['brass'] = mat('brass', (.85, .7, .35), .3, 1.)
M['white'] = mat('whiteplastic', (.78, .78, .76), .42, bump=.1, bscale=800)
M['red'] = mat('redplastic', (.55, .03, .02), .35)
M['yellowrub'] = mat('yellowrubber', (.75, .48, .02), .55, bump=.25, bscale=500)
M['pcb'] = imgmat('pcb', T + 'pcb.png', .4, bump=.3)
M['fan'] = mat('fanblade', (.03, .03, .035), .5)
M['alu'] = mat('alu', (.7, .71, .72), .32, 1., aniso=.6)
M['cable_yellow'] = mat('cat6', (.8, .62, .05), .45)
M['clearplastic'] = mat('clear', (.9, .9, .9), .05, trans=1., alpha=1.)
M['label_white'] = mat('label', (.85, .85, .83), .6)

# ---------------- base: room, bench, mat, floor ----------------
CUR[0] = 'base'
floorm = bpy.data.materials.new('floor'); N, L = nodes(floorm); p = N['Principled BSDF']
br = N.new('ShaderNodeTexBrick'); br.inputs['Scale'].default_value = 1.0; br.inputs['Mortar Size'].default_value = .004
br.inputs['Color1'].default_value = (.26, .26, .25, 1); br.inputs['Color2'].default_value = (.29, .28, .27, 1); br.inputs['Mortar'].default_value = (.25, .25, .24, 1)
br.offset = 0; br.squash = 1
mp = N.new('ShaderNodeMapping'); tc = N.new('ShaderNodeTexCoord'); L.new(tc.outputs['Object'], mp.inputs['Vector']); mp.inputs['Scale'].default_value = (1.6, 3.2, 1)
L.new(mp.outputs['Vector'], br.inputs['Vector'])
nz = N.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 60; nz.inputs['Detail'].default_value = 10
mx = N.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.inputs['Factor'].default_value = .18
L.new(br.outputs['Color'], mx.inputs[6]); mx.inputs[7].default_value = (.3, .3, .29, 1); L.new(nz.outputs['Fac'], mx.inputs['Factor'])
sc = N.new('ShaderNodeTexNoise'); sc.inputs['Scale'].default_value = 3; sc.inputs['Detail'].default_value = 12; sc.inputs['Roughness'].default_value = .65
scr = N.new('ShaderNodeValToRGB'); scr.color_ramp.elements[0].position = .55; scr.color_ramp.elements[1].position = .75
L.new(sc.outputs['Fac'], scr.inputs['Fac'])
mx2 = N.new('ShaderNodeMix'); mx2.data_type = 'RGBA'; L.new(scr.outputs['Color'], mx2.inputs['Factor']); L.new(mx.outputs[2], mx2.inputs[6]); mx2.inputs[7].default_value = (.17, .17, .16, 1)
L.new(mx2.outputs[2], p.inputs['Base Color']); p.inputs['Roughness'].default_value = .38
bb = N.new('ShaderNodeBump'); bb.inputs['Strength'].default_value = .2; L.new(br.outputs['Fac'], bb.inputs['Height']); L.new(bb.outputs['Normal'], p.inputs['Normal'])
FLOOR = plane('floor', (6, 6), (0, -1.5, -.9), floorm)

benchm = bpy.data.materials.new('benchtop'); N, L = nodes(benchm); p = N['Principled BSDF']
wv = N.new('ShaderNodeTexWave'); wv.inputs['Scale'].default_value = 3; wv.inputs['Distortion'].default_value = 8; wv.inputs['Detail'].default_value = 6
wv.bands_direction = 'X'
cr = N.new('ShaderNodeValToRGB'); cr.color_ramp.elements[0].color = (.17, .1, .05, 1); cr.color_ramp.elements[1].color = (.28, .17, .09, 1)
L.new(wv.outputs['Fac'], cr.inputs['Fac']); L.new(cr.outputs['Color'], p.inputs['Base Color']); p.inputs['Roughness'].default_value = .45
if 'Coat Weight' in p.inputs: p.inputs['Coat Weight'].default_value = .08; p.inputs['Coat Roughness'].default_value = .25
BENCH = box('benchtop', (2.4, 0.9, .04), (0, .45, -.02), benchm, bev=.004)
bt = plane('bench_top_tex', (2.4, .9), (0, .45, .0002), imgmat('benchtex', T + 'bench.jpg', .5, bump=.04, ext='EXTEND'))
box('edgeband', (2.4, .006, .04), (0, .003, -.02), mat('edgeband', (.11, .07, .04), .45), bev=.0015)
box('apron', (2.3, .03, .10), (0, .03, -.09), M['steelblack'], bev=.002)
box('crossbar', (2.2, .04, .04), (0, .1, -.7), M['steelblack'], bev=.002)
for x in (-1.1, 1.1):
    box('leg', (.05, .05, .86), (x, .06, -.47), M['steelblack'])
box('shelf', (2.3, .5, .02), (0, .5, -.75), mat('shelf', (.3, .3, .32), .5), bev=.003)
# back wall + pegboard strip
wall = mat('wall', (.62, .62, .6), .85, bump=.15, bscale=300)
box('wall', (4, .05, 2.2), (0, .93, 1.0), wall, bev=0)
peg = bpy.data.materials.new('peg'); N, L = nodes(peg); p = N['Principled BSDF']
tc = N.new('ShaderNodeTexCoord'); mp = N.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (40, 40, 40)
L.new(tc.outputs['Object'], mp.inputs['Vector']); vo = N.new('ShaderNodeTexVoronoi'); vo.feature = 'F1'; vo.inputs['Scale'].default_value = 1
vo.voronoi_dimensions = '2D'; vo.distance = 'CHEBYCHEV'
L.new(mp.outputs['Vector'], vo.inputs['Vector'])
gr = N.new('ShaderNodeMath'); gr.operation = 'GREATER_THAN'; gr.inputs[1].default_value = .12
L.new(vo.outputs['Distance'], gr.inputs[0])
mx = N.new('ShaderNodeMix'); mx.data_type = 'RGBA'; L.new(gr.outputs[0], mx.inputs['Factor'])
mx.inputs[6].default_value = (.05, .05, .05, 1); mx.inputs[7].default_value = (.5, .44, .34, 1); L.new(mx.outputs[2], p.inputs['Base Color'])
p.inputs['Roughness'].default_value = .8

# ESD mat
esd = bpy.data.materials.new('esdmat'); N, L = nodes(esd); p = N['Principled BSDF']
nz = N.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 900; nz.inputs['Detail'].default_value = 4
b = N.new('ShaderNodeBump'); b.inputs['Strength'].default_value = .25; L.new(nz.outputs['Fac'], b.inputs['Height']); L.new(b.outputs['Normal'], p.inputs['Normal'])
nz2 = N.new('ShaderNodeTexNoise'); nz2.inputs['Scale'].default_value = 6
mx = N.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.inputs[6].default_value = (.045, .1, .16, 1); mx.inputs[7].default_value = (.035, .085, .14, 1)
L.new(nz2.outputs['Fac'], mx.inputs['Factor']); L.new(mx.outputs[2], p.inputs['Base Color']); p.inputs['Roughness'].default_value = .72
MAT = box('esdmat', (1.36, .66, .003), (0, .42, .0015), esd, bev=.0015)
mt = imgmat('esdtex', T + 'esdmat.jpg', .7)
Nn, Ll = mt.node_tree.nodes, mt.node_tree.links; pp = Nn['Principled BSDF']
nzm = Nn.new('ShaderNodeTexNoise'); nzm.inputs['Scale'].default_value = 1400; nzm.inputs['Detail'].default_value = 3
bmm = Nn.new('ShaderNodeBump'); bmm.inputs['Strength'].default_value = .18; Ll.new(nzm.outputs['Fac'], bmm.inputs['Height']); Ll.new(bmm.outputs['Normal'], pp.inputs['Normal'])
plane('esd_top', (1.355, .655), (0, .42, .00305), mt)
# mat ground snap + ground cord to back
cyl('snap', .008, .004, (.64, .13, .005), M['steel'])
tube('matground', [(.64, .13, .006), (.72, .2, .004), (.74, .5, .004), (.78, .86, .01)], .0022, mat('greencord', (.03, .2, .06), .5))

# ---------------- tower ----------------
TX, TY = 0.0, .445       # center
TD, TH, TW = .46, .47, .21   # depth along x, height along y, thickness z
z0 = .003
X0, X1, Y0, Y1 = TX - TD/2, TX + TD/2, TY - TH/2, TY + TH/2
CUR[0] = 'tower_body'
inner = mat('innerpaint', (.025, .026, .03), .55, .2, bump=.05)
box('t_bottom', (TD, TH, .002), (TX, TY, z0 + .001), M['steelblack'])
box('t_top_wall', (TD, .002, TW), (TX, Y1 - .001, z0 + TW/2), M['steelblack'])
box('t_bot_wall', (TD, .002, TW), (TX, Y0 + .001, z0 + TW/2), M['steelblack'])
box('t_rear', (.002, TH, TW), (X0 + .001, TY, z0 + TW/2), M['steelblack'])
# frame lips along open edge
box('lip1', (TD, .012, .002), (TX, Y1 - .006, z0 + TW - .001), M['steelblack'], bev=.0005)
box('lip2', (TD, .012, .002), (TX, Y0 + .006, z0 + TW - .001), M['steelblack'], bev=.0005)
box('lip3', (.012, TH, .002), (X0 + .006, TY, z0 + TW - .001), M['steelblack'], bev=.0005)
# rubber feet (on bottom wall face, which faces -y)
for x in (X0 + .05, X1 - .08):
    for z in (z0 + .03, z0 + TW - .03):
        cyl('foot', .012, .01, (x, Y0 - .005, z), M['rubber'], rot=(math.pi/2, 0, 0))
# rear: PSU, exhaust fan, IO, slots (on face x=X0)
box('psu_back', (.003, .086, .15), (X0 - .0015, Y0 + .053, z0 + .09), M['steelblack'])
c13 = box('iec_inlet', (.006, .03, .022), (X0 - .004, Y0 + .03, z0 + .14), M['blackplastic'], bev=.001)
box('psu_switch', (.006, .012, .018), (X0 - .004, Y0 + .065, z0 + .14), M['blackplastic'], bev=.001)
fanface = imgmat('grille_fan', T + 'grille.png', .4, .8, ext='REPEAT')
box('rear_fan_grille', (.003, .12, .12), (X0 - .0015, Y1 - .11, z0 + .1), M['steelblack'])
box('io_shield', (.003, .16, .045), (X0 - .0015, Y1 - .26, z0 + .17), M['zinc'], bev=.0005)
for i in range(7):
    box('slotcover', (.003, .012, .1), (X0 - .0015, Y0 + .12 + i*.02, z0 + .07), M['zinc'], bev=.0004)
# front bezel (x=X1) with mesh
bez = mat('bezel', (.02, .02, .022), .45, bump=.1, bscale=700)
box('bezel', (.03, TH + .004, TW + .004), (X1 + .015, TY, z0 + TW/2), bez, bev=.004)
mesh = bpy.data.materials.new('mesh'); N, L = nodes(mesh); p = N['Principled BSDF']
tc = N.new('ShaderNodeTexCoord'); mp = N.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (25, 25, 25)
L.new(tc.outputs['Object'], mp.inputs['Vector']); ti = N.new('ShaderNodeTexImage'); ti.image = bpy.data.images.load(T + 'grille.png'); ti.extension = 'REPEAT'
L.new(mp.outputs['Vector'], ti.inputs['Vector'])
mx = N.new('ShaderNodeMix'); mx.data_type = 'RGBA'; L.new(ti.outputs['Color'], mx.inputs['Factor'])
mx.inputs[6].default_value = (.0, .0, .0, 1); mx.inputs[7].default_value = (.06, .06, .065, 1); L.new(mx.outputs[2], p.inputs['Base Color'])
p.inputs['Metallic'].default_value = .5; p.inputs['Roughness'].default_value = .5
bm_ = N.new('ShaderNodeBump'); bm_.inputs['Strength'].default_value = .6; L.new(ti.outputs['Color'], bm_.inputs['Height']); L.new(bm_.outputs['Normal'], p.inputs['Normal'])
box('bezel_mesh_top', (.022, TH - .03, .002), (X1 + .015, TY, z0 + TW + .0025), mesh, bev=0)
box('bezel_mesh_front', (.002, TH - .03, TW - .03), (X1 + .031, TY, z0 + TW/2), mesh, bev=0)
box('power_btn_ring', (.024, .02, .004), (X1 + .015, Y1 - .025, z0 + TW + .003), M['blackplastic'], bev=.001)
cyl('power_btn', .006, .003, (X1 + .015, Y1 - .025, z0 + TW + .005), mat('btn', (.05, .05, .055), .3))
cyl('led', .0015, .002, (X1 + .015, Y1 - .045, z0 + TW + .0045), mat('led', (.1, .4, 1), .3, emit=(.1, .4, 1)))
for i, yy in enumerate((Y1 - .07, Y1 - .085)):
    box('usb', (.011, .005, .002), (X1 + .015, yy, z0 + TW + .0042), M['steel'], bev=.0003)

# interior
CUR[0] = 'tower_inside'
box('tray', (TD - .01, TH - .01, .002), (TX, TY, z0 + .004), inner, bev=0)
# motherboard (x along tower depth, y along tower height)
mb = box('mobo', (.244, .305, .0016), (X0 + .015 + .122, Y1 - .02 - .1525, z0 + .015), M['pcb'], bev=0)
# rotate uv: image is 1220 wide along 305 (y). simple: rotate object 90 and swap dims
mb.data.uv_layers.active
bpy.data.objects.remove(mb)
bpy.ops.mesh.primitive_plane_add(size=1, location=(X0 + .015 + .122, Y1 - .02 - .1525, z0 + .016), rotation=(0, 0, math.pi/2))
mb = bpy.context.object; mb.name = 'mobo'; mb.scale = (.305, .244, 1); bpy.ops.object.transform_apply(scale=True, rotation=True)
setmat(mb, M['pcb']); link(mb)
MBX, MBY = X0 + .137, Y1 - .1725
for dx, dy in [(-.11, -.14), (-.11, .14), (.11, -.14), (.11, .14)]:
    cyl('standoff', .004, .006, (MBX + dx, MBY + dy, z0 + .011), M['brass'])
# CPU cooler (tower heatsink): fins stack standing up in z
CX, CY = MBX - .02, MBY + .06
fins = []
for i in range(36):
    fins.append(box('fin', (.122, .0005, .14), (CX, CY - .025 + i*.0014, z0 + .02 + .08), M['alu'], bev=0))
box('heatsink_top', (.124, .052, .004), (CX, CY, z0 + .162), mat('hstop', (.02, .02, .02), .3, .5), bev=.001)
for i in range(4):
    cyl('heatpipe', .003, .14, (CX - .045 + i*.03, CY, z0 + .09), M['copper'], rot=(0, 0, 0))
# cooler fan on -y side of fins
def fan(name, c, size, axis, m_frame, m_blade, depth=.025):
    rot = {'x': (0, math.pi/2, 0), 'y': (math.pi/2, 0, 0), 'z': (0, 0, 0)}[axis]
    fr = box(name + '_frame', (size, size, depth), (0, 0, 0), m_frame, bev=.003)
    hole = cyl('hole', size*.47, depth*3, (0, 0, 0), m_frame, bev=0)
    boolean(fr, hole)
    parts = [fr, cyl(name + '_hub', size*.17, depth*.8, (0, 0, 0), m_blade)]
    for k in range(7):
        bpy.ops.mesh.primitive_plane_add(size=1, location=(0, 0, 0))
        bl = bpy.context.object; bl.scale = (size*.3, size*.15, 1); bpy.ops.object.transform_apply(scale=True)
        bl.location = (size*.29, 0, 0); bpy.ops.object.transform_apply(location=True)
        bl.rotation_euler = (math.radians(28), 0, k*2*math.pi/7); bpy.ops.object.transform_apply(rotation=True)
        sl = bl.modifiers.new('s', 'SOLIDIFY'); sl.thickness = .0012
        setmat(bl, m_blade); link(bl); parts.append(bl)
    # struts
    for a in (45, 135, 225, 315):
        st_ = box(name + '_strut', (size*.5, .003, .003), (0, 0, -depth*.45), m_frame, bev=0, rot=(0, 0, math.radians(a)))
        st_.location = (size*.25*math.cos(math.radians(a)), size*.25*math.sin(math.radians(a)), -depth*.45); parts.append(st_)
    emp = bpy.data.objects.new(name + '_g', None); S.collection.objects.link(emp); link(emp)
    for p_ in parts: p_.parent = emp
    emp.location = c; emp.rotation_euler = rot
    return fr
fan('cpufan', (CX, CY - .04, z0 + .095), .12, 'y', M['blackplastic'], M['fan'])
# RAM sticks
ramm = mat('ram', (.03, .03, .035), .35, .6)
ramtop = mat('ramtop', (.6, .6, .62), .3, 1)
for i in range(2):
    box('ram', (.007, .133, .032), (MBX + .065 + i*.016, MBY + .045, z0 + .034), ramm, bev=.001)
    box('ramslot', (.009, .145, .007), (MBX + .065 + i*.016, MBY + .045, z0 + .02), M['blackplastic'], bev=.0005)
for i in range(2):
    box('ramslot_e', (.009, .145, .007), (MBX + .057 + i*.016, MBY + .045, z0 + .02), mat('slotgray', (.4, .4, .42), .4), bev=.0005)
# GPU: long card perpendicular to board, fans facing -y
GY = MBY - .09
gpu_sh = mat('gpushroud', (.04, .04, .045), .35, .4, bump=.05)
box('gpu_pcb', (.27, .002, .11), (X0 + .014 + .135, GY, z0 + .072), M['pcb'], bev=0)
box('gpu_backplate', (.27, .003, .11), (X0 + .014 + .135, GY + .003, z0 + .072), mat('backplate', (.15, .15, .16), .35, 1., bump=.05), bev=.001)
box('gpu_shroud', (.27, .036, .112), (X0 + .014 + .135, GY - .02, z0 + .072), gpu_sh, bev=.004)
for fx in (-.065, .065):
    fan('gpufan', (X0 + .149 + fx, GY - .039, z0 + .072), .092, 'y', gpu_sh, M['fan'], depth=.006)
box('gpu_bracket', (.002, .04, .12), (X0 + .004, GY - .01, z0 + .07), M['zinc'], bev=.0004)
text('gpu_logo', 'RTX', .012, (X0 + .23, GY - .001, z0 + .126), mat('logo', (.7, .7, .7), .3, emit=(.6, .6, .6)), rot=(0, 0, 0))
# PSU shroud along bottom
shm = mat('shroud', (.025, .025, .028), .5, .3, bump=.08)
box('psu_shroud', (TD - .01, .095, .09), (TX - .005, Y0 + .052, z0 + .05), shm, bev=.003)
for i in range(16):
    box('shroud_slot', (.004, .03, .001), (X0 + .2 + i*.01, Y0 + .055, z0 + .0955), mat('slot', (0, 0, 0), .9), bev=0)
text('shroud_logo', 'TDM-LAB', .014, (X0 + .1, Y0 + .055, z0 + .0952), mat('logo2', (.6, .6, .6), .4))
# drive: SSD on shroud
box('ssd', (.1, .07, .007), (X1 - .09, Y0 + .055, z0 + .099), mat('ssd', (.08, .08, .09), .35, .5), bev=.002)
# front intake fans (axis x), inside behind bezel
for yy in (Y1 - .09, Y1 - .22):
    fan('frontfan', (X1 - .016, yy, z0 + .1), .12, 'x', M['blackplastic'], M['fan'])
# cables
sleeve = mat('sleeve', (.02, .02, .022), .6, bump=.4, bscale=2000)
tube('atx24', [(X1 - .04, Y0 + .1, z0 + .05), (X1 - .05, Y0 + .17, z0 + .07), (MBX + .118, MBY - .02, z0 + .035)], .0075, sleeve)
tube('eps8', [(X0 + .03, Y0 + .1, z0 + .02), (X0 + .02, MBY + .05, z0 + .06), (X0 + .03, Y1 - .025, z0 + .04), (MBX - .06, Y1 - .03, z0 + .03)], .005, sleeve)
tube('pcie8', [(X0 + .3, Y0 + .1, z0 + .05), (X0 + .3, GY - .04, z0 + .13), (X0 + .24, GY - .02, z0 + .132)], .006, sleeve)
tube('sata', [(X1 - .11, Y0 + .1, z0 + .1), (X1 - .1, Y0 + .08, z0 + .105)], .003, M['blackplastic'])

# motherboard 3D detail
vrm = mat('vrmhs', (.12, .12, .13), .35, .8, bump=.1, bscale=900)
box('vrm_hs_top', (.075, .022, .018), (MBX - .03, Y1 - .045, z0 + .026), vrm, bev=.002)
box('vrm_hs_left', (.022, .085, .018), (X0 + .045, MBY + .05, z0 + .026), vrm, bev=.002)
for i in range(8):
    box('vrm_fin', (.07, .0015, .004), (MBX - .03, Y1 - .055 + i*.003, z0 + .036), vrm, bev=0)
box('io_cover', (.03, .11, .028), (X0 + .03, MBY + .03, z0 + .03), mat('iocover', (.05, .05, .055), .3, .5, coat=.5), bev=.004)
text('io_text', 'GAMING', .008, (X0 + .03, MBY + .03, z0 + .0445), mat('silk', (.75, .75, .75), .4), rot=(0, 0, math.pi/2))
box('m2_hs', (.09, .025, .006), (MBX - .02, MBY - .045, z0 + .02), vrm, bev=.002)
box('chipset_hs', (.04, .04, .008), (MBX + .065, MBY - .095, z0 + .021), vrm, bev=.003)
cyl('cmos', .010, .003, (MBX + .085, MBY - .06, z0 + .0185), M['zinc'], v=32)
box('atx24_hdr', (.013, .052, .012), (MBX + .113, MBY + .03, z0 + .023), M['blackplastic'], bev=.001)
box('eps_hdr', (.018, .01, .01), (MBX - .08, Y1 - .028, z0 + .022), M['blackplastic'], bev=.001)
for i in range(4):
    box('sata_port', (.012, .007, .009), (MBX + .114, MBY - .07 - i*.01, z0 + .021), M['blackplastic'], bev=.0005)
box('pcie_slot2', (.09, .006, .009), (X0 + .075, MBY - .13, z0 + .021), M['blackplastic'], bev=.0005)
for i in range(5):
    cyl('cap', .004, .009, (MBX - .09 + i*.011, Y1 - .07, z0 + .021), mat('capm', (.15, .15, .16), .3, .8), v=16)
for x_, y_ in [(MBX + .02, MBY - .02), (MBX - .05, MBY - .01)]:
    cyl('fanhdr', .002, .006, (x_, y_, z0 + .019), M['blackplastic'], v=8)
tube('fpanel', [(X1 - .02, Y0 + .1, z0 + .02), (MBX + .1, MBY - .14, z0 + .02), (MBX + .09, MBY - .145, z0 + .02)], .0015, mat('fpw', (.15, .15, .15), .5))
for t_ in [(X0 + .03, MBY - .02), (X0 + .03, Y1 - .05)]:
    box('ziptie', (.004, .012, .012), (t_[0], t_[1], z0 + .03), M['blackplastic'], bev=.001)

# --- extra interior detail ---
for dx, dy in [(-.11, -.14), (-.11, .14), (.11, -.14), (.11, .14), (0, .14), (0, -.0)]:
    cyl('mbscrew', .0032, .0015, (MBX + dx, MBY + dy, z0 + .0175), M['zinc'], v=16)
grom = mat('grommet', (.015, .015, .016), .6)
for gy in (MBY + .1, MBY, MBY - .1):
    gb = box('grommet', (.03, .022, .004), (X1 - .075, gy, z0 + .006), grom, bev=.004)
box('cable_hole_dark', (.024, .016, .001), (X1 - .075, MBY - .1, z0 + .0082), mat('voiddark', (0, 0, 0), 1), bev=0)
tube('usb3hdr', [(X1 - .075, MBY - .1, z0 + .01), (X1 - .09, MBY - .115, z0 + .02), (MBX + .11, MBY - .12, z0 + .022)], .0035, mat('usb3blue', (.03, .1, .45), .4))
tube('hdaudio', [(X1 - .075, MBY - .09, z0 + .01), (MBX + .05, MBY - .16, z0 + .02), (X0 + .05, Y0 + .115, z0 + .02)], .0016, M['blackplastic'])
tube('sata_data', [(MBX + .114, MBY - .07, z0 + .022), (MBX + .14, MBY - .08, z0 + .03), (X1 - .09, Y0 + .1, z0 + .1)], .0022, mat('sataRed', (.5, .03, .02), .4))
box('pcie8_plug', (.022, .008, .012), (X0 + .24, GY - .022, z0 + .128), M['blackplastic'], bev=.001)
for cxp, cyp in [(MBX + .118, MBY - .045), (X0 + .03, MBY - .0)]:
    box('cabletie', (.004, .016, .016), (cxp, cyp, z0 + .036), M['blackplastic'], bev=.001)
plane('ssd_label', (.08, .03), (X1 - .09, Y0 + .055, z0 + .1031), imgmat('ssdlab', T + 'ssd.png', .5))
for i in range(2):
    pl_ = plane('ram_label', (.006, .1), (MBX + .065 + i*.016, MBY + .045, z0 + .0502), imgmat('ramlab', T + 'ram.png', .5))
# GPU: fin stack visible along the open long edge of the shroud
for i in range(40):
    box('gpufin', (.0006, .028, .1), (X0 + .03 + i*.0062, GY - .02, z0 + .072), M['alu'], bev=0)
box('gpu_shroud_top', (.27, .036, .006), (X0 + .149, GY - .02, z0 + .127), gpu_sh, bev=.002)
# fan hub stickers on front fans (facing +x, visible at angle) and cpu fan (facing -y)
plane('cpufan_hub', (.04, .04), (CX, CY - .0535, z0 + .095), imgmat('hub1', T + 'fanhub.png', .5), rot=(math.pi/2, 0, 0))
# side panel (closed state)
CUR[0] = 'panel'
pan = mat('panel', (.02, .021, .024), .62, .35, bump=.08, bscale=2500, coat=.05)
P = box('sidepanel', (TD - .004, TH - .004, .0016), (TX, TY, z0 + TW + .0008), pan, bev=.0008)
# stamped recess + vent mesh near front
box('panel_emboss', (.30, .34, .001), (TX - .05, TY, z0 + TW + .0018), pan, bev=.003)
box('panel_vent', (.05, .38, .0005), (X1 - .045, TY, z0 + TW + .0018), mesh, bev=0)
plane('asset_tag', (.07, .033), (X0 + .12, Y1 - .05, z0 + TW + .0024), imgmat('asset', T + 'asset.png', .45))
CUR[0] = 'screws_ph'
SCREWS = [(X0 + .007, Y0 + .04), (X0 + .007, Y1 - .04)]
def thumbscrew(name, x, y, kind):
    zt = z0 + TW + .0016
    head = cyl(name + 'h', .0042, .0022, (x, y, zt + .0011), M['zinc'], v=32, bev=.0008)
    if kind == 'ph':
        for a in (0, math.pi/2):
            cut = box('c', (.0055, .0011, .003), (x, y, zt + .0024), M['zinc'], bev=0, rot=(0, 0, a))
            boolean(head, cut)
    else:
        bm = bmesh.new(); pts = []
        for k in range(12):
            r = .0021 if k % 2 == 0 else .0013; a = k*math.pi/6
            pts.append(bm.verts.new((r*math.cos(a), r*math.sin(a), 0)))
        bm.faces.new(pts)
        me = bpy.data.meshes.new('star'); bm.to_mesh(me)
        star = bpy.data.objects.new('star', me); S.collection.objects.link(star)
        star.location = (x, y, zt + .0012)
        sol = star.modifiers.new('s', 'SOLIDIFY'); sol.thickness = .003; sol.offset = 0
        bpy.context.view_layer.objects.active = star; bpy.ops.object.modifier_apply(modifier='s')
        boolean(head, star)
    return head
SCREWS = [(X0 + .012, Y0 + .04), (X0 + .012, Y1 - .04)]
for i, (x, y) in enumerate(SCREWS): thumbscrew('screwph%d' % i, x, y, 'ph')
CUR[0] = 'screws_tx'
for i, (x, y) in enumerate(SCREWS): thumbscrew('screwtx%d' % i, x, y, 'tx')

# dust on front intake (both states): fuzzy layer on bezel mesh + panel vent
CUR[0] = 'dust'
dm = bpy.data.materials.new('dust'); N, L = nodes(dm); p = N['Principled BSDF']
nz = N.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 70; nz.inputs['Detail'].default_value = 12; nz.inputs['Roughness'].default_value = .7
cr = N.new('ShaderNodeValToRGB'); cr.color_ramp.elements[0].position = .47; cr.color_ramp.elements[1].position = .6
cr.color_ramp.elements[0].color = (0, 0, 0, 1); cr.color_ramp.elements[1].color = (1, 1, 1, 1)
L.new(nz.outputs['Fac'], cr.inputs['Fac']); L.new(cr.outputs['Color'], p.inputs['Alpha'])
p.inputs['Base Color'].default_value = (.46, .44, .4, 1); p.inputs['Roughness'].default_value = 1
b = N.new('ShaderNodeBump'); b.inputs['Strength'].default_value = .8; L.new(nz.outputs['Fac'], b.inputs['Height']); L.new(b.outputs['Normal'], p.inputs['Normal'])
dm.blend_method = 'BLEND' if hasattr(dm, 'blend_method') else None
box('dust_top', (.024, TH - .02, .0006), (X1 + .015, TY, z0 + TW + .0042), dm, bev=0)
box('dust_front', (.0006, TH - .02, TW - .02), (X1 + .0325, TY, z0 + TW/2), dm, bev=0)
CUR[0] = 'dust_panel'
box('dust_pvent', (.056, .39, .0006), (X1 - .045, TY, z0 + TW + .0026), dm, bev=0)
CUR[0] = 'dust_open'
for yy in (Y1 - .09, Y1 - .22):
    box('dust_fan', (.004, .125, .125), (X1 - .03, yy, z0 + .1), dm, bev=0)

# ---------------- power strip (left, along y) ----------------
CUR[0] = 'strip'
SX, SY = -.72, .40
SL, SWd, SHt = .40, .058, .04
st = box('strip_body', (SWd, SL, SHt), (SX, SY, SHt/2 + .0005), M['white'], bev=.008, seg=4)
for i in range(6):
    oy = SY + SL/2 - .04 - i*.045
    # outlet face recess
    rc = box('rc', (.034, .04, .01), (SX, oy, SHt + .003), M['white'], bev=0)
    boolean(st, rc)
    o = box('outlet', (.033, .039, .004), (SX, oy, SHt - .003), mat('outletface', (.74, .74, .72), .4), bev=.0015)
    for dx in (-.0065, .0065):
        box('slot', (.0026, .0085, .004), (SX + dx, oy + .005, SHt - .0028), mat('void', (0, 0, 0), 1), bev=0)
    cyl('gnd', .0032, .004, (SX, oy - .009, SHt - .0028), mat('void', (0, 0, 0), 1), bev=0)
cyl('strain', .007, .02, (SX, SY + SL/2 + .008, .016), M['blackplastic'], rot=(math.pi/2, 0, 0), r2=.0048)
for oy_ in (SY - SL/2 + .012, SY + SL/2 - .012):
    cyl('stripscrew', .0025, .001, (SX, oy_, SHt + .0005), M['zinc'], v=12)
box('switch', (.03, .03, .012), (SX, SY - SL/2 + .028, SHt + .002), mat('rocker', (.8, .05, .03), .25, trans=.3), bev=.003)
cyl('breaker', .007, .01, (SX, SY - SL/2 + .07, SHt), M['blackplastic'])
# strip cord: exits rear end (y+) and runs off bench toward wall
SC = [(SX, SY + SL/2 + .005, .015), (SX - .005, SY + SL/2 + .08, .0075), (SX - .02, .8, .0075), (SX - .025, .9, -.01), (SX - .03, .91, -.3)]
tube('strip_cord', SC, .0045, M['rubber'])
CUR[0] = 'fray'
# frayed section close to strip at y ~ SY+SL/2+.05
FY = SY + SL/2 + .045
fr_j = mat('jacket_torn', (.02, .02, .022), .7)
CXc = SX - .003
for cc, off in [((.015, .015, .015), -.008), ((.8, .8, .78), .0), ((.05, .4, .07), .008)]:
    tube('wire', [(CXc + off*.2, FY - .022, .0075), (CXc + off, FY - .008, .011), (CXc + off*1.1, FY + .006, .012), (CXc + off*.2, FY + .022, .0075)], .0021, mat('ins', cc, .35))
for k in range(22):
    a_ = random.uniform(0, 6.28); yy = FY + random.uniform(-.01, .01)
    tube('strand', [(CXc + random.uniform(-.004, .004), yy, .011), (CXc + .011*math.cos(a_), yy + .006*math.sin(a_), .012 + random.uniform(0, .006))], .00035, M['copper'])
for sgn in (-1, 1):
    cyl('jacket', .0062, .008, (CXc, FY + sgn*.024, .0075), fr_j, rot=(math.pi/2, 0, 0), bev=.001, r2=.0048 if sgn > 0 else None)
    for k in range(4):
        box('flap', (.004, .006, .0008), (CXc + random.uniform(-.006, .006), FY + sgn*.018, .011), fr_j, bev=0, rot=(random.uniform(-.5, .5), random.uniform(-.6, .6), random.uniform(0, 3)))
CUR[0] = 'tag_strip'
# tag tied to strip cord
tg = plane('tag_dnu', (.09, .045), (SX + .095, FY - .01, .004), imgmat('tagdnu', T + 'tag_dnu.png', .6), rot=(0, 0, math.radians(-8)))
sol = tg.modifiers.new('s', 'SOLIDIFY'); sol.thickness = .0006
tube('tag_string', [(SX - .003, FY + .016, .01), (SX + .02, FY + .01, .006), (SX + .055, FY - .006, .005)], .0006, mat('string', (.85, .82, .7), .8))

CUR[0] = 'tag_vent'
tv = plane('tag_dust', (.09, .045), (X1 + .12, Y1 - .08, .0045), imgmat('tagdust', T + 'tag_dust.png', .6), rot=(0, 0, math.radians(6)))
sol = tv.modifiers.new('s', 'SOLIDIFY'); sol.thickness = .0006
tube('tagv_string', [(X1 + .03, Y1 - .03, z0 + TW - .01), (X1 + .045, Y1 - .05, .01), (X1 + .075, Y1 - .075, .005)], .0006, mat('string2', (.85, .82, .7), .8))
# ---------------- power cord (tower PSU at rear-left to strip) ----------------
INLET = (X0 - .007, Y0 + .03, z0 + .14)
CUR[0] = 'cord_in'
OUT1 = (SX, SY + SL/2 - .04 - 2*.045, SHt + .012)  # 3rd outlet
cm = M['rubber']
# C13 connector at PSU
box('c13', (.03, .028, .024), (INLET[0] - .015, INLET[1], INLET[2]), M['blackplastic'], bev=.003)
tube('pc_in', [(INLET[0] - .03, INLET[1], INLET[2]), (X0 - .09, Y0 + .02, .03), (-.45, .2, .0085), (-.6, .22, .0085), (SX + .075, OUT1[1] - .05, .0085), (SX + .05, OUT1[1] - .03, .016), (SX + .035, OUT1[1] - .016, .034), (SX + .02, OUT1[1] - .006, OUT1[2] + .002)], .0042, cm)
box('plug_in', (.036, .032, .022), (SX + .006, OUT1[1], SHt + .012), M['blackplastic'], bev=.005, rot=(0, 0, math.radians(8)))
CUR[0] = 'cord_out'
box('c13', (.03, .028, .024), (INLET[0] - .015, INLET[1], INLET[2]), M['blackplastic'], bev=.003)
PL = (-.43, .15, .012)
tube('pc_out', [(INLET[0] - .03, INLET[1], INLET[2]), (X0 - .09, Y0 + .02, .03), (-.33, .09, .0075), (-.38, .07, .0075), (PL[0] + .025, PL[1] + .015, .01)], .0042, cm)
emp = bpy.data.objects.new('plugrot', None); S.collection.objects.link(emp); link(emp)
parts = [box('plug_out', (.036, .032, .022), (0, 0, .012), M['blackplastic'], bev=.005)]
for dz in (-.006, .006):
    parts.append(box('prong', (.018, .0016, .006), (-.026, dz, .012), M['brass'], bev=.0003))
parts.append(cyl('gprong', .002, .018, (-.026, 0, .006), M['brass'], rot=(0, math.pi/2, 0)))
for o in parts: o.parent = emp
emp.location = (PL[0], PL[1], 0)
emp.rotation_euler = (0, 0, math.radians(-25))

# ---------------- wrist strap ----------------
band = mat('band', (.05, .09, .2), .8, bump=.6, bscale=1500)
coilm = mat('coil', (.02, .02, .022), .35, coat=.5)
def coil(name, p0, p1, turns, r, wire):
    p0, p1 = Vector(p0), Vector(p1); d = p1 - p0; n = int(turns*24)
    ax = d.normalized(); up = Vector((0, 0, 1)); s = ax.cross(up).normalized(); t = s.cross(ax).normalized()
    pts = []
    for i in range(n + 1):
        a = i/24*2*math.pi; c = p0 + d*(i/n) + s*r*math.cos(a) + t*r*math.sin(a)
        pts.append(tuple(c))
    return poly_tube(name, pts, wire, coilm)
def clip(name, loc, ang):
    e = bpy.data.objects.new(name, None); S.collection.objects.link(e); link(e)
    a = box(name + 'a', (.045, .009, .004), (0, -.003, .0), M['steel'], bev=.001)
    b2 = box(name + 'b', (.045, .009, .004), (0, .003, .004), M['steel'], bev=.001)
    c = box(name + 'boot', (.03, .016, .012), (-.03, 0, .003), M['red'], bev=.004)
    for o in (a, b2, c): o.parent = e
    e.location = loc; e.rotation_euler = (0, 0, ang); return e
CUR[0] = 'strap_mat'
SPX, SPY = -.42, .22
# band: flattened torus loop
bpy.ops.mesh.primitive_torus_add(major_radius=.032, minor_radius=.006, location=(SPX - .1, SPY + .02, .009), major_segments=48, minor_segments=12)
bd = bpy.context.object; bd.scale = (1, .8, .75); setmat(bd, band); link(bd); smooth(bd)
box('band_snap', (.022, .02, .01), (SPX - .066, SPY + .02, .01), M['steel'], bev=.003)
coil('strapcoil', (SPX - .05, SPY + .02, .012), (SPX + .12, SPY - .03, .012), 14, .0065, .0013)
tube('strapcord', [(SPX + .12, SPY - .03, .012), (SPX + .16, SPY - .04, .0075), (SPX + .2, SPY + .02, .0075)], .0018, coilm)
clip('strapclip', (SPX + .23, SPY + .03, .006), math.radians(20))
CUR[0] = 'strap_worn'
# band on wrist off the bottom-right edge; coil cord from frame bottom to clip on mat ground snap
coil('wcoil', (.92, -.28, .25), (.68, .06, .03), 16, .007, .0013)
tube('wcord', [(.68, .06, .03), (.65, .1, .0075), (.64, .125, .0075)], .0018, coilm)
clip('wclip', (.625, .135, .008), math.radians(70))

# ---------------- coffee cup ----------------
CUR[0] = 'cup'
CPX, CPY = .44, .66
paper = mat('paper', (.86, .84, .8), .55, bump=.1, bscale=500)
cyl('cup', .045, .12, (CPX, CPY, .06), paper, r2=.031 if False else None, v=64)
c = col('cup').objects[-1]; c.modifiers.clear()
bpy.data.objects.remove(c)
bpy.ops.mesh.primitive_cone_add(radius1=.031, radius2=.044, depth=.12, location=(CPX, CPY, .06), vertices=64, end_fill_type='NOTHING')
c = bpy.context.object; setmat(c, paper); link(c); smooth(c)
sleevem = mat('cupsleeve', (.42, .28, .16), .8, bump=.4, bscale=800)
bpy.ops.mesh.primitive_cone_add(radius1=.0385, radius2=.0425, depth=.05, location=(CPX, CPY, .07), vertices=64)
c = bpy.context.object; setmat(c, sleevem); link(c); smooth(c)
lidm = mat('lid', (.03, .03, .03), .3)
bpy.ops.mesh.primitive_torus_add(major_radius=.0445, minor_radius=.0022, location=(CPX, CPY, .12), major_segments=64, minor_segments=10)
rim = bpy.context.object; setmat(rim, paper); link(rim); smooth(rim)
cof = mat('coffee', (.06, .025, .01), .04, coat=1.)
cyl('coffee', .0415, .002, (CPX, CPY, .108), cof, v=64, bev=0)
cyl('cupbottom', .031, .002, (CPX, CPY, .001), paper, v=64, bev=0)
# coffee spill ring/drip on mat


# ---------------- multimeter ----------------
CUR[0] = 'meter'
MX, MY = .53, .38
mm = box('meter_holster', (.095, .19, .045), (MX, MY, .0225), M['yellowrub'], bev=.012, seg=4)
box('meter_face', (.078, .17, .004), (MX, MY + .005, .045), mat('meterbody', (.03, .03, .035), .4), bev=.003)
plane('meter_label', (.075, .1125), (MX, MY - .025, .0475), imgmat('mface', T + 'meterface.png', .5))
plane('lcd', (.06, .027), (MX, MY + .058, .0475), imgmat('lcd', T + 'lcd.png', .15))
box('lcdbezel', (.068, .035, .002), (MX, MY + .058, .0465), M['blackplastic'], bev=.001)
dial = cyl('dial', .024, .008, (MX, MY - .0388, .051), mat('dial', (.06, .06, .07), .4), v=48, bev=.002)
box('dial_ptr', (.006, .036, .006), (MX, MY - .0388, .056), mat('dialp', (.1, .1, .1), .4), bev=.002, rot=(0, 0, math.radians(150)))
cyl('dial_dot', .0017, .002, (MX - .0145*.5, MY - .0388 - .0145*.866, .0595), M['white'], v=16)
for i, xx in enumerate((-.03, -.01, .01, .03)):
    cyl('jack', .0045, .004, (MX + xx, MY - .072, .048), mat('jack%d' % i, (.6, .05, .03) if i in (0, 3) else (.03, .03, .03), .4))
tube('probe_r', [(MX + .03, MY - .072, .05), (MX + .04, MY - .12, .01), (MX - .02, MY - .16, .0075), (MX - .11, MY - .1, .0075)], .0022, mat('probered', (.6, .03, .02), .4))
tube('probe_b', [(MX + .01, MY - .072, .05), (MX + .0, MY - .11, .01), (MX - .05, MY - .135, .0075), (MX - .12, MY - .07, .0075)], .0022, M['rubber'])
for nm, p_, m_ in (('pr', (MX - .11, MY - .1), mat('probered', (.6, .03, .02), .4)), ('pb', (MX - .12, MY - .07), M['blackplastic'])):
    cyl(nm, .005, .08, (p_[0] - .035, p_[1] + .02, .006), m_, rot=(0, math.pi/2, math.radians(-30)), bev=.002)

# ---------------- antistatic bag ----------------
CUR[0] = 'bag'
BX, BY = .52, .4
bpy.ops.mesh.primitive_grid_add(x_subdivisions=60, y_subdivisions=80, size=1, location=(BX, BY, .004), rotation=(0, 0, math.radians(8)))
bg = bpy.context.object; bg.scale = (.17, .23, 1); bpy.ops.object.transform_apply(scale=True)
for v in bg.data.vertices:
    dx_, dy_ = v.co.x - BX, v.co.y - BY; c8, s8 = math.cos(math.radians(8)), math.sin(math.radians(8))
    x, y = dx_*c8 + dy_*s8, -dx_*s8 + dy_*c8
    edge = min(.085 - abs(x), .115 - abs(y))
    v.co.z += .004*min(1, edge/.02) + .0012*math.sin(x*38 + y*11) * math.sin(y*29 - x*7) + .0007*math.sin(x*23 - y*41)
bagm = bpy.data.materials.new('bag'); N, L = nodes(bagm); p = N['Principled BSDF']
ti = N.new('ShaderNodeTexImage'); ti.image = bpy.data.images.load(T + 'bagprint.png')
mx = N.new('ShaderNodeMix'); mx.data_type = 'RGBA'; L.new(ti.outputs['Alpha'], mx.inputs['Factor'])
mx.inputs[6].default_value = (.55, .53, .55, 1); L.new(ti.outputs['Color'], mx.inputs[7]); L.new(mx.outputs[2], p.inputs['Base Color'])
p.inputs['Metallic'].default_value = .75; p.inputs['Roughness'].default_value = .28
mxr = N.new('ShaderNodeMath'); mxr.operation = 'MULTIPLY_ADD'; L.new(ti.outputs['Alpha'], mxr.inputs[0]); mxr.inputs[1].default_value = -.7; mxr.inputs[2].default_value = .75
L.new(mxr.outputs[0], p.inputs['Metallic'])
setmat(bg, bagm); link(bg); smooth(bg)
box('bagseal', (.17, .006, .002), (BX - .016, BY + .113, .009), mat('seal', (.5, .5, .52), .3, .6), bev=.001, rot=(0, 0, math.radians(8)))
# RAM stick shape inside bag

# ---------------- floor cable ----------------
CUR[0] = 'cable_walk'
FZ = -.9 + .003
WALK = [(-.75, -.1, FZ), (-.45, -.2, FZ), (-.15, -.12, FZ), (.15, -.24, FZ), (.38, -.17, FZ)]
tube('cat6', WALK, .003, M['cable_yellow'])
box('rj45', (.022, .012, .009), (.392, -.165, FZ + .003), M['clearplastic'], bev=.001, rot=(0, 0, math.radians(18)))
CUR[0] = 'cable_routed'
# cable cover ramp along bench front, flush to floor
bpy.ops.mesh.primitive_cylinder_add(vertices=4, radius=1, depth=1.6, location=(-.05, -.05, FZ), rotation=(0, math.pi/2, 0))
rp = bpy.context.object; rp.scale = (.008, .03, 1); bpy.ops.object.transform_apply(scale=True)
bev = rp.modifiers.new('b', 'BEVEL'); bev.width = .003; bev.segments = 3
setmat(rp, mat('ramp', (.35, .36, .38), .55, bump=.2, bscale=400)); link(rp); smooth(rp)


# magnetic parts tray with screws (static prop)
CUR[0] = 'base'
trm = mat('tray', (.25, .27, .3), .3, 1., bump=.05)
tr = box('ptray', (.11, .07, .014), (-.40, .66, .007), trm, bev=.006, seg=3)
inn = box('ptray_in', (.1, .06, .02), (-.40, .66, .016), trm, bev=0); boolean(tr, inn)
for i in range(9):
    x_ = -.40 + random.uniform(-.04, .04); y_ = .66 + random.uniform(-.022, .022)
    cyl('pscrew', .0035, .0025, (x_, y_, .0085), M['zinc'], v=16)
    cyl('pshank', .0018, .008, (x_ + .004, y_, .008), M['zinc'], rot=(0, math.pi/2, random.uniform(0, 3)), v=10, bev=0)
# ---------------- camera, lights, world ----------------
cam = bpy.data.cameras.new('cam'); cam.lens = 41; cam.sensor_width = 36
CO = bpy.data.objects.new('cam', cam); S.collection.objects.link(CO); S.camera = CO
CO.location = (0, -.15, 2.1)
tgt = Vector((0, -.15 + 2.1*math.tan(math.radians(11.5)), 0)); d = tgt - CO.location
CO.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()

def area(name, loc, size, power, color=(1, 1, 1), sz=None):
    l = bpy.data.lights.new(name, 'AREA'); l.shape = 'RECTANGLE'; l.size = size; l.size_y = sz or size; l.energy = power; l.color = color
    o = bpy.data.objects.new(name, l); S.collection.objects.link(o); o.location = loc
    o.rotation_euler = (Vector((0, .3, 0)) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); return o
area('shoplight', (-.25, .55, 1.9), 1.4, 150, (1, .96, .9), .35)
area('fill', (1.6, -.6, 1.4), 1.2, 45, (.9, .95, 1.0))
area('rim', (-1.4, 1.0, 1.2), .8, 25, (1, .9, .8))
w = bpy.data.worlds.new('w'); S.world = w; w.use_nodes = True
w.node_tree.nodes['Background'].inputs['Color'].default_value = (.32, .33, .35, 1); w.node_tree.nodes['Background'].inputs['Strength'].default_value = .25

S.render.engine = 'CYCLES'; S.cycles.device = 'CPU'
S.cycles.use_denoising = True; S.cycles.max_bounces = 6; S.cycles.transparent_max_bounces = 8
S.view_settings.view_transform = 'AgX'; S.view_settings.exposure = -.45
try: S.view_settings.look = 'AgX - Medium High Contrast'
except Exception: pass
S.render.image_settings.file_format = 'PNG'; S.render.image_settings.color_mode = 'RGBA'

# ---------------- render control ----------------
ALL = list(COLS)
def show(only, catchers=(), holds=()):
    for n, c in COLS.items():
        vis = n in only or n in catchers
        c.hide_render = not vis
        for o in c.objects:
            o.hide_render = not vis
            o.is_shadow_catcher = (n in catchers)
            o.visible_shadow = n not in holds

def render(path, w, h, samples):
    S.render.resolution_x, S.render.resolution_y = w, h; S.cycles.samples = samples
    S.render.filepath = path; bpy.ops.render.render(write_still=True)

def project(objs):
    from bpy_extras.object_utils import world_to_camera_view
    dg = bpy.context.evaluated_depsgraph_get(); xs, ys = [], []
    for o in objs:
        oe = o.evaluated_get(dg)
        try: me = oe.to_mesh()
        except Exception: continue
        if not me: continue
        for v in me.vertices:
            co = world_to_camera_view(S, CO, oe.matrix_world @ v.co); xs.append(co.x); ys.append(1 - co.y)
        oe.to_mesh_clear()
    return xs, ys

def curve_px(name, layer):
    from bpy_extras.object_utils import world_to_camera_view
    o = [x for x in COLS[layer].objects if x.name.startswith(name)][0]
    sp = o.data.splines[0]; pts = []
    bps = sp.bezier_points
    for i in range(len(bps) - 1):
        a, b = bps[i], bps[i+1]
        for t in [k/8 for k in range(8)]:
            p = ((1-t)**3)*a.co + 3*((1-t)**2)*t*a.handle_right + 3*(1-t)*t*t*b.handle_left + t**3*b.co
            c = world_to_camera_view(S, CO, o.matrix_world @ p); pts.append((round(c.x*1600), round((1-c.y)*1000)))
    c = world_to_camera_view(S, CO, o.matrix_world @ bps[-1].co); pts.append((round(c.x*1600), round((1-c.y)*1000)))
    return pts

RW, RH = 2400, 1500
if __name__ == '__main__':
    mode = sys.argv[sys.argv.index('--') + 1] if '--' in sys.argv else 'preview'
    if mode == 'preview':
        states = sys.argv[sys.argv.index('--') + 2].split(',')
        show(['base', 'tower_body'] + states)
        render('/tmp/b3d/preview.png', int(sys.argv[-2]) if len(sys.argv)>4 and sys.argv[-2].isdigit() else 800, (int(sys.argv[-2])*5//8) if len(sys.argv)>4 and sys.argv[-2].isdigit() else 500, int(sys.argv[-1]) if sys.argv[-1].isdigit() else 24)
    elif mode == 'layers':
        import os
        out = '/tmp/b3d/layers/'; os.makedirs(out, exist_ok=True)
        smp = int(sys.argv[sys.argv.index('--') + 2])
        only = sys.argv[sys.argv.index('--') + 3].split(',') if len(sys.argv) > sys.argv.index('--') + 3 else None
        LAY = {
          'tower_closed': (['tower_body', 'panel'], []), 'tower_open': (['tower_body', 'tower_inside'], []),
          'screws_ph': (['screws_ph'], ['tower_body', 'panel']), 'screws_tx': (['screws_tx'], ['tower_body', 'panel']),
          'dust_closed': (['dust', 'dust_panel'], ['tower_body', 'panel']), 'dust_open': (['dust', 'dust_open'], ['tower_body', 'tower_inside']),
          'strip': (['strip'], []), 'fray': (['fray'], []), 'tag_strip': (['tag_strip'], ['strip']),
          'cord_in': (['cord_in'], ['strip']), 'cord_out': (['cord_out'], []),
          'strap_mat': (['strap_mat'], []), 'strap_worn': (['strap_worn'], []),
          'cup': (['cup'], []), 'tag_vent': (['tag_vent'], ['tower_body', 'panel']), 'meter': (['meter'], []), 'bag': (['bag'], []),
          'cable_walk': (['cable_walk'], []), 'cable_routed': (['cable_routed'], []),
        }
        meta = {}
        vl = bpy.context.view_layer
        def lc(n): return vl.layer_collection.children[n]
        if only is None or 'base' in only:
            for n in COLS: lc(n).holdout = False
            show(['base']); S.render.film_transparent = False
            render(out + 'base.png', RW, RH, smp)
        S.render.film_transparent = True
        for name, (vis, hold) in LAY.items():
            if only and name not in only: continue
            for n in COLS: lc(n).holdout = n in hold
            show(vis + hold, catchers=[] if name in ('dust_closed', 'dust_open', 'screws_ph', 'screws_tx') else ['base'], holds=hold)
            xs, ys = project([o for n in vis for o in COLS[n].objects])
            S.render.use_border = True; S.render.use_crop_to_border = False
            S.render.border_min_x = max(0, min(xs) - .045); S.render.border_max_x = min(1, max(xs) + .06)
            S.render.border_min_y = max(0, 1 - max(ys) - .07); S.render.border_max_y = min(1, 1 - min(ys) + .045)
            render(out + name + '.png', RW, RH, smp)
            S.render.use_border = False
        for n in COLS: lc(n).holdout = False
        # boxes
        for name, (vis, hold) in LAY.items():
            objs = [o for n in vis for o in COLS[n].objects]
            xs, ys = project(objs)
            if xs: meta[name] = [round(min(xs)*1600), round(min(ys)*1000), round(max(xs)*1600), round(max(ys)*1000)]
        meta['paths'] = {'cord_in': curve_px('pc_in', 'cord_in'), 'cord_out': curve_px('pc_out', 'cord_out'),
                         'cable_walk': curve_px('cat6', 'cable_walk')}
        for nm in ('esdmat', 'benchtop'):
            xs, ys = project([bpy.data.objects[nm]]); meta[nm] = [round(min(xs)*1600), round(min(ys)*1000), round(max(xs)*1600), round(max(ys)*1000)]
        xs, ys = project([o for o in COLS['dust'].objects]); meta['vent'] = [round(min(xs)*1600), round(min(ys)*1000), round(max(xs)*1600), round(max(ys)*1000)]
        xs, ys = project([o for o in COLS['fray'].objects]); meta['frayzone'] = [round(min(xs)*1600), round(min(ys)*1000), round(max(xs)*1600), round(max(ys)*1000)]
        xs, ys = project([bpy.data.objects['strip_body']]); meta['strip_body'] = [round(min(xs)*1600), round(min(ys)*1000), round(max(xs)*1600), round(max(ys)*1000)]
        xs, ys = project([o for o in COLS['screws_ph'].objects]); meta['screws'] = [round(min(xs)*1600), round(min(ys)*1000), round(max(xs)*1600), round(max(ys)*1000)]
        json.dump(meta, open(out + 'meta.json', 'w'), indent=1)
    elif mode == 'blend':
        bpy.ops.wm.save_as_mainfile(filepath='/tmp/b3d/scene.blend')
