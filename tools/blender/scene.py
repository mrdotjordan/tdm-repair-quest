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
tr_ = box('t_rear', (.002, TH, TW), (X0 + .001, TY, z0 + TW/2), M['steelblack'])
boolean(tr_, box('psucut', (.01, .088, .152), (X0, Y0 + .046, z0 + .105), M['steelblack'], bev=0))
# frame lips along open edge
box('lip1', (TD, .012, .002), (TX, Y1 - .006, z0 + TW - .001), M['steelblack'], bev=.0005)
box('lip2', (TD, .012, .002), (TX, Y0 + .006, z0 + TW - .001), M['steelblack'], bev=.0005)
box('lip3', (.012, TH, .002), (X0 + .006, TY, z0 + TW - .001), M['steelblack'], bev=.0005)
# rubber feet (on bottom wall face, which faces -y)
for x in (X0 + .05, X1 - .08):
    for z in (z0 + .03, z0 + TW - .03):
        cyl('foot', .012, .01, (x, Y0 - .005, z), M['rubber'], rot=(math.pi/2, 0, 0))
# rear: PSU, exhaust fan, IO, slots (on face x=X0)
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
# front intake fans (axis x), inside behind bezel
for yy in (Y1 - .09, Y1 - .22):
    fan('frontfan', (X1 - .016, yy, z0 + .1), .12, 'x', M['blackplastic'], M['fan'])
exec(open('/tmp/b3d/interior.py').read())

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
for i, (x, y) in enumerate(SCREWS):
    CUR[0] = 'screw_ph_%d' % i; thumbscrew('screwph%d' % i, x, y, 'ph')
for i, (x, y) in enumerate(SCREWS):
    CUR[0] = 'screw_tx_%d' % i; thumbscrew('screwtx%d' % i, x, y, 'tx')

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
import cables as CB
MMm = .001
def ground_fn(x, y):
    if -1.2 < x < 1.2 and 0 < y < .9:
        return .00305 if (-.68 < x < .68 and .09 < y < .75) else .0002
    return -.9
WALLB = (-2, .905, -1, 2, .95, 2)
STRIPB = (SX - SWd/2, SY - SL/2, 0, SX + SWd/2, SY + SL/2, SHt)
TOWERB = (X0 - .003, Y0 - .012, 0, X1 + .032, Y1, z0 + TW + .004)
ENV = CB.Env(ground_fn, [WALLB, STRIPB, TOWERB])
SCP = [(SX, SY + SL/2 + .02, .0043), (SX, SY + SL/2 + .04, .0043), (SX - .004, .70, .0043), (SX - .01, .86, .0043), (SX - .012, .9, -.02), (SX - .012, .91, -.35), (SX - .012, .91, -.37)]
CB.cord('strip_cord', col('strip'), SCP, .0043, CB.mats()['pvc_black'], ENV, pin_len=(.015, .01), slack=.92)
CUR[0] = 'fray'
# frayed section close to strip at y ~ SY+SL/2+.05
FY = SY + SL/2 + .045
fr_j = mat('jacket_torn', (.02, .02, .022), .7)
CXc = SX
for cc, off in [((.015, .015, .015), -.008), ((.8, .8, .78), .0), ((.05, .4, .07), .008)]:
    tube('wire', [(CXc + off*.2, FY - .022, .0043), (CXc + off, FY - .008, .0075), (CXc + off*1.1, FY + .006, .0085), (CXc + off*.2, FY + .022, .0043)], .0021, mat('ins', cc, .35))
for k in range(22):
    a_ = random.uniform(0, 6.28); yy = FY + random.uniform(-.01, .01)
    tube('strand', [(CXc + random.uniform(-.004, .004), yy, .0075), (CXc + .011*math.cos(a_), yy + .006*math.sin(a_), .0085 + random.uniform(0, .005))], .00035, M['copper'])
for sgn in (-1, 1):
    cyl('jacket', .0047, .008, (CXc, FY + sgn*.024, .0043), fr_j, rot=(math.pi/2, 0, 0), bev=.001, r2=.0048 if sgn > 0 else None)
    for k in range(4):
        box('flap', (.004, .006, .0008), (CXc + random.uniform(-.005, .005), FY + sgn*.018, .0085), fr_j, bev=0, rot=(random.uniform(-.5, .5), random.uniform(-.6, .6), random.uniform(0, 3)))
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
OUT1 = (SX, SY + SL/2 - .04 - 2*.045, SHt)  # 3rd outlet (blade centres at OUT1y + .005)
cm = CB.mats()['pvc_black']
CB.c14_inlet('c14', col('tower_body'), CB.place(INLET_C, (1, 0, 0), (0, 1, 0)), None)
for lay in ('cord_in', 'cord_out'):
    CUR[0] = lay
    g, c_exit, c_dir = CB.c13('c13_' + lay, col(lay), CB.place(INLET_C, (1, 0, 0), (0, 1, 0)))
    if lay == 'cord_in':
        oy = SY + SL/2 - .04 - 2*.045
        g2, p_exit, p_dir = CB.nema515p('plug_in', col(lay), CB.place((SX, oy + .005 - .0035, SHt - .0005), (0, 0, -1), (0, 1, 0)))
        base_ = Vector((c_exit.x - .07, c_exit.y - .01, .008))
        base_ = Vector((c_exit.x - .12, c_exit.y - .02, .0068))
        ex = SX + SWd/2
        path = [p_exit, p_exit + p_dir*.02, p_exit + Vector((.018, -.004, .032)), Vector((ex + .012, p_exit.y - .01, SHt + .012)), Vector((ex + .03, p_exit.y - .025, .0068)),
                Vector((-.58, .19, .0068)), Vector((-.42, .17, .0068)), base_, c_exit + c_dir*.07 + Vector((0, 0, -.03)), c_exit + c_dir*.025, c_exit]
        CB.cord('pc_in', col(lay), path, .0037, cm, ENV, pin_len=(.018, .03))
    else:
        PL = Vector((-.51, .305, .00305 + .0163))
        th = math.radians(188); d_ = (math.cos(th), math.sin(th), 0); up_ = (-math.sin(th), math.cos(th), 0)   # blades point away from the tower
        g2, p_exit, p_dir = CB.nema515p('plug_out', col(lay), CB.place(PL, d_, up_))
        path = [p_exit, p_exit + p_dir*.03, Vector((-.43, .295, .0068)), Vector((-.38, .262, .0068)), c_exit + c_dir*.055 + Vector((0, 0, -.035)), c_exit + c_dir*.025, c_exit]
        CB.cord('pc_out', col(lay), path, .0037, cm, ENV, pin_len=(.018, .03))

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
paper = mat('paper', (.86, .84, .8), .55, bump=.1, bscale=500)
sleevem = mat('cupsleeve', (.42, .28, .16), .8, bump=.4, bscale=800)
lidm = mat('lid', (.03, .03, .03), .3)
cof = mat('coffee', (.06, .025, .01), .04, coat=1.)
def make_cup(CPX, CPY, zb):
    bpy.ops.mesh.primitive_cone_add(radius1=.031, radius2=.044, depth=.12, location=(CPX, CPY, zb + .06), vertices=64, end_fill_type='NOTHING')
    c = bpy.context.object; setmat(c, paper); link(c); smooth(c)
    bpy.ops.mesh.primitive_cone_add(radius1=.0385, radius2=.0425, depth=.05, location=(CPX, CPY, zb + .07), vertices=64)
    c = bpy.context.object; setmat(c, sleevem); link(c); smooth(c)
    bpy.ops.mesh.primitive_torus_add(major_radius=.0445, minor_radius=.0022, location=(CPX, CPY, zb + .12), major_segments=64, minor_segments=10)
    rim = bpy.context.object; setmat(rim, paper); link(rim); smooth(rim)
    cyl('coffee', .0415, .002, (CPX, CPY, zb + .108), cof, v=64, bev=0)
    cyl('cupbottom', .031, .002, (CPX, CPY, zb + .001), paper, v=64, bev=0)
CUR[0] = 'cup'
make_cup(.44, .66, 0)
# cup set down at the far (left) end of the ESD mat: the "wrong spot" mistake
CUR[0] = 'cup_mat'
make_cup(-.56, .56, .00305)
# break-room cart in front of the bench (bottom right of the view), top shelf just below bench height
CUR[0] = 'shelf'
CTX, CTY, CTZ = .68, -.15, -.03
cartm = mat('cart_powdercoat', (.18, .19, .2), .55, bump=.15, bscale=1500)
box('cart_top', (.40, .24, .004), (CTX, CTY, CTZ - .002), cartm, bev=.002)
for sx_, sy_, w_, h_ in [(0, .12, .40, .004), (0, -.12, .40, .004), (.2, 0, .004, .24), (-.2, 0, .004, .24)]:
    box('cart_lip', (w_, h_, .03), (CTX + sx_, CTY + sy_, CTZ + .011), cartm, bev=.0015)
for sx_ in (-.192, .192):
    for sy_ in (-.112, .112):
        cyl('cart_post', .0095, .86, (CTX + sx_, CTY + sy_, CTZ - .43), M['zinc'], v=24)
box('cart_shelf2', (.40, .24, .004), (CTX, CTY, CTZ - .45), cartm, bev=.002)
plane('cart_mat', (.30, .17), (CTX - .02, CTY, CTZ + .0004), mat('cart_rubber', (.03, .03, .032), .85, bump=.5, bscale=900))
CUR[0] = 'cup_shelf'
make_cup(CTX + .05, CTY + .01, CTZ + .0006)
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
th = math.radians(200); d_ = Vector((math.cos(th), math.sin(th), 0))
RJ = Vector((.40, -.16, FZ + .004))
g, r_exit, r_dir = CB.rj45('rj45', col('cable_walk'), CB.place(RJ, d_, (0, 0, 1)))
WALK = [r_exit, r_exit + r_dir*.03, Vector((.15, -.24, FZ)), Vector((-.15, -.12, FZ)), Vector((-.45, -.2, FZ)), Vector((-.85, -.12, FZ)), Vector((-.95, -.1, FZ))]
CB.cable('cat6', col('cable_walk'), WALK, .00305, CB.mats()['cat6'], ENV, n=120, iters=600, stiff=.3, pin_start=2, pin_end=1, length_scale=1.0, wobble=.004)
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
          'screws_ph': (['screw_ph_0', 'screw_ph_1'], ['tower_body', 'panel']), 'screws_tx': (['screw_tx_0', 'screw_tx_1'], ['tower_body', 'panel']),
          'screw_ph_0': (['screw_ph_0'], ['tower_body', 'panel']), 'screw_ph_1': (['screw_ph_1'], ['tower_body', 'panel']),
          'screw_tx_0': (['screw_tx_0'], ['tower_body', 'panel']), 'screw_tx_1': (['screw_tx_1'], ['tower_body', 'panel']),
          'cup_mat': (['cup_mat'], []), 'cup_shelf': (['shelf', 'cup_shelf'], []), 'shelf_empty': (['shelf'], []),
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
            show(vis + hold, catchers=[] if name in ('dust_closed', 'dust_open') or name.startswith('screw') else ['base'], holds=hold)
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
        xs, ys = project([o for n in ('screw_ph_0', 'screw_ph_1') for o in COLS[n].objects]); meta['screws'] = [round(min(xs)*1600), round(min(ys)*1000), round(max(xs)*1600), round(max(ys)*1000)]
        json.dump(meta, open(out + 'meta.json', 'w'), indent=1)
    elif mode == 'closeup':
        shots = {
          'A_strip_plug': (['base', 'strip', 'cord_in', 'tower_body', 'tower_inside', 'panel', 'screw_ph_0', 'screw_ph_1'], (SX + .035, SY + .05, .05), (.2, -.24, .17), 45),
          'B_loose_plug': (['base', 'strip', 'cord_out', 'tower_body', 'tower_inside', 'panel'], (-.42, .28, .03), (.02, -.3, .2), 40),
          'C_board': (['base', 'tower_body', 'tower_inside'], (BU0 + .14, BV0 - .14, ZB + .02), (.05, -.2, .42), 42),
          'D_cables': (['base', 'tower_body', 'tower_inside'], (BU0 + .23, BV0 - .2, ZB + .02), (.12, -.18, .22), 40),
          'E_psu': (['base', 'tower_body', 'tower_inside'], (PX0 + .09, PY0 + .05, PZ1), (.13, -.17, .22), 40),
          'F_psu_rear': (['base', 'tower_body', 'tower_inside', 'cord_in'], (PX0 - .02, PY0 + .045, z0 + .1), (-.25, -.16, .14), 45),
          'G_rj45': (['base', 'cable_walk'], (RJ.x - .03, RJ.y, FZ), (.1, -.16, .16), 50),
        }
        only = sys.argv[sys.argv.index('--') + 2].split(',') if len(sys.argv) > sys.argv.index('--') + 2 else list(shots)
        import os; os.makedirs('/tmp/b3d/close', exist_ok=True)
        for k, (vis, tgt, off, lens) in shots.items():
            if k not in only: continue
            show(vis); S.render.film_transparent = False
            tg = Vector(tgt); CO.location = tg + Vector(off); CO.rotation_euler = (tg - CO.location).to_track_quat('-Z', 'Y').to_euler(); cam.lens = lens
            cam.dof.use_dof = True; cam.dof.focus_distance = (tg - CO.location).length; cam.dof.aperture_fstop = 8
            render('/tmp/b3d/close/' + k + '.png', 1200, 800, 64)
    elif mode == 'blend':
        bpy.ops.wm.save_as_mainfile(filepath='/tmp/b3d/scene.blend')
