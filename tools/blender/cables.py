# Dimensionally accurate cables and connectors for the TDM bench (units: metres; mm values * MM)
# References: NEMA 5-15P blades 6.35 x 1.5 mm, 15.9-18.3 mm long, 12.7 mm apart, ground pin 4.76 mm dia,
# 11.9 mm centre-to-centre below the blades and 3.2 mm longer. Molex Mini-Fit Jr 24-way: 51.6 x 15.1 x 19.6 mm,
# 4.2 mm pitch. SJT 18/3 cord OD ~7.4 mm. UL1007 18 AWG wire OD ~2.4 mm. Cat6 OD ~6.1 mm. RJ45 plug 11.7 x 8 x 21 mm.
import bpy, bmesh, math, random
from mathutils import Vector, Matrix
MM = .001

class Env:
    """surface height + box obstacles used by the cable relaxation"""
    def __init__(self, ground, boxes=()):
        self.ground = ground; self.boxes = list(boxes)

def resample(pts, n):
    pts = [Vector(p) for p in pts]; seg = [(pts[i+1]-pts[i]).length for i in range(len(pts)-1)]; L = sum(seg)
    out = []; acc = 0; j = 0
    for k in range(n):
        t = L*k/(n-1)
        while j < len(seg)-1 and acc + seg[j] < t: acc += seg[j]; j += 1
        f = (t-acc)/seg[j] if seg[j] else 0; out.append(pts[j].lerp(pts[j+1], min(1, max(0, f))))
    return out, L

def relax(path, r, env, length_scale=1.0, n=90, iters=1500, gravity=9.8, stiff=.35, pin_start=2, pin_end=2, seed=1, wobble=0.0):
    """Verlet rope with bending stiffness, ground contact with friction and box obstacles.
    path: rough guide polyline whose first/last two points fix the end positions and directions."""
    rnd = random.Random(seed)
    P, L = resample(path, n)
    rest = L*length_scale/(n-1)
    if wobble:
        for i in range(pin_start, n-pin_end):
            P[i] = P[i] + Vector((rnd.uniform(-1, 1), rnd.uniform(-1, 1), 0))*wobble
    prev = [p.copy() for p in P]; pinned = set(range(pin_start)) | set(range(n-pin_end, n))
    fixed = {i: P[i].copy() for i in pinned}
    dt = 1/240; g = Vector((0, 0, -gravity*dt*dt))
    for it in range(iters):
        for i in range(n):
            if i in pinned: continue
            v = (P[i]-prev[i])*.985; prev[i] = P[i].copy(); P[i] = P[i] + v + g
        for _ in range(4):
            for i in range(n-1):
                d = P[i+1]-P[i]; l = d.length or 1e-9; c = d*((l-rest)/l*.5)
                if i not in pinned: P[i] += c
                if i+1 not in pinned: P[i+1] -= c
            for i in range(n-2):   # bending: push i, i+2 apart toward 2*rest
                d = P[i+2]-P[i]; l = d.length or 1e-9
                if l < 2*rest:
                    c = d*((l-2*rest)/l*.5*stiff)
                    if i not in pinned: P[i] += c
                    if i+2 not in pinned: P[i+2] -= c
            for i in range(n):
                if i in pinned: continue
                p = P[i]; gz = env.ground(p.x, p.y) + r
                if p.z < gz:
                    p.z = gz; q = prev[i]; prev[i] = Vector((p.x - (p.x-q.x)*.15, p.y - (p.y-q.y)*.15, gz))  # friction
                for (x0, y0, z0, x1, y1, z1) in env.boxes:
                    if x0-r < p.x < x1+r and y0-r < p.y < y1+r and z0-r < p.z < z1+r:
                        opts = [(p.x-(x0-r), 0), ((x1+r)-p.x, 1), (p.y-(y0-r), 2), ((y1+r)-p.y, 3), ((z1+r)-p.z, 5)]
                        dd, k = min(opts)
                        if k == 0: p.x = x0-r
                        elif k == 1: p.x = x1+r
                        elif k == 2: p.y = y0-r
                        elif k == 3: p.y = y1+r
                        else: p.z = z1+r
    return P

def frames(P):
    T = [(P[min(i+1, len(P)-1)]-P[max(i-1, 0)]).normalized() for i in range(len(P))]
    up = Vector((0, 0, 1)); N = []; n0 = T[0].cross(up)
    if n0.length < 1e-4: n0 = T[0].cross(Vector((1, 0, 0)))
    n0.normalize(); N.append(n0)
    for i in range(1, len(P)):
        b = T[i-1].cross(T[i])
        if b.length < 1e-8: N.append(N[-1].copy()); continue
        ang = math.acos(max(-1, min(1, T[i-1].dot(T[i])))); N.append((Matrix.Rotation(ang, 3, b.normalized()) @ N[-1]).normalized())
    B = [T[i].cross(N[i]) for i in range(len(P))]
    return T, N, B

def poly_curve(name, pts, r, m, coll, res=6, flat=None):
    cu = bpy.data.curves.new(name, 'CURVE'); cu.dimensions = '3D'; cu.use_fill_caps = True
    if flat:  # rectangular-ish profile (flat ribbon cable)
        cu.bevel_mode = 'PROFILE'; cu.bevel_depth = 0
        prof = bpy.data.curves.new(name + 'prof', 'CURVE'); sp = prof.splines.new('POLY'); w, h = flat
        pts2 = []
        for k in range(24):
            a = k/24*2*math.pi; pts2.append((w/2*math.copysign(abs(math.cos(a))**.25, math.cos(a)), h/2*math.copysign(abs(math.sin(a))**.25, math.sin(a)), 0))
        sp.points.add(len(pts2)-1)
        for p, c in zip(sp.points, pts2): p.co = (*c, 1)
        sp.use_cyclic_u = True; po = bpy.data.objects.new(name + 'prof', prof); bpy.context.scene.collection.objects.link(po); po.hide_render = True; po.hide_viewport = True
        cu.bevel_mode = 'OBJECT'; cu.bevel_object = po
    else:
        cu.bevel_depth = r; cu.bevel_resolution = 4
    cu.resolution_u = res
    sp = cu.splines.new('BEZIER'); sp.bezier_points.add(len(pts)-1)
    for bp, p in zip(sp.bezier_points, pts): bp.co = p; bp.handle_left_type = bp.handle_right_type = 'AUTO'
    o = bpy.data.objects.new(name, cu); coll.objects.link(o); o.data.materials.append(m)
    return o

# ------------------------------------------------------------------ materials
def pmat(name, col, rough, metal=0., coat=0., bump=.0, bscale=3000., aniso=0., trans=0., ior=1.45, sss=0.):
    m = bpy.data.materials.new(name); m.use_nodes = True; N = m.node_tree.nodes; L = m.node_tree.links; p = N['Principled BSDF']
    p.inputs['Base Color'].default_value = (*col, 1); p.inputs['Roughness'].default_value = rough; p.inputs['Metallic'].default_value = metal
    p.inputs['Coat Weight'].default_value = coat; p.inputs['Anisotropic'].default_value = aniso; p.inputs['Transmission Weight'].default_value = trans; p.inputs['IOR'].default_value = ior
    if sss: p.inputs['Subsurface Weight'].default_value = sss
    if bump:
        nz = N.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = bscale; nz.inputs['Detail'].default_value = 6
        b = N.new('ShaderNodeBump'); b.inputs['Strength'].default_value = bump; b.inputs['Distance'].default_value = .0003
        L.new(nz.outputs['Fac'], b.inputs['Height']); L.new(b.outputs['Normal'], p.inputs['Normal'])
        # roughness variation (handling marks)
        nr = N.new('ShaderNodeTexNoise'); nr.inputs['Scale'].default_value = bscale/40
        mr = N.new('ShaderNodeMapRange'); mr.inputs['To Min'].default_value = rough*.8; mr.inputs['To Max'].default_value = min(1, rough*1.25)
        L.new(nr.outputs['Fac'], mr.inputs['Value']); L.new(mr.outputs['Result'], p.inputs['Roughness'])
    return m

MAT = {}
def braid(name, col=(.02, .02, .022), period=1.6):
    m = bpy.data.materials.new(name); m.use_nodes = True; N = m.node_tree.nodes; L = m.node_tree.links; p = N['Principled BSDF']
    tc = N.new('ShaderNodeTexCoord'); hs = []
    for ax in ((1, 1, 0), (1, -1, 0), (0, 1, 1)):
        mp = N.new('ShaderNodeMapping'); mp.inputs['Rotation'].default_value = (ax[2]*.7, ax[1]*.7, ax[0]*.6)
        L.new(tc.outputs['Object'], mp.inputs['Vector'])
        w = N.new('ShaderNodeTexWave'); w.inputs['Scale'].default_value = 1/(period*MM); w.inputs['Distortion'].default_value = .4
        L.new(mp.outputs['Vector'], w.inputs['Vector']); hs.append(w)
    m1 = N.new('ShaderNodeMath'); m1.operation = 'MULTIPLY'; L.new(hs[0].outputs['Fac'], m1.inputs[0]); L.new(hs[1].outputs['Fac'], m1.inputs[1])
    m2 = N.new('ShaderNodeMath'); m2.operation = 'ADD'; L.new(m1.outputs[0], m2.inputs[0]); L.new(hs[2].outputs['Fac'], m2.inputs[1]); m2.inputs[1].default_value = 0
    b = N.new('ShaderNodeBump'); b.inputs['Strength'].default_value = .35; b.inputs['Distance'].default_value = .00012
    L.new(m2.outputs[0], b.inputs['Height']); L.new(b.outputs['Normal'], p.inputs['Normal'])
    cr = N.new('ShaderNodeMapRange'); cr.inputs['To Min'].default_value = .32; cr.inputs['To Max'].default_value = .55
    L.new(m2.outputs[0], cr.inputs['Value']); L.new(cr.outputs['Result'], p.inputs['Roughness'])
    mx = N.new('ShaderNodeMix'); mx.data_type = 'RGBA'; L.new(m1.outputs[0], mx.inputs['Factor'])
    mx.inputs[6].default_value = (*col, 1); mx.inputs[7].default_value = (col[0]*2.5 + .008, col[1]*2.5 + .008, col[2]*2.5 + .01, 1)
    L.new(mx.outputs[2], p.inputs['Base Color']); p.inputs['Sheen Weight'].default_value = .06
    return m

def mats():
    if MAT: return MAT
    MAT['pvc_black'] = pmat('pvc_black', (.012, .012, .013), .38, coat=.15, bump=.06, bscale=4000)
    MAT['molded'] = pmat('molded_black', (.016, .016, .017), .5, bump=.12, bscale=2500)
    MAT['nickel'] = pmat('nickel_blade', (.78, .76, .72), .22, 1.)
    MAT['brass'] = pmat('brass_blade', (.83, .69, .42), .28, 1.)
    MAT['tin'] = pmat('tin', (.8, .8, .8), .3, 1.)
    MAT['gold'] = pmat('gold', (1., .78, .38), .2, 1.)
    MAT['nylon_nat'] = pmat('nylon_white', (.84, .82, .76), .45, sss=.05)  # Mini-Fit natural nylon
    MAT['nylon_blk'] = pmat('nylon_black', (.02, .02, .02), .42)
    MAT['clear'] = pmat('rj45_clear', (.95, .95, .95), .08, trans=1., ior=1.5)
    MAT['cat6'] = pmat('cat6_yellow', (.78, .6, .04), .42, coat=.1, bump=.05, bscale=4000)
    MAT['boot'] = pmat('boot_yellow', (.75, .58, .05), .5)
    MAT['sata_red'] = pmat('sata_red', (.45, .02, .015), .35, coat=.2)
    MAT['usb_blue'] = pmat('usb_blue', (.02, .07, .35), .4)
    WIRE = {'orange': (.8, .25, .02), 'black': (.012, .012, .012), 'red': (.55, .02, .015), 'yellow': (.85, .68, .02), 'gray': (.35, .35, .35),
            'purple': (.25, .04, .4), 'blue': (.02, .1, .55), 'green': (.03, .3, .06), 'white': (.8, .8, .78), 'brown': (.2, .09, .03)}
    for k, c in WIRE.items(): MAT['w_' + k] = pmat('wire_' + k, c, .3, coat=.25)
    return MAT

# ------------------------------------------------------------------ helpers
def _obj_from_ops(name, m, coll):
    o = bpy.context.object; o.name = name; o.data.materials.clear(); o.data.materials.append(m)
    for c in list(o.users_collection): c.objects.unlink(o)
    coll.objects.link(o); return o

def rbox(name, size, loc, m, coll, bev=.5*MM, seg=3):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc); o = _obj_from_ops(name, m, coll); o.scale = size
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    if bev:
        b = o.modifiers.new('b', 'BEVEL'); b.width = bev; b.segments = seg; b.limit_method = 'ANGLE'
        for p in o.data.polygons: p.use_smooth = True
        o.modifiers.new('wn', 'WEIGHTED_NORMAL').keep_sharp = True
    return o

def rcyl(name, r, h, loc, m, coll, rot=(0, 0, 0), v=32, bev=.2*MM, r2=None):
    if r2 is None: bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=h, location=loc, rotation=rot, vertices=v)
    else: bpy.ops.mesh.primitive_cone_add(radius1=r, radius2=r2, depth=h, location=loc, rotation=rot, vertices=v)
    o = _obj_from_ops(name, m, coll); bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    if bev:
        b = o.modifiers.new('b', 'BEVEL'); b.width = bev; b.segments = 2; b.limit_method = 'ANGLE'
    for p in o.data.polygons: p.use_smooth = True
    o.modifiers.new('wn', 'WEIGHTED_NORMAL').keep_sharp = True
    return o

def cut(o, cutter):
    md = o.modifiers.new('cut', 'BOOLEAN'); md.object = cutter; md.solver = 'EXACT'; o.modifiers.move(len(o.modifiers)-1, 0)
    bpy.context.view_layer.objects.active = o; bpy.ops.object.modifier_apply(modifier='cut'); bpy.data.objects.remove(cutter)

def group(name, parts, coll, matrix):
    e = bpy.data.objects.new(name, None); coll.objects.link(e)
    for p in parts: p.parent = e
    e.matrix_world = matrix; return e

def place(loc, mate_dir, up):
    """matrix whose local -Z points along mate_dir (the way the pins point) and local +Y along up"""
    z = -Vector(mate_dir).normalized(); y = Vector(up).normalized(); y = (y - z*y.dot(z)).normalized(); x = y.cross(z)
    M = Matrix((x, y, z)).transposed().to_4x4(); M.translation = Vector(loc); return M

# ------------------------------------------------------------------ NEMA 5-15P straight molded plug
def nema515p(name, coll, M):
    """local: face at z=0, blades along -z, cord exits +z. blades separated on x, ground pin on -y."""
    m = mats(); parts = []
    W, H, D = 31*MM, 30*MM, 24*MM
    body = rbox(name + '_body', (W, H, D), (0, -2*MM, D/2), m['molded'], coll, bev=3.5*MM, seg=5); parts.append(body)
    # face recess ring + parting line
    parts.append(rbox(name + '_part', (W + .25*MM, H + .25*MM, .5*MM), (0, -2*MM, 15*MM), m['molded'], coll, bev=.2*MM))
    # grip ribs on both broad sides
    for sx in (-1, 1):
        for k in range(5):
            parts.append(rbox(name + '_rib', (.8*MM, 18*MM, 1.4*MM), (sx*(W/2 + .2*MM), -2*MM, 7*MM + k*2.6*MM), m['molded'], coll, bev=.3*MM))
    # strain relief (stepped taper) to 7.4 mm cord
    parts.append(rcyl(name + '_relief', 6.0*MM, 22*MM, (0, -2*MM, D + 11*MM), m['molded'], coll, r2=4.2*MM, v=48, bev=.6*MM))
    for k in range(4):
        parts.append(rcyl(name + '_ring', (5.6 - k*.4)*MM, 1.2*MM, (0, -2*MM, D + 4*MM + k*4.5*MM), m['molded'], coll, v=48, bev=.4*MM))
    # blades: 6.35 wide (along y), 1.5 thick (along x), 16.5 long, 12.7 apart, 3.2 mm hole
    for sx, w in ((-1, 6.35), (1, 7.9)):  # hot, wider neutral (polarised)
        bl = rbox(name + '_blade', (1.5*MM, w*MM, 16.5*MM), (sx*6.35*MM, 3.5*MM, -8.25*MM), m['nickel'], coll, bev=.25*MM, seg=2)
        hole = rcyl('h', 1.6*MM, 4*MM, (sx*6.35*MM, 3.5*MM, -12.5*MM), m['nickel'], coll, rot=(0, math.pi/2, 0), bev=0)
        cut(bl, hole); parts.append(bl)
    # ground pin: 4.76 dia, 19.7 long, 11.9 below blade centres, rounded tip
    parts.append(rcyl(name + '_gnd', 2.38*MM, 18.5*MM, (0, 3.5*MM - 11.9*MM, -9.25*MM), m['brass'], coll, v=32, bev=.3*MM))
    bpy.ops.mesh.primitive_uv_sphere_add(radius=2.38*MM, location=(0, 3.5*MM - 11.9*MM, -18.5*MM), segments=24, ring_count=12)
    tip = _obj_from_ops(name + '_gtip', m['brass'], coll); [setattr(p, 'use_smooth', True) for p in tip.data.polygons]; parts.append(tip)
    # moulded rating text on a side
    cu = bpy.data.curves.new(name + '_txt', 'FONT'); cu.body = '15A 125V'; cu.size = 3*MM; cu.extrude = .15*MM; cu.align_x = 'CENTER'
    t = bpy.data.objects.new(name + '_txt', cu); coll.objects.link(t); t.data.materials.append(m['molded'])
    t.location = (0, -2*MM - H/2 - .05*MM, 12*MM); t.rotation_euler = (math.pi/2, 0, 0); parts.append(t)
    g = group(name, parts, coll, M)
    exit_pt = M @ Vector((0, -2*MM, D + 22*MM)); exit_dir = (M.to_3x3() @ Vector((0, 0, 1))).normalized()
    return g, exit_pt, exit_dir

# ------------------------------------------------------------------ IEC C13 connector (into C14 inlet)
def c13(name, coll, M):
    """local: mating face at z=0 (enters inlet along -z), cord exits +z"""
    m = mats(); parts = []
    W, H, D = 26.5*MM, 19.5*MM, 36*MM
    parts.append(rbox(name + '_body', (W, H, D), (0, 0, D/2), m['molded'], coll, bev=2.5*MM, seg=4))
    # the C13 insert (enters the inlet), chamfered top corners
    ins = rbox(name + '_insert', (24.0*MM, 15.6*MM, 9*MM), (0, 0, -4.5*MM), m['molded'], coll, bev=1*MM)
    for sx in (-1, 1):
        ch = rbox('ch', (8*MM, 8*MM, 14*MM), (sx*12*MM, 7.8*MM, -4.5*MM), m['molded'], coll, bev=0)
        ch.rotation_euler = (0, 0, math.radians(45)); cut(ins, ch)
    parts.append(ins)
    for sx in (-1, 1):
        for k in range(4):
            parts.append(rbox(name + '_grip', (.9*MM, 14*MM, 1.4*MM), (sx*(W/2 + .2*MM), 0, 10*MM + k*3*MM), m['molded'], coll, bev=.3*MM))
    parts.append(rcyl(name + '_relief', 6.2*MM, 24*MM, (0, 0, D + 12*MM), m['molded'], coll, r2=4.1*MM, v=48, bev=.6*MM))
    for k in range(4):
        parts.append(rcyl(name + '_ring', (5.8 - k*.45)*MM, 1.2*MM, (0, 0, D + 4*MM + k*5*MM), m['molded'], coll, v=48, bev=.4*MM))
    g = group(name, parts, coll, M)
    return g, M @ Vector((0, 0, D + 24*MM)), (M.to_3x3() @ Vector((0, 0, 1))).normalized()

def c14_inlet(name, coll, M, panel_mat):
    """PSU inlet: local face at z=0 facing +z"""
    m = mats(); parts = []
    fr = rbox(name + '_frame', (31*MM, 24*MM, 3*MM), (0, 0, -1.5*MM), m['molded'], coll, bev=.8*MM)
    hole = rbox('h', (24.4*MM, 16*MM, 10*MM), (0, 0, 0), m['molded'], coll, bev=0); cut(fr, hole); parts.append(fr)
    parts.append(rbox(name + '_back', (24.4*MM, 16*MM, 1*MM), (0, 0, -9*MM), m['molded'], coll, bev=0))
    return group(name, parts, coll, M)

# ------------------------------------------------------------------ Mini-Fit Jr style power connectors (ATX 24, PCIe 8)
ATX_ROW1 = ['orange', 'orange', 'black', 'red', 'black', 'red', 'black', 'gray', 'purple', 'yellow', 'yellow', 'orange']
ATX_ROW2 = ['orange', 'blue', 'black', 'green', 'black', 'black', 'black', None, 'red', 'red', 'red', 'black']

def minifit(name, coll, M, rows, pitch=4.2*MM, latch=True):
    """local: mating face at z=0 (pins go -z into header), wires exit +z. cols along x, 2 rows along y.
    returns group and list of (wire_exit_point, colour) in world space"""
    m = mats(); parts = []
    ncol = len(rows[0]); Lx = ncol*pitch + 1.2*MM; Wy = 2*pitch + 1.8*MM; Hz = 13.5*MM
    body = rbox(name + '_body', (Lx, Wy, Hz), (0, 0, Hz/2), m['nylon_blk'], coll, bev=.35*MM)
    parts.append(body)
    # wire cavities on top (dark square holes)
    void = pmat(name + 'void', (0, 0, 0), .9)
    exits = []
    for r_, row in enumerate(rows):
        for c_, col in enumerate(row):
            x = (c_ - (ncol-1)/2)*pitch; y = (r_ - .5)*pitch
            parts.append(rbox(name + '_cav', (3.2*MM, 3.2*MM, .3*MM), (x, y, Hz + .05*MM), void, coll, bev=0))
            if col: exits.append((M @ Vector((x, y, Hz)), col))
    if latch:
        parts.append(rbox(name + '_latch', (4.6*MM, 3.2*MM, 10*MM), (0, -Wy/2 - 1.4*MM, 8.5*MM), m['nylon_blk'], coll, bev=.3*MM))
        parts.append(rbox(name + '_latchhook', (4.6*MM, 1.6*MM, 2*MM), (0, -Wy/2 - .6*MM, 3*MM), m['nylon_blk'], coll, bev=.2*MM))
    g = group(name, parts, coll, M)
    return g, exits

def minifit_header(name, coll, M, ncol, pitch=4.2*MM):
    m = mats(); Lx = ncol*pitch + 3*MM; Wy = 2*pitch + 3.4*MM
    sh = rbox(name, (Lx, Wy, 9.5*MM), (0, 0, -4.75*MM), m['nylon_blk'], coll, bev=.4*MM)
    hole = rbox('h', (Lx - 1.8*MM, Wy - 1.8*MM, 9*MM), (0, 0, -1*MM), m['nylon_blk'], coll, bev=0); cut(sh, hole)
    return group(name + 'g', [sh], coll, M)

def wire_bundle(name, coll, exits, path_fn, r=1.2*MM, tight=2.45*MM, seed=3, lead=14*MM):
    """exits: list of (point, colour). path_fn(i) not used; centreline path given by path_fn list of points."""
    m = mats(); rnd = random.Random(seed)
    P = path_fn; T, N, B = frames(P)
    c0 = sum((e[0] for e in exits), Vector())/len(exits)
    # local offsets of each wire relative to connector centre, expressed in the first frame
    offs = [((e[0]-c0).dot(N[0]), (e[0]-c0).dot(B[0])) for e in exits]
    # target tight arrangement: same order, packed into a 2-row ribbon then a rounder bundle
    ncol = max(1, len(exits)//2)
    objs = []
    cum = [0.]
    for i in range(1, len(P)): cum.append(cum[-1] + (P[i]-P[i-1]).length)
    for wi, ((ou, ov), (_, col)) in enumerate(zip(offs, exits)):
        ph = rnd.uniform(0, 6.28); amp = rnd.uniform(.1, .35)*MM
        pts = []
        for i in range(len(P)):
            s = cum[i]; t = min(1, s/lead)
            k = 1 - t*(1 - tight/4.2)  # squeeze
            wob = amp*math.sin(s*90 + ph)*t
            pts.append(P[i] + N[i]*(ou*k + wob) + B[i]*(ov*k*(1 - .25*t)))
        objs.append(poly_curve(f'{name}_{wi}', pts, r, m['w_' + col], coll, res=4))
    return objs

# ------------------------------------------------------------------ SATA
def sata_power(name, coll, M):
    m = mats(); parts = []
    parts.append(rbox(name + '_body', (21.3*MM, 5.6*MM, 12*MM), (0, 0, 6*MM), m['nylon_blk'], coll, bev=.4*MM))
    parts.append(rbox(name + '_key', (3*MM, 2*MM, 10*MM), (-11*MM, 1.5*MM, 6*MM), m['nylon_blk'], coll, bev=.3*MM))
    g = group(name, parts, coll, M); exits = []
    for i, col in enumerate(['yellow', 'black', 'red', 'black', 'orange']):
        exits.append((M @ Vector(((i - 2)*3.6*MM, 0, 12*MM)), col))
    return g, exits

def sata_data(name, coll, M):
    """L-free straight SATA data plug; local mating -z; cable exits +z as flat ribbon 8.0 x 1.6 mm"""
    m = mats(); parts = []
    parts.append(rbox(name + '_body', (12.6*MM, 6.2*MM, 13*MM), (0, 0, 6.5*MM), m['sata_red'], coll, bev=.5*MM))
    parts.append(rbox(name + '_clip', (4*MM, .4*MM, 9*MM), (0, 3.3*MM, 6*MM), m['tin'], coll, bev=.1*MM))
    g = group(name, parts, coll, M)
    return g, M @ Vector((0, 0, 13*MM)), (M.to_3x3() @ Vector((0, 0, 1))).normalized()

# ------------------------------------------------------------------ RJ45 + boot
def rj45(name, coll, M):
    """local: contacts on +y face, mating -z, cable exits +z"""
    m = mats(); parts = []
    body = rbox(name + '_body', (11.7*MM, 8.0*MM, 21*MM), (0, 0, 10.5*MM - 4*MM), m['clear'], coll, bev=.5*MM)
    parts.append(body)
    for i in range(8):
        parts.append(rbox(name + '_pin', (.35*MM, 1.2*MM, 3*MM), ((i - 3.5)*1.02*MM, 3.6*MM, -2*MM), m['gold'], coll, bev=.05*MM))
    # coloured conductors inside the clear body (T568B)
    cols = ['white', 'orange', 'white', 'blue', 'white', 'green', 'white', 'brown']
    for i, c in enumerate(cols):
        parts.append(rbox(name + '_cond', (1.0*MM, 1.0*MM, 13*MM), ((i - 3.5)*1.02*MM, 1.5*MM, 6*MM), m['w_' + c], coll, bev=.3*MM))
    # latch
    lt = rbox(name + '_latch', (6.3*MM, 1.2*MM, 14*MM), (0, -4.6*MM, 9*MM), m['clear'], coll, bev=.3*MM)
    lt.rotation_euler = (math.radians(-8), 0, 0); parts.append(lt)
    # snagless boot to 6.1 mm cable
    parts.append(rbox(name + '_boot', (13*MM, 10*MM, 10*MM), (0, -.6*MM, 19*MM), m['boot'], coll, bev=2*MM, seg=4))
    parts.append(rcyl(name + '_bootcone', 5.2*MM, 14*MM, (0, 0, 31*MM), m['boot'], coll, r2=3.3*MM, v=40, bev=.5*MM))
    g = group(name, parts, coll, M)
    return g, M @ Vector((0, 0, 38*MM)), (M.to_3x3() @ Vector((0, 0, 1))).normalized()

def cable(name, coll, path, r, m, env, **kw):
    P = relax(path, r, env, **kw)
    return poly_curve(name, P, r, m, coll, res=3), P

def catmull(pts, k=8):
    pts = [Vector(p) for p in pts]; out = []
    for i in range(len(pts)-1):
        p0 = pts[max(i-1, 0)]; p1 = pts[i]; p2 = pts[i+1]; p3 = pts[min(i+2, len(pts)-1)]
        for s in range(k):
            t = s/k; t2 = t*t; t3 = t2*t
            out.append(.5*((2*p1) + (-p0+p2)*t + (2*p0-5*p1+4*p2-p3)*t2 + (-p0+3*p1-3*p2+p3)*t3))
    out.append(pts[-1]); return out

def drape(path, r, env, h=.015, iters=3000, ell=.05, bend=.06, pin_len=(.012, .012), slack=1.0, **_):
    """Quasi-static stiff cord. Solved on a coarse chain (spacing h) with biharmonic bending, so the
    sag length scale ell = (bend*h^4/sag)^(1/3) matches a real cord (SJT ~5 cm), then densified."""
    G = catmull(path); _, L = resample(G, 2); n = max(12, int(L/h) + 1)
    P, L = resample(G, n); rest = L*slack/(n-1); sag = bend*rest**4/ell**3
    ps = max(2, int(round(pin_len[0]/rest)) + 1); pe = max(2, int(round(pin_len[1]/rest)) + 1)
    free = list(range(ps, n-pe))
    def collide(Pl, i):
        p = Pl[i]; gz = env.ground(p.x, p.y) + r
        if p.z < gz: p.z = gz
        for (x0, y0, z0, x1, y1, z1) in env.boxes:
            if x0-r < p.x < x1+r and y0-r < p.y < y1+r and z0-r < p.z < z1+r:
                opts = [(p.x-(x0-r), 0), ((x1+r)-p.x, 1), (p.y-(y0-r), 2), ((y1+r)-p.y, 3), ((z1+r)-p.z, 5)]
                dd, k = min(opts)
                if k == 0: p.x = x0-r
                elif k == 1: p.x = x1+r
                elif k == 2: p.y = y0-r
                elif k == 3: p.y = y1+r
                else: p.z = z1+r
    for it in range(iters):
        for i in free: P[i].z -= sag
        Q = [p.copy() for p in P]
        for i in free:
            a = Q[i-2] if i >= 2 else Q[i-1]; b = Q[i+2] if i+2 < n else Q[i+1]
            P[i] = P[i] - (a - 4*Q[i-1] + 6*Q[i] - 4*Q[i+1] + b)*bend
        for _ in range(4):
            for i in range(n-1):
                d = P[i+1]-P[i]; l = d.length or 1e-9; c = d*((l-rest)/l*.5)
                fi, fj = ps <= i < n-pe, ps <= i+1 < n-pe
                if fi and fj: P[i] += c; P[i+1] -= c
                elif fi: P[i] += 2*c
                elif fj: P[i+1] -= 2*c
            for i in free: collide(P, i)
    D, _ = resample(catmull(P, 6), (n-1)*6 + 1)
    for i in range(len(D)): 
        if 6*ps <= i < len(D) - 6*pe: collide(D, i)
    return D

def cord(name, coll, path, r, m, env, **kw):
    P = drape(path, r, env, **kw)
    print('CORD', name, 'guide', [tuple(round(c, 3) for c in Vector(p)) for p in path], 'maxz', round(max(p.z for p in P), 3), 'at', tuple(round(c,3) for c in max(P, key=lambda p: p.z if p.z < .3 else -1)))
    return poly_curve(name, P, r, m, coll, res=3), P
