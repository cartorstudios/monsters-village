"""Intro de cine: la cámara vuela sobre montañas, río, lagos y la aldea, y termina frente a la
Casa Real, de donde salen monstruitos apurados a trabajar. Renderiza una secuencia PNG.
uso: python3 intro_scene.py  (env: RES, SAMPLES, FSTART, FEND, STEP, OUTDIR)"""
import sys, os, math, random, time
TSTART = time.time()
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lib3d import *
import assets as A
lin = A.lin
from mathutils import Vector

RES = int(os.environ.get('RES', '1080'))
OUTDIR = os.environ.get('OUTDIR', '/home/claude/mv3d/intro/frames')
FPS = int(os.environ.get('FPS', '30'))
K = FPS / 30.0                      # los tiempos de abajo están pensados a 30 fps
F_END = int(round(330 * K))
os.makedirs(OUTDIR, exist_ok=True)
reset(); M = std_mats()
random.seed(11)

def group(builder, loc, scale=1.0, rotz=0.0, edit=None):
    before = set(bpy.data.objects)
    builder(M)
    new = [o for o in bpy.data.objects if o not in before]
    if edit: new = edit(new)
    bpy.ops.object.empty_add(location=(0, 0, 0)); e = bpy.context.object
    for o in new:
        if o.type == 'LIGHT': continue
        o.parent = e
    e.location = loc; e.scale = (scale, scale, scale); e.rotation_euler = (0, 0, rotz)
    return e

PROTOS = {}
def proto(builder):
    if builder in PROTOS: return PROTOS[builder]
    before = set(bpy.data.objects)
    builder(M)
    new = [o for o in bpy.data.objects if o not in before and o.type == 'MESH']
    bpy.ops.object.select_all(action='DESELECT')
    for o in new: o.select_set(True)
    bpy.context.view_layer.objects.active = new[0]
    bpy.ops.object.convert(target='MESH'); bpy.ops.object.join()
    p = bpy.context.object; p.hide_render = True; p.hide_viewport = True
    PROTOS[builder] = p
    return p
def inst(builder, loc, scale=1.0, rotz=0.0):
    p = proto(builder)
    o = p.copy(); o.hide_render = False; o.hide_viewport = False
    sc().collection.objects.link(o)
    o.location = loc; o.scale = (scale, scale, scale); o.rotation_euler = (0, 0, rotz)
    return o


def fcurves_of(ob):
    ad = ob.animation_data; act = ad.action
    if hasattr(act, 'fcurves'): return list(act.fcurves)
    from bpy_extras import anim_utils
    cb = anim_utils.action_get_channelbag_for_slot(act, ad.action_slot)
    return list(cb.fcurves) if cb else []

def tex_mat(name, c1, c2, scale, bump=0.4):
    return mat(name, c1, 0.9, ('noise', scale*3, bump), var=c2, scale=scale)

def ground_z(x, y):
    d = max(0.0, (y - 9) / 12)
    s = max(0.0, (-y - 9) / 14)      # también sube hacia el sur, lejos
    e = max(0.0, (abs(x) - 16) / 12)  # y a los costados
    return (d*d*1.6 * (0.6 + 0.4*math.sin(x*0.35)*math.cos(y*0.28)) + 0.12*math.sin(x*0.9+y*0.5)*min(1, d)
            + s*s*1.2*(0.7+0.3*math.sin(x*0.3)) + e*e*1.4*(0.7+0.3*math.cos(y*0.3)))

def river_x(y): return -8.5 + 2.2*math.sin(y*0.22)

# ---------------- suelo ----------------
grass = tex_mat('vgrass', lin('#4f9a45'), lin('#2f6a2c'), 0.6)
N = 110; SIZE = 150; CX, CY = 0, 12
verts, faces = [], []
for j in range(N+1):
    for i in range(N+1):
        x = CX - SIZE/2 + SIZE*i/N; y = CY - SIZE/2 + SIZE*j/N
        verts.append((x, y, ground_z(x, y)))
for j in range(N):
    for i in range(N):
        a = j*(N+1)+i; faces.append((a, a+1, a+N+2, a+N+1))
g = mesh_from(verts, faces, grass, 'ground')
for p in g.data.polygons: p.use_smooth = True

# ---------------- montañas ----------------
rockm = mat('mrock', lin('#6a7480'), 0.85, ('noise', 3, 0.8), var=lin('#3e4650'), scale=1.5)
snow = mat('msnow', (0.95, 0.96, 1.0), 0.5)
def snowmix(name, zt, band):
    """roca abajo, nieve arriba, con borde suave y ruidoso (sin franjas por cara)"""
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']
    geo = nt.nodes.new('ShaderNodeNewGeometry'); sep = nt.nodes.new('ShaderNodeSeparateXYZ')
    nz = nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 0.35; nz.inputs['Detail'].default_value = 4
    nz2 = nt.nodes.new('ShaderNodeTexNoise'); nz2.inputs['Scale'].default_value = 2.5; nz2.inputs['Detail'].default_value = 6
    add = nt.nodes.new('ShaderNodeMath'); add.operation = 'MULTIPLY_ADD'; add.inputs[1].default_value = band*1.6
    nt.links.new(geo.outputs['Position'], sep.inputs[0]); nt.links.new(nz.outputs['Fac'], add.inputs[0]); nt.links.new(sep.outputs['Z'], add.inputs[2])
    mr = nt.nodes.new('ShaderNodeMapRange'); mr.inputs['From Min'].default_value = zt; mr.inputs['From Max'].default_value = zt + band*0.5
    nt.links.new(add.outputs[0], mr.inputs['Value'])
    rock = nt.nodes.new('ShaderNodeValToRGB'); rock.color_ramp.elements[0].color = (*lin('#3e4650'), 1); rock.color_ramp.elements[1].color = (*lin('#6f7984'), 1)
    nt.links.new(nz2.outputs['Fac'], rock.inputs['Fac'])
    mix = nt.nodes.new('ShaderNodeMix'); mix.data_type = 'RGBA'
    nt.links.new(mr.outputs['Result'], mix.inputs['Factor']); nt.links.new(rock.outputs['Color'], mix.inputs[6]); mix.inputs[7].default_value = (0.93, 0.95, 1.0, 1)
    nt.links.new(mix.outputs[2], b.inputs['Base Color'])
    rg = nt.nodes.new('ShaderNodeMapRange'); rg.inputs['To Min'].default_value = 0.85; rg.inputs['To Max'].default_value = 0.45
    nt.links.new(mr.outputs['Result'], rg.inputs['Value']); nt.links.new(rg.outputs['Result'], b.inputs['Roughness'])
    return m
def mountain(x, y, r, h, seed, snowy=True, cuts=12):
    z0 = h/2-0.5+ground_z(x, y)*0.6
    bpy.ops.mesh.primitive_cone_add(radius1=r, radius2=0, depth=h, location=(x, y, z0), vertices=48)
    o = bpy.context.object
    if cuts:
        bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.subdivide(number_cuts=cuts); bpy.ops.object.mode_set(mode='OBJECT')
    tex = bpy.data.textures.new('mt%d' % seed, 'CLOUDS'); tex.noise_scale = r*0.35
    md = o.modifiers.new('d', 'DISPLACE'); md.texture = tex; md.strength = r*0.28; md.texture_coords = 'GLOBAL'
    base = z0 - h/2
    o.data.materials.append(snowmix('snow%d' % seed, base + h*(0.62 if snowy else 2), h*0.12))
    for p in o.data.polygons: p.use_smooth = True
for (x, y, r, h) in ((-14, 34, 10, 14), (2, 40, 13, 19), (17, 33, 10, 13), (-28, 38, 9, 11), (30, 40, 11, 15),
                     (-40, 20, 10, 12), (42, 18, 11, 13),
                     (-30, -45, 12, 13), (0, -55, 14, 15), (32, -48, 12, 12), (-50, -10, 10, 10), (52, -12, 10, 11)):
    mountain(x, y, r, h, int(x*7+y))
for k in range(26):   # anillo lejano de montañas: el horizonte nunca queda vacío
    a = k/26*2*math.pi + random.uniform(-.05, .05); R = random.uniform(85, 110)
    mountain(math.cos(a)*R, 12+math.sin(a)*R, random.uniform(14, 22), random.uniform(14, 26), 900+k, cuts=4)
bpy.ops.mesh.primitive_plane_add(size=700, location=(0, 12, -0.6)); bpy.context.object.data.materials.append(grass)
hill = tex_mat('hill', lin('#3f8a3e'), lin('#2a5f2a'), 0.4)
for (x, y, r) in ((-10, 18, 5), (11, 19, 5.5), (0, 22, 6), (-20, 22, 6), (22, 22, 6), (-22, -18, 6), (20, -20, 7)):
    sph(r, (x, y, ground_z(x, y)-r*0.62), hill, scale=(1.4, 1, 0.75))
for i in range(70):   # bosque
    x = random.uniform(-30, 30); y = random.choice([random.uniform(12, 26), random.uniform(-16, -6)])
    if abs(x - river_x(y)) < 2.4 and y > 2: continue   # no sobre el río
    inst(A.a_tree, (x, y, ground_z(x, y)), random.uniform(0.6, 1.05), random.random()*6)

# ---------------- río y lagos ----------------
water = mat('lake', lin('#1f5f8a'), 0.08)
pts = []; y = 30.0
while y > 3.0:
    pts.append((river_x(y), y)); y -= 0.45
rv, rf = [], []
for k, (x, y) in enumerate(pts):
    w = 0.55 + 0.35*min(1, (30-y)/20)
    if k+1 < len(pts): dx, dy = pts[k+1][0]-x, pts[k+1][1]-y
    else: dx, dy = x-pts[k-1][0], y-pts[k-1][1]
    L = math.hypot(dx, dy); nx, ny = -dy/L, dx/L
    for s in (-1, 1):
        px, py = x+nx*w*s, y+ny*w*s
        rv.append((px, py, ground_z(px, py)+0.05))
for k in range(len(pts)-1):
    a = k*2; rf.append((a, a+1, a+3, a+2))
mesh_from(rv, rf, water, 'river')
sandb = M['sand']
sv = []
for k, (x, y) in enumerate(pts):   # orilla de arena continua bajo el río
    w = 0.55 + 0.35*min(1, (30-y)/20) + 0.4
    nx, ny = 1, 0
    if k+1 < len(pts):
        dx, dy = pts[k+1][0]-x, pts[k+1][1]-y; L = math.hypot(dx, dy); nx, ny = -dy/L, dx/L
    else:
        dx, dy = x-pts[k-1][0], y-pts[k-1][1]; L = math.hypot(dx, dy); nx, ny = -dy/L, dx/L
    for sgn in (-1, 1):
        px, py = x+nx*w*sgn, y+ny*w*sgn; sv.append((px, py, ground_z(px, py)+0.03))
so = mesh_from(sv, rf, sandb, 'orilla')
for p_ in so.data.polygons: p_.use_smooth = True
def lake(x, y, r, sx, sy):
    bpy.ops.mesh.primitive_circle_add(vertices=48, radius=r, fill_type='NGON', location=(x, y, 0.06))
    lk = bpy.context.object; lk.scale = (sx, sy, 1); lk.data.materials.append(water)
    bpy.ops.mesh.primitive_circle_add(vertices=48, radius=r+0.45, fill_type='NGON', location=(x, y, 0.035))
    sh = bpy.context.object; sh.scale = (sx, sy, 1); sh.data.materials.append(sandb)
    for k in range(6): inst(A.a_reeds, (x+math.cos(k*1.1+0.4)*(r+0.6)*sx, y+math.sin(k*1.1+0.4)*(r+0.6)*sy, 0), 1.2)
    inst(A.a_lily, (x+0.8, y-0.4, 0.06), 1.4); inst(A.a_lily, (x-1.1, y+0.5, 0.06), 1.1)
lake(-8.0, 1.8, 2.6, 1.3, 0.8)
lake(8.4, 1.6, 2.0, 1.2, 0.85)

# ---------------- aldea ----------------
HS = 1.6
def no_door(objs):
    """quita la puerta de la Casa Real para que se vea la entrada oscura por donde salen los monstruos"""
    keep = []
    for o in objs:
        if o.type != 'MESH': keep.append(o); continue
        bb = [o.matrix_world @ Vector(c) for c in o.bound_box]
        cx = sum(v.x for v in bb)/8; cy = sum(v.y for v in bb)/8; cz = sum(v.z for v in bb)/8
        dy = max(v.y for v in bb) - min(v.y for v in bb)
        if abs(cx) < 0.29 and -1.32 < cy < -1.1 and 0.2 < cz < 0.9 and dy < 0.2:
            bpy.data.objects.remove(o, do_unlink=True)
        else: keep.append(o)
    dark = mat('doorway', (0.02, 0.015, 0.01), 0.9)
    pre = set(bpy.data.objects)
    box((0.58, 0.3, 0.62), (0, -1.03, 0.24+0.31), dark, 0)
    cyl(0.29, 0.3, (0, -1.03, 0.24+0.62), dark, rot=(math.pi/2, 0, 0), bv=0)
    keep += [o for o in bpy.data.objects if o not in pre]
    return keep
HOME = (0.3, 6.6, 0)
group(A.a_home, HOME, HS, 0, edit=no_door)
DOOR = Vector((HOME[0], HOME[1] - 1.12*HS, 0.24*HS))
for (fn, loc, s, rz) in ((A.a_role('casa'), (-4.0, 9.2, 0), 1.0, 0.25), (A.a_role('c_water'), (4.8, 8.6, 0), 1.0, -0.3),
                         (A.a_role('c_build'), (-2.0, 12.4, 0), 0.95, 0.1), (A.a_torre, (7.4, 12.0, 0), 1.1, 0),
                         (A.a_mercado, (3.2, 13.0, 0), 0.95, -0.15), (A.a_granja2, (-12.0, 12.0, 0), 1.0, 0.3),
                         (A.a_role('c_food'), (-4.3, 5.6, 0), 0.95, 0.4), (A.a_role('c_chop'), (9.6, 6.0, 0), 0.95, -0.6),
                         (A.a_aserradero, (11.5, 10.5, 0), 1.0, -0.4), (A.a_molino, (-11.0, 7.5, 0), 1.0, 0.6),
                         (A.a_estatua, (-1.8, 3.4, 0), 1.0, 0.2), (A.a_alm_oro, (2.8, 3.2, 0), 0.9, -0.2)):
    group(fn, loc, s, rz)
for (x, y) in ((-1.4, 2.0), (2.0, 2.2), (-3.0, 0.2), (3.6, 0.0), (-2.2, 6.0), (2.8, 6.2)):
    group(A.a_farol, (x, y, 0), 1.0)
for (x, y, s) in ((-10.5, 4.0, 1), (12.0, 3.5, 1.1), (-12.5, 1.0, 0.9), (13.0, 1.5, 0.95), (-4.2, 14.2, 0.9),
                  (6.0, 15.0, 1), (-9.5, 14.5, 1), (12.5, 13.0, 1), (-7.6, -1.5, 1), (11.0, -2.5, 1.1), (-13, -3, 1)):
    inst(A.a_tree, (x, y, ground_z(x, y)), s, random.random()*6)
for (x, y) in ((-2.2, 4.6), (2.9, 4.8), (-5.6, -1.8), (6.0, -1.0), (-4.5, -2.6), (4.8, -2.8)):
    inst(A.a_bush, (x, y, 0), 1.6)
for i in range(60):
    x, y = random.uniform(-12, 12), random.uniform(-6, 4)
    if abs(x-0.3) < 1.6 and y > -4: continue
    if ((x+8)/3.9)**2 + ((y-1.8)/2.6)**2 < 1 or ((x-8.4)/2.9)**2 + ((y-1.6)/2.2)**2 < 1: continue
    inst(A.a_flower, (x, y, 0), 1.6)
inst(A.a_rock, (9.0, -0.6, 0), 1.4); inst(A.a_rock, (-11.0, 5.2, 0), 1.1)
pathm = mat('vpath', lin('#b58a55'), 0.95, ('noise', 40, 0.4), var=lin('#8a6238'), scale=12)
def ribbon(points, width, m, z=0.035, name='path'):
    vs, fs = [], []
    for k, (x, y) in enumerate(points):
        a = points[max(0, k-1)]; b = points[min(len(points)-1, k+1)]
        dx, dy = b[0]-a[0], b[1]-a[1]; L = math.hypot(dx, dy) or 1; nx, ny = -dy/L, dx/L
        for sgn in (-1, 1): vs.append((x+nx*width*sgn, y+ny*width*sgn, ground_z(x, y)+z))
    for k in range(len(points)-1):
        a = k*2; fs.append((a, a+2, a+3, a+1))
    o = mesh_from(vs, fs, m, name)
    for p in o.data.polygons: p.use_smooth = True
    return o
main = [(0.3 + math.sin(t/40*2.2)*0.5, DOOR.y - 0.3 - t/40*12) for t in range(41)]
ribbon(main, 0.6, pathm, name='camino')
for (a, b) in (((0.3, 4.2), (-4.0, 8.0)), ((0.3, 4.2), (4.8, 7.4)), ((0.4, 1.2), (-4.0, 4.8)), ((0.4, 1.2), (8.8, 5.0))):
    ribbon([(a[0]+(b[0]-a[0])*k/12, a[1]+(b[1]-a[1])*k/12) for k in range(13)], 0.42, pathm, z=0.03, name='sendero')

# ---------------- monstruos ----------------
MONS = [A.m0, A.m1, A.m2, A.m3, A.m4, A.m5, A.m6, A.m7]
def face(dx, dy): return math.atan2(dx, -dy)
def hop_anim(e, frames, base_loc, s, path=None, amp=0.22, period=14, phase=0, squash=True):
    """caminata con balanceo (sin saltos): se mece de lado a lado y sube apenas en cada paso.
    path(f)->(x,y,rz) opcional; sin path, trabaja en el lugar (se inclina como cavando/martillando)"""
    for f in frames:
        t = (f + phase) / (period * K)
        if path:
            x, y, rz = path(f)
            bob = abs(math.sin(t*math.pi)) * 0.05 * s
            roll = math.sin(t*math.pi) * 0.16
            e.location = (x, y, ground_z(x, y) + bob); e.rotation_euler = (0, roll, rz)
        else:
            w = math.sin(t*math.pi*0.5)
            pitch = max(0, w) * 0.32           # se inclina hacia adelante: trabajo
            e.location = (base_loc[0], base_loc[1], base_loc[2] + abs(w)*0.02*s)
            e.rotation_euler = (pitch, 0, e.rotation_euler[2])
        e.keyframe_insert('location', frame=f); e.keyframe_insert('rotation_euler', frame=f)
        if squash:
            q = 1 - 0.05*abs(math.sin(t*math.pi))
            e.scale = (s*(2-q), s*(2-q), s*q); e.keyframe_insert('scale', frame=f)

# idle por la aldea (cada 2 frames basta: bezier suaviza)
idle = [((-3.8, -1.4), 0.42, 0.4), ((-12.6, 4.8), 0.4, 0.8), ((5.6, -0.4), 0.42, -0.6), ((-5.2, 13.8), 0.38, 0.3),
        ((5.6, 10.4), 0.4, -0.2), ((10.8, 4.2), 0.42, -0.9), ((-2.6, 15.4), 0.36, 0.1), ((-9.6, 8.8), 0.38, 0.5)]
FR = list(range(0, F_END+1, max(1, int(2*K))))
for k, ((x, y), s, rz) in enumerate(idle):
    e = group(MONS[k % len(MONS)], (x, y, 0), s, rz)
    hop_anim(e, FR, (x, y, 0), s, amp=0.18, period=10+k, phase=k*5)
# caminantes que van y vienen por los caminos
walk = [((-4.2, -0.4), (-1.4, 2.2), A.m4, 0.4), ((7.0, 5.0), (3.0, 2.0), A.m1, 0.4), ((-3.0, 11.0), (2.0, 11.6), A.m6, 0.38)]
for k, (a, b, fn, s) in enumerate(walk):
    e = group(fn, (a[0], a[1], 0), s)
    def path(f, a=a, b=b, k=k):
        u = (f / (90*K) + k*0.33) % 2; t = u if u < 1 else 2-u
        t = t*t*(3-2*t)
        x = a[0]+(b[0]-a[0])*t; y = a[1]+(b[1]-a[1])*t
        d = 1 if u < 1 else -1
        return x, y, face((b[0]-a[0])*d, (b[1]-a[1])*d)
    hop_anim(e, FR, None, s, path=path, amp=0.22, period=8, phase=k*3)

# los que salen apurados por la puerta (al final)
OUT_START = int(round(186*K))
runners = [(A.m0, (-4.6, 1.2)), (A.m3, (4.4, 0.8)), (A.m5, (-2.4, -1.6)), (A.m2, (3.0, -1.8)), (A.m7, (-6.0, 3.4)), (A.m6, (6.4, 3.0))]
for k, (fn, (tx, ty)) in enumerate(runners):
    s = 0.34
    e = group(fn, (DOOR.x, DOOR.y + 0.6, -3), s)
    t0 = OUT_START + int(round(k*9*K)); dur = int(round(46*K))
    # escondido hasta su turno
    e.location = (DOOR.x, DOOR.y + 0.6, -3); e.keyframe_insert('location', frame=0); e.keyframe_insert('location', frame=t0-1)
    p0 = (DOOR.x, DOOR.y + 0.35); p1 = (DOOR.x + (tx-DOOR.x)*0.08, DOOR.y - 1.3)
    def rpath(f, p0=p0, p1=p1, tx=tx, ty=ty, t0=t0, dur=dur):
        t = min(1, max(0, (f - t0) / dur))
        if t < 0.25:      # sale derecho por la puerta
            u = t/0.25; x = p0[0]+(p1[0]-p0[0])*u; y = p0[1]+(p1[1]-p0[1])*u
            return x, y, face(p1[0]-p0[0], p1[1]-p0[1])
        u = (t-0.25)/0.75; u = u*(2-u)
        x = p1[0]+(tx-p1[0])*u; y = p1[1]+(ty-p1[1])*u
        return x, y, face(tx-p1[0], ty-p1[1])
    fr = list(range(t0, F_END+1, max(1, int(K))))
    hop_anim(e, fr, None, s, path=rpath, amp=0.32, period=6, phase=k*2)
    # arreglo: primeros frames a la altura de la base de la casa
    fc = next(c for c in fcurves_of(e) if c.data_path=='location' and c.array_index==2)
    for kp in fc.keyframe_points:
        f = kp.co.x
        if t0 <= f < t0 + dur*0.18: kp.co.y += 0.38
    fc.update()

# ---------------- cielo, luz ----------------
w = bpy.data.worlds.new('sky'); sc().world = w; w.use_nodes = True
nt = w.node_tree; bg = nt.nodes['Background']
sky = nt.nodes.new('ShaderNodeTexSky')
try:
    sky.sky_type = 'NISHITA'; sky.sun_elevation = math.radians(14); sky.sun_rotation = math.radians(205); sky.altitude = 200
except Exception: pass
nt.links.new(sky.outputs['Color'], bg.inputs['Color']); bg.inputs['Strength'].default_value = 0.42
bpy.ops.object.light_add(type='SUN', rotation=(math.radians(64), 0, math.radians(-150)))
sun = bpy.context.object; sun.data.energy = 3.4; sun.data.color = (1.0, 0.84, 0.64); sun.data.angle = math.radians(3)
bpy.ops.object.light_add(type='SUN', rotation=(math.radians(40), 0, math.radians(30)))
fill = bpy.context.object; fill.data.energy = 0.55; fill.data.color = (0.6, 0.75, 1.0)

# ---------------- cámara (vuelo) ----------------
bpy.ops.object.camera_add(location=(0, 0, 0)); cam = bpy.context.object; sc().camera = cam
cam.data.lens = 24; cam.data.sensor_fit = 'VERTICAL'; cam.data.sensor_height = 36; cam.data.clip_end = 400
bpy.ops.object.empty_add(location=(0, 0, 0)); tgt = bpy.context.object
c = cam.constraints.new('TRACK_TO'); c.target = tgt; c.track_axis = 'TRACK_NEGATIVE_Z'; c.up_axis = 'UP_Y'
D = DOOR
keys = [(0,   (-3, 60, 30),    (0, 14, 0)),
        (50,  (-10, 32, 13),   (-4, 14, 1.5)),
        (90,  (-9.5, 15, 5.8), (-5, 5, 0.5)),
        (122, (-8.0, 1.0, 3.4), (-1, 6, 1.2)),
        (154, (-3.0, -3.2, 2.6), (D.x, D.y+1.5, 1.6)),
        (186, (D.x, D.y-7.2, 1.9), (D.x, D.y+0.6, 1.5)),
        (270, (D.x, D.y-6.6, 1.8),  (D.x, D.y+0.6, 1.45)),
        (330, (D.x, D.y-8.2, float(os.environ.get('CZ', '6.0'))), (D.x, D.y+40, float(os.environ.get('TGZ', '19'))))]
for f, cl, tl in keys:
    f = int(round(f*K))
    cam.location = cl; tgt.location = tl
    cam.keyframe_insert('location', frame=f); tgt.keyframe_insert('location', frame=f)
for ob in (cam, tgt):
    for fc in fcurves_of(ob):
        for kp in fc.keyframe_points:
            kp.interpolation = 'BEZIER'; kp.handle_left_type = kp.handle_right_type = 'AUTO_CLAMPED'
        fc.update()
        # el cuadro 270 queda quieto (tangente plana): la subida final empalma sin saltos con lo ya renderizado
        for kp in fc.keyframe_points:
            if abs(kp.co.x - round(270*K)) < 0.5:
                kp.handle_left_type = kp.handle_right_type = 'FREE'
                kp.handle_left = (kp.co.x - 28*K, kp.co.y); kp.handle_right = (kp.co.x + 20*K, kp.co.y)
        fc.update()
# el final quieto pero vivo: ease-out largo
s = sc()
s.frame_start = 0; s.frame_end = F_END; s.render.fps = FPS
s.render.engine = 'CYCLES'; s.cycles.device = 'CPU'
s.cycles.samples = int(os.environ.get('SAMPLES', '14')); s.cycles.use_denoising = True
try: s.cycles.denoiser = 'OPENIMAGEDENOISE'
except Exception: pass
s.cycles.max_bounces = 3; s.cycles.diffuse_bounces = 2; s.cycles.glossy_bounces = 1; s.cycles.transmission_bounces = 1
s.cycles.caustics_reflective = False; s.cycles.caustics_refractive = False
s.cycles.use_adaptive_sampling = True; s.cycles.adaptive_threshold = 0.05
s.render.use_persistent_data = True
s.cycles.seed = 0; s.cycles.use_animated_seed = False
s.render.resolution_x = int(os.environ.get('W', '540')); s.render.resolution_y = int(os.environ.get('H', '960'))
s.view_settings.view_transform = 'AgX'; s.view_settings.exposure = -0.35
try: s.view_settings.look = 'AgX - Medium High Contrast'
except Exception: pass
s.render.image_settings.file_format = 'PNG'
print('BUILD', round(time.time()-TSTART, 1), 'frames', F_END+1, flush=True)

FS = int(os.environ.get('FSTART', '0')); FE = int(os.environ.get('FEND', str(F_END))); STEP = int(os.environ.get('STEP', '1'))
ONLY = os.environ.get('ONLY')
frames = [int(x) for x in ONLY.split(',')] if ONLY else list(range(FS, FE+1, STEP))
for f in frames:
    path = os.path.join(OUTDIR, 'f%04d.png' % f)
    if os.path.exists(path) and not ONLY: continue
    t = time.time(); s.frame_set(f); s.render.filepath = path
    bpy.ops.render.render(write_still=True)
    print('FRAME', f, round(time.time()-t, 1), flush=True)
print('DONE', round(time.time()-TSTART, 1), flush=True)
