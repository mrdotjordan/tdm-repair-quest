# ===== interior modelled on reference products (spliced into scene.py) =====
# Motherboard: ASUS PRIME Z390-A (ATX 305 x 244 mm), layout measured from a rectified Commons photo
#   (File:ASUS PRIME Z390-A 20190601.jpg, Solomon203, CC BY-SA 4.0). Brand marks blurred.
# PSU: be quiet! Straight Power 12 1200W (180 x 86 x 150 mm, fully modular, sleeved cables), faces textured
#   from Commons product photos (PantheraLeo1359531, CC BY 4.0). Brand marks blurred.
# CPU cooler: tower cooler sized to Cooler Master Hyper 212 spec (120 x 79.6 x 158.8 mm, 4 heat pipes).
# RAM: DDR4 DIMM 133.35 x 34.1 mm heat-spreader modules in slots A2 and B2.
import sys as _sys
_sys.path.insert(0, '/tmp/b3d')
import importlib, cables as CB
importlib.reload(CB)
MM = .001
CI = col('tower_inside')
BU0, BV0, ZB = X0 + .015, Y1 - .02, z0 + .016          # board I/O edge (x), top edge (y), PCB top (z)
def B(u, v, h=0.): return (BU0 + u*MM, BV0 - v*MM, ZB + h*MM)
def bb(name, u0, v0, u1, v1, h, m, z0_=0., bev=.4*MM, seg=2):
    return box(name, ((u1 - u0)*MM, (v1 - v0)*MM, h*MM), (BU0 + (u0 + u1)/2*MM, BV0 - (v0 + v1)/2*MM, ZB + (z0_ + h/2)*MM), m, bev=bev, seg=seg)

# photo-projected material: maps the rectified board photo by world XY onto any top face
def photo_mat(name, rough=.45, metal=0., bump=.15):
    m = bpy.data.materials.new(name); N, L = nodes(m); p = N['Principled BSDF']
    g = N.new('ShaderNodeNewGeometry'); mp = N.new('ShaderNodeMapping'); mp.vector_type = 'POINT'
    mp.inputs['Scale'].default_value = (1/.244, 1/.305, 1); mp.inputs['Location'].default_value = (-BU0/.244, -(BV0 - .305)/.305, 0)
    ti = N.new('ShaderNodeTexImage'); ti.image = bpy.data.images.load(T + 'mobo_pcb.jpg'); ti.extension = 'EXTEND'
    L.new(g.outputs['Position'], mp.inputs['Vector']); L.new(mp.outputs['Vector'], ti.inputs['Vector'])
    L.new(ti.outputs['Color'], p.inputs['Base Color']); p.inputs['Roughness'].default_value = rough; p.inputs['Metallic'].default_value = metal
    if bump:
        bm_ = N.new('ShaderNodeBump'); bm_.inputs['Strength'].default_value = bump; bm_.inputs['Distance'].default_value = .0002
        L.new(ti.outputs['Color'], bm_.inputs['Height']); L.new(bm_.outputs['Normal'], p.inputs['Normal'])
    return m
PCBM = photo_mat('pcb_photo', .42)
# PCB (1.6 mm) on 9 standoffs
pcb = box('mobo', (.244, .305, .0016), (BU0 + .122, BV0 - .1525, ZB - .0008), PCBM, bev=.0003)
for (u, v) in [(6, 10), (148, 6), (237, 4), (157, 173), (237, 173), (8, 292), (157, 292), (237, 292), (75, 173)]:
    cyl('standoff', .0028, .0062, (BU0 + u*MM, BV0 - v*MM, ZB - .0047), M['brass'], v=6, bev=0)
    cyl('mbscrew', .0039, .0018, (BU0 + u*MM, BV0 - v*MM, ZB + .0009), M['zinc'], v=24, bev=.0004)
white = mat('cover_white', (.82, .82, .8), .38, bump=.05, bscale=1500)
silver = mat('hs_silver', (.62, .63, .65), .3, 1., bump=.05, bscale=2500)
gunmetal = mat('hs_gun', (.22, .23, .25), .35, .9, bump=.05, bscale=2500)
blk = mat('slot_black', (.015, .015, .016), .42)
gray = mat('slot_gray', (.36, .37, .39), .42)
# rear I/O cover (white shroud) and the holographic insert
bb('io_cover', 0, 2, 40, 118, 38, white, bev=2*MM, seg=3)
bb('io_cover_lower', 0, 118, 24, 166, 30, white, bev=2*MM, seg=3)
bb('io_insert', 3, 28, 30, 105, .6, mat('holo', (.55, .58, .5), .25, .7, bump=.4, bscale=900), z0_=38, bev=.3*MM)
bb('audio_cover', 0, 170, 15, 292, 9, white, bev=1.5*MM)
# VRM heat sinks
bb('vrm_left', 24, 10, 52, 108, 30, silver, bev=1*MM)
for k in range(9):
    bb('vrm_left_slot', 23, 16 + k*10, 53, 19 + k*10, 1, mat('slotdark', (.05, .05, .05), .6), z0_=29.6, bev=0)
bb('vrm_top', 54, 1, 133, 30, 24, gunmetal, bev=1*MM)
for k in range(4):
    bb('vrm_top_fin', 64 + k*17, 2, 72 + k*17, 29, 4, silver, z0_=24, bev=.5*MM)
# chokes and solid capacitors around the socket
chk = mat('choke', (.25, .25, .27), .5, .3)
for k in range(7): bb('choke', 56, 33 + k*10, 63, 40 + k*10, 5, chk, bev=.4*MM)
for k in range(6): bb('choke_t', 66 + k*10, 33, 73 + k*10, 40, 5, chk, bev=.4*MM)
capm = mat('polycap', (.05, .05, .06), .35, .6)
for (u, v) in [(68, 46), (68, 56), (68, 66), (68, 76), (68, 86), (68, 96), (68, 106), (78, 44), (88, 44), (98, 130), (108, 130), (118, 130), (128, 130)]:
    cyl('cap', 2.7*MM, 7*MM, B(u, v, 3.5), capm, v=20, bev=.4*MM)
# LGA1151 socket retention frame + lever
bb('socket_frame', 96, 62, 141, 122, 2.2, silver, bev=.3*MM)
bb('socket_body', 100, 70, 137, 115, 3.2, mat('socketbody', (.08, .08, .08), .4), bev=.3*MM)
tube('socket_lever', [B(145, 64, 3), B(147, 90, 3), B(146, 122, 3), B(140, 126, 3)], .0009, silver)
# DIMM slots (A1 A2 B1 B2) and two DDR4 modules in A2/B2
for u, m_ in [(184, blk), (193.5, gray), (205, blk), (214.5, gray)]:
    bb('dimm_slot', u - 3.2, 3, u + 3.2, 148, 7, m_, bev=.3*MM)
    for v in (1, 150):
        bb('dimm_latch', u - 3, v - 2, u + 3, v + 2, 10, m_, bev=.4*MM)
ramm = mat('ram_spreader', (.025, .025, .028), .32, .7, bump=.05)
for u in (193.5, 214.5):
    bb('ram', u - 3.4, 8.3, u + 3.4, 141.7, 34.1, ramm, z0_=4, bev=.6*MM)
    pl_ = plane('ram_label', (.0055, .1), (BU0 + u*MM, BV0 - 75*MM, ZB + 38.15*MM), imgmat('ramlab', T + 'ram.png', .5))
# 24-pin ATX header, EPS 8-pin header (Mini-Fit Jr shrouded)
HDR24 = CB.minifit_header('atx24_hdr', CI, CB.place(B(234, 94, 9.5), (0, 0, -1), (1, 0, 0)), 12)
HDR8 = CB.minifit_header('eps8_hdr', CI, CB.place(B(37, 7, 9.5), (0, 0, -1), (0, 1, 0)), 4)
# PCIe slots: x16 (armoured) and x1
for v, ln, m_ in [(189.5, 89, silver), (246, 89, blk), (286, 89, blk)]:
    bb('pcie_x16', 26.5, v - 3.8, 26.5 + ln, v + 3.8, 11, m_, bev=.4*MM)
    bb('pcie_latch', 26.5 + ln, v - 3.3, 26.5 + ln + 9, v + 3.3, 9, blk, bev=.4*MM)
for v in (167, 227, 265):
    bb('pcie_x1', 26.5, v - 3.8, 52, v + 3.8, 11, blk, bev=.4*MM)
# chipset and M.2 heat sinks (top faces carry the photographed artwork)
PHT = photo_mat('hs_photo', .35, .3, bump=.05)
bb('chipset_hs', 152, 182, 228, 255, 9, PHT, bev=1.5*MM, seg=3)
bb('m2_hs', 86, 256, 218, 276, 7, PHT, bev=1*MM, seg=3)
# CMOS battery (CR2032 in holder), audio capacitors, SATA ports
cyl('cmos_holder', 11*MM, 2*MM, B(73, 213, 1), blk, v=48)
cyl('cmos', 10*MM, 3.2*MM, B(73, 213, 3.6), M['steel'], v=48, bev=.4*MM)
goldcap = mat('audiocap', (.75, .6, .15), .35, .6)
for (u, v) in [(16, 282), (24, 282), (16, 290), (24, 290), (16, 298), (24, 298)]:
    cyl('audio_cap', 3.15*MM, 11*MM, B(u, v, 5.5), goldcap, v=24, bev=.5*MM)
for k in range(3):
    bb('sata_stack', 229, 182 + k*18, 244, 196 + k*18, 13.6, blk, bev=.4*MM)
# --- CPU cooler: Hyper 212 class tower, fan on the +x face blowing toward the rear I/O
CXc_, CYc_ = BU0 + 117.5*MM, BV0 - 92*MM
finm = M['alu']
for i in range(45):
    box('fin', (.0004, .120, .110), (CXc_ - .0255 + i*.00116, CYc_, ZB + .0488 + .055), finm, bev=0)
box('cooler_base', (.04, .04, .012), (CXc_, CYc_, ZB + .0042 + .006), M['copper'], bev=.001)
box('cooler_cap', (.054, .122, .006), (CXc_, CYc_, ZB + .1588 - .003), mat('cooler_top', (.02, .02, .022), .3, .5, coat=.4), bev=.0015)
for k in range(4):
    for dv in (-.045, .045):
        cyl('heatpipe', .003, .145, (CXc_ - .012 + k*.008, CYc_ + dv, ZB + .085), M['copper'], v=16, bev=0)
fan('cpufan', (CXc_ + .0255 + .0125, CYc_, ZB + .0488 + .055), .12, 'x', M['blackplastic'], M['fan'])
# --- GPU (generic 2-slot dual-fan card, 242 x 112 x 40 mm: no reference product, flagged)
GY = BV0 - 189.5*MM - .0035
gpu_sh = mat('gpushroud', (.04, .04, .045), .35, .4, bump=.05)
GL, GH = .242, .112
GX0 = BU0 - .012
box('gpu_pcb', (GL, .0016, GH - .01), (GX0 + GL/2, GY, ZB + .011 + (GH - .01)/2), mat('gpupcb', (.03, .05, .04), .4), bev=0)
box('gpu_backplate', (GL, .002, GH - .006), (GX0 + GL/2, GY + .003, ZB + .011 + (GH - .006)/2), mat('backplate', (.12, .12, .13), .35, 1., bump=.05), bev=.0008)
box('gpu_shroud', (GL, .034, GH), (GX0 + GL/2, GY - .019, ZB + .011 + GH/2), gpu_sh, bev=.004)
for i in range(38):
    box('gpufin', (.0005, .026, GH - .012), (GX0 + .01 + i*.0058, GY - .017, ZB + .011 + GH/2), M['alu'], bev=0)
box('gpu_shroud_top', (GL, .034, .005), (GX0 + GL/2, GY - .019, ZB + .011 + GH - .0025), gpu_sh, bev=.0015)
for fx in (-.06, .06):
    fan('gpufan', (GX0 + GL/2 + fx, GY - .037, ZB + .011 + GH/2), .09, 'y', gpu_sh, M['fan'], depth=.006)
box('gpu_bracket', (.0012, .04, .12), (BU0 - .014, GY - .012, ZB + .06), M['zinc'], bev=.0003)
GPU_PWR = (GX0 + GL - .03, GY - .006, ZB + .011 + GH)   # 8-pin socket on the top edge
CB.minifit_header('gpu_pwr_hdr', CI, CB.place((GPU_PWR[0], GPU_PWR[1], GPU_PWR[2] + .0045), (0, 0, -1), (0, 1, 0)), 4)

# --- PSU: be quiet! Straight Power 12 1200W, 180 (x) x 86 (y) x 150 (z) mm, bottom-rear, label side up
PX0, PX1, PY0, PY1, PZ0, PZ1 = X0 + .001, X0 + .181, Y0 + .003, Y0 + .089, z0 + .03, z0 + .18
box('psu_body', (.18 - .001, .086 - .001, .15 - .001), ((PX0 + PX1)/2, (PY0 + PY1)/2, (PZ0 + PZ1)/2), mat('psu_paint', (.015, .015, .016), .55, .2, bump=.15, bscale=3000), bev=.0015)
def quad(name, corners, img, rough=.5, metal=.0):
    me = bpy.data.meshes.new(name); bm = bmesh.new(); vs = [bm.verts.new(c) for c in corners]; f = bm.faces.new(vs)
    uv = bm.loops.layers.uv.new()
    for lp, t in zip(f.loops, [(0, 0), (1, 0), (1, 1), (0, 1)]): lp[uv].uv = t
    bm.to_mesh(me); o = bpy.data.objects.new(name, me); S.collection.objects.link(o); link(o)
    o.data.materials.append(imgmat(name + 'm', T + img, rough, metal, bump=.08)); return o
e = .0002
# label side (+z): u along +x (rear->front), v along +y
quad('psu_label', [(PX0, PY0, PZ1 + e), (PX1, PY0, PZ1 + e), (PX1, PY1, PZ1 + e), (PX0, PY1, PZ1 + e)], 'psu_label.jpg', .45)
# rear (-x), seen from outside: photo left = low z
quad('psu_rear', [(PX0 - e, PY0, PZ0), (PX0 - e, PY0, PZ1), (PX0 - e, PY1, PZ1), (PX0 - e, PY1, PZ0)], 'psu_rear.jpg', .5, .3)
# modular front (+x), seen from inside: photo left = high z
quad('psu_front', [(PX1 + e, PY0, PZ1), (PX1 + e, PY0, PZ0), (PX1 + e, PY1, PZ0), (PX1 + e, PY1, PZ1)], 'psu_front.jpg', .5, .2)
# fan side (-y)
quad('psu_fan', [(PX0, PY0 - e, PZ0), (PX1, PY0 - e, PZ0), (PX1, PY0 - e, PZ1), (PX0, PY0 - e, PZ1)], 'psu_fan.jpg', .45, .4)
def PF(u, v): return Vector((PX1 + .0005, PY1 - v*.086, PZ1 - u*.15))     # point on modular panel from photo coords
INLET_C = Vector((PX0 - e, PY1 - .70*.086, PZ0 + .45*.15))                 # C14 inlet centre from rear photo
# --- 2.5" SATA SSD (100 x 69.85 x 7 mm) on the floor of the case, connectors facing the PSU
SSDX, SSDY = PX1 + .02 + .05, Y0 + .05
box('ssd', (.1, .06985, .007), (SSDX, SSDY, z0 + .0075), mat('ssd', (.06, .06, .07), .35, .6, bump=.05), bev=.0012)
plane('ssd_label', (.075, .05), (SSDX + .005, SSDY, z0 + .0112), imgmat('ssdlab', T + 'ssd.png', .5))

# --- cables (sleeved, black, modular): wires near each plug, mesh sleeve between
sleevem = CB.braid('mesh_sleeve', (.008, .008, .009), .8)
def bez(points, n=60):
    # Catmull-Rom resample through guide points
    P = [Vector(p) for p in points]; P = [P[0]] + P + [P[-1]]; out = []
    for i in range(1, len(P) - 2):
        for k in range(n // (len(points) - 1)):
            t = k / (n // (len(points) - 1)); p0, p1, p2, p3 = P[i - 1], P[i], P[i + 1], P[i + 2]
            out.append(.5*((2*p1) + (-p0 + p2)*t + (2*p0 - 5*p1 + 4*p2 - p3)*t*t + (-p0 + 3*p1 - 3*p2 + p3)*t*t*t))
    out.append(P[-2]); return out
def plugged_bundle(name, hdr_loc, ncol, up_axis, route, wire_cols, sleeve_r):
    """Mini-Fit plug seated 6 mm into a header at hdr_loc (header face), wires out +z then along route"""
    Mp = CB.place((hdr_loc[0], hdr_loc[1], hdr_loc[2] - .006), (0, 0, -1), up_axis)
    rows = [wire_cols[:ncol], wire_cols[ncol:]]
    g, exits = CB.minifit(name, CI, Mp, rows)
    top = Mp @ Vector((0, 0, .0135))
    path = bez([top, top + Vector((0, 0, .02))] + route, 90)
    CB.wire_bundle(name + '_w', CI, exits, path, r=1.2*MM, lead=12*MM)
    # mesh sleeve over the bundle after 30 mm
    cum = 0; start = 0
    for i in range(1, len(path)):
        cum += (path[i] - path[i - 1]).length
        if cum > .03: start = i; break
    CB.poly_curve(name + '_sleeve', path[start:], sleeve_r, sleevem, CI, res=3)
# 24-pin: header -> arc -> grommet behind the tray
plugged_bundle('atx24', B(234, 94, 9.5), 12, (1, 0, 0),
               [Vector((BU0 + .262, BV0 - .094, ZB + .05)), Vector((X1 - .075, BV0 - .094, z0 + .03)), Vector((X1 - .075, BV0 - .094, z0 - .01))], ['black']*24, 6.5*MM)
for gy in (BV0 - .094, BV0 - .2):
    box('grommet', (.03, .03, .004), (X1 - .075, gy, z0 + .006), mat('grommet', (.015, .015, .016), .6), bev=.004)
# EPS 8-pin: header -> top-left cut-out
plugged_bundle('eps8', B(37, 7, 9.5), 4, (0, 1, 0),
               [Vector((BU0 + .037, BV0 + .002, ZB + .04)), Vector((BU0 + .045, Y1 - .006, z0 + .02)), Vector((BU0 + .05, Y1 - .004, z0 - .01))], ['black']*8, 4.2*MM)
# PCIe 8-pin: GPU top edge -> PSU PCIe socket
pcie_end = PF(.395, .32)
plugged_bundle('pcie8', (GPU_PWR[0], GPU_PWR[1], GPU_PWR[2] + .0045), 4, (0, 1, 0),
               [Vector((GPU_PWR[0] + .025, GPU_PWR[1] - .02, GPU_PWR[2] + .012)), Vector((GPU_PWR[0] + .035, GY - .045, ZB + .07)), Vector((GPU_PWR[0] + .03, GY - .05, ZB + .02)), Vector((PX1 + .04, PY1 + .012, z0 + .03)), pcie_end + Vector((.035, 0, 0)), pcie_end], ['black']*8, 4.2*MM)
# PSU-side modular plugs (black housings seated in the sockets)
for (u, v, ncol, nm) in [(.81, .39, 12, 'mb24'), (.395, .32, 4, 'pcie'), (.2, .22, 3, 'drv')]:
    c = PF(u, v)
    CB.minifit('psu_' + nm, CI, CB.place(c + Vector((.0135, 0, 0)), (-1, 0, 0), (0, 0, 1)), [['black']*ncol, ['black']*ncol], latch=False)
# 24-pin modular end at the PSU, back behind the tray
mb = PF(.81, .39)
CB.poly_curve('atx24_psu_sleeve', bez([mb + Vector((.0135, 0, 0)), mb + Vector((.04, 0, 0)), Vector((PX1 + .05, PY1 - .02, z0 + .004)), Vector((PX1 + .06, PY1 - .01, z0 - .01))], 30), 6.5*MM, sleevem, CI)
# SATA power (drives socket -> SSD) and SATA data (SSD -> board SATA port)
dv = PF(.2, .22)
sp, sexits = CB.sata_power('sata_pwr', CI, CB.place((SSDX - .05 - .006, SSDY + .012, z0 + .0075), (1, 0, 0), (0, 0, 1)))
spath = bez([sexits[2][0], sexits[2][0] + Vector((-.012, 0, 0)), Vector((PX1 + .012, SSDY + .03, z0 + .03)), dv + Vector((.04, 0, 0)), dv + Vector((.0135, 0, 0))], 60)
CB.poly_curve('sata_pwr_cable', spath, 0, M['blackplastic'], CI, flat=(9.5*MM, 2.4*MM))
sd, sd_exit, sd_dir = CB.sata_data('sata_data', CI, CB.place((SSDX - .05 - .006, SSDY - .012, z0 + .0075), (1, 0, 0), (0, 0, 1)))
port = Vector((BU0 + .244 + .002, BV0 - .189, ZB + .007))
CB.sata_data('sata_data_b', CI, CB.place(port, (-1, 0, 0), (0, 0, 1)))
dpath = bez([sd_exit, sd_exit + sd_dir*.015, Vector((PX1 + .03, SSDY - .03, z0 + .02)), Vector((BU0 + .3, BV0 - .22, ZB + .03)), port + Vector((.03, 0, .004)), port + Vector((.013, 0, 0))], 70)
CB.poly_curve('sata_data_cable', dpath, 0, CB.mats()['sata_red'], CI, flat=(8.0*MM, 1.6*MM))
