"""Ruinas: cada construcción derrumbada y quemada. Uso: python3 ruins.py casa torre ... (o all)"""
import sys, os, json, math, random
sys.path.insert(0, os.path.dirname(__file__))
os.environ.setdefault('THEME', '')
import assets
from assets import *
from lib3d import *
import bpy, bmesh
from mathutils import Vector, Matrix, Euler

NAMES = ['casa', 'c_water', 'c_food', 'c_chop', 'c_mine', 'c_sand', 'c_build', 'torre', 'granja2', 'aserradero',
         'cantera', 'mercado', 'consejo', 'estatua', 'farol', 'molino', 'alm_oro', 'alm_madera', 'alm_piedra', 'alm_comida']

SOOT = (0.035, 0.028, 0.024)

def char_materials(rng):
    """Oscurece todo: madera y tejas carbonizadas, piedra tiznada, vidrios apagados."""
    for m in bpy.data.materials:
        if not m.use_nodes or m.name.startswith(('ash', 'ember', 'charb')): continue
        nt = m.node_tree; b = nt.nodes.get('Principled BSDF')
        if not b: continue
        stony = m.name.startswith(('stone', 'rock', 'marble', 'iron', 'steel'))
        k = 0.72 if stony else 0.9
        def burn(c):
            g = (c[0]+c[1]+c[2])/3
            c = [c[i]*0.55 + g*0.45 for i in range(3)]          # desaturar
            return tuple(c[i]*(1-k) + SOOT[i]*k for i in range(3)) + (1,)
        bc = b.inputs['Base Color']
        bc.default_value = burn(bc.default_value)
        for n in nt.nodes:
            if n.type == 'VALTORGB':
                for e in n.color_ramp.elements: e.color = burn(e.color)
        b.inputs['Emission Strength'].default_value = 0.0
        b.inputs['Metallic'].default_value *= 0.3
        b.inputs['Roughness'].default_value = min(1.0, b.inputs['Roughness'].default_value + 0.25)
        if 'Transmission Weight' in b.inputs: b.inputs['Transmission Weight'].default_value = 0
        if 'Coat Weight' in b.inputs: b.inputs['Coat Weight'].default_value = 0

def world_verts(o):
    mw = o.matrix_world
    return [mw @ v.co for v in o.data.vertices]


def split_obj(o, rng, depth=2):
    """Parte una pieza grande en trozos con cortes rectos al azar."""
    vs = [v.co for v in o.data.vertices]
    if depth == 0 or len(vs) < 8: return [o]
    c = Vector((sum(v.x for v in vs), sum(v.y for v in vs), sum(v.z for v in vs)))/len(vs)
    c += Vector((rng.uniform(-.15, .15), rng.uniform(-.15, .15), 0))
    a = rng.uniform(0, 3.1416); nrm = Vector((math.cos(a), math.sin(a), rng.uniform(-.3, .3))).normalized()
    o2 = o.copy(); o2.data = o.data.copy(); sc().collection.objects.link(o2)
    for ob, inner in ((o, True), (o2, False)):
        bm = bmesh.new(); bm.from_mesh(ob.data)
        geom = bm.verts[:] + bm.edges[:] + bm.faces[:]
        bmesh.ops.bisect_plane(bm, geom=geom, plane_co=c, plane_no=nrm, clear_outer=inner, clear_inner=not inner)
        bm.to_mesh(ob.data); bm.free(); ob.data.update()
    out = []
    for ob in (o, o2):
        if len(ob.data.vertices) < 3: bpy.data.objects.remove(ob, do_unlink=True); continue
        out += split_obj(ob, rng, depth-1)
    return out

def collapse(seed, keep=0.45, small_drop=True):
    rng = random.Random(seed)
    objs = [o for o in sc().objects if o.type == 'MESH' and not o.get('ground')]
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    allv = [v for o in objs for v in world_verts(o)]
    H = max(v.z for v in allv)
    foot = [v for v in allv if v.z < 0.25]
    x0, x1 = min(v.x for v in foot), max(v.x for v in foot)
    y0, y1 = min(v.y for v in foot), max(v.y for v in foot)
    cx, cy = (x0+x1)/2, (y0+y1)/2
    base = max(0.35, H*keep)
    cells = {}
    def cut(x, y):
        k = (math.floor(x/0.16), math.floor(y/0.16))
        if k not in cells: cells[k] = rng.uniform(0.55, 1.15)
        side = 0.75 + 0.35*math.sin(x*2.3+seed)*math.cos(y*1.9-seed)   # un lado más caído que el otro
        return base*cells[k]*side
    fallen = []
    for o in objs:
        vs = world_verts(o)
        if not vs: continue
        zmin = min(v.z for v in vs); zmax = max(v.z for v in vs)
        ox = sum(v.x for v in vs)/len(vs); oy = sum(v.y for v in vs)/len(vs)
        diag = (Vector((max(v.x for v in vs), max(v.y for v in vs), zmax)) - Vector((min(v.x for v in vs), min(v.y for v in vs), zmin))).length
        if zmin > base*0.95:
            fallen.append((o, zmin, zmax, ox, oy, diag))
            continue
        for v in o.data.vertices:
            c = cut(v.co.x, v.co.y)
            if v.co.z > c: v.co.z = c + rng.uniform(-0.03, 0.03)
        o.data.update()
    pieces = []
    for (o, zmin, zmax, ox, oy, diag) in fallen:
        if diag > 0.9:
            parts = split_obj(o, rng, 2)
            rng.shuffle(parts)
            for q in parts[:1]:            # un trozo se quemó entero
                if len(parts) > 2: bpy.data.objects.remove(q, do_unlink=True); parts.remove(q)
            for q in parts:
                vs = world_verts(q)
                pieces.append((q, min(v.z for v in vs), max(v.z for v in vs), sum(v.x for v in vs)/len(vs), sum(v.y for v in vs)/len(vs), 0.8))
        else:
            pieces.append((o, zmin, zmax, ox, oy, diag))
    for (o, zmin, zmax, ox, oy, diag) in pieces:
        big = diag > 0.7
        if not big and small_drop and rng.random() < 0.45:
            bpy.data.objects.remove(o, do_unlink=True); continue
        # rotación alrededor de su centro: el techo se desploma inclinado
        if big:   # el techo se aplasta y se hunde sobre las paredes rotas
            o.data.transform(Matrix.Translation(Vector((0, 0, zmin))) @ Matrix.Diagonal((1, 1, 0.38, 1)) @ Matrix.Translation(Vector((0, 0, -zmin))))
        tilt = rng.uniform(0.15, 0.45) if big else rng.uniform(0.6, 1.5)
        ax = Vector((rng.uniform(-1, 1), rng.uniform(-1, 1), 0)).normalized()
        R = Matrix.Rotation(tilt, 4, ax) @ Matrix.Rotation(rng.uniform(-0.4, 0.4), 4, 'Z')
        c = Vector((ox, oy, (zmin+zmax)/2))
        T = Matrix.Translation(c) @ R @ Matrix.Translation(-c)
        o.data.transform(T)
        vs = [v.co for v in o.data.vertices]
        nz = min(v.z for v in vs)
        land = rng.uniform(base*0.25, base*0.55) if big else 0.0
        out = Vector((ox-cx, oy-cy, 0))
        sh = out.normalized()*rng.uniform(0.05, 0.3) if out.length > 0.05 else Vector((rng.uniform(-.2, .2), rng.uniform(-.2, .2), 0))
        o.data.transform(Matrix.Translation(Vector((sh.x, sh.y, land - nz))))
        o.data.update()
    return (x0, x1, y0, y1, base, rng)

def debris(M, x0, x1, y0, y1, base, rng):
    ash = mat('ash', (0.06, 0.055, 0.05), 0.95, ('noise', 25, 0.4), var=(0.13, 0.12, 0.11), scale=6)
    charb = mat('charb', (0.05, 0.035, 0.025), 0.9, ('voronoi', 30, 0.8), var=(0.12, 0.07, 0.04), scale=14)
    ember = mat('ember', (1.0, 0.35, 0.06), 0.5, emit=((1.0, 0.32, 0.05), 9.0))
    rub = mat('rubble', (0.30, 0.28, 0.26), 0.95, ('voronoi', 16, 0.6), var=(0.16, 0.15, 0.14), scale=8)
    W, D = x1-x0, y1-y0; cx, cy = (x0+x1)/2, (y0+y1)/2
    # suelo chamuscado
    rockmesh(1.0, (cx, cy, -0.004), ash, seed=7, scale=(W*0.58, D*0.58, 0.012), rough=0.3)
    # montones de escombro
    n = int(10 + W*D*5)
    for i in range(n):
        a = rng.uniform(0, 6.283); r = rng.uniform(0.2, 1.05)
        x = cx + math.cos(a)*W*0.55*r; y = cy + math.sin(a)*D*0.55*r
        s = rng.uniform(0.06, 0.17)
        rockmesh(s, (x, y, s*0.25), rub if rng.random() < 0.6 else ash, seed=i, scale=(1, rng.uniform(.7, 1.2), 0.55))
    # vigas quemadas, caídas o apoyadas
    for i in range(int(5 + W*1.5)):
        L = rng.uniform(0.5, 1.1)
        x = cx + rng.uniform(-W*0.45, W*0.45); y = cy + rng.uniform(-D*0.45, D*0.45)
        lean = rng.uniform(0.15, 1.2)
        o = box((0.075, 0.075, L), (x, y, math.cos(lean)*L/2 + 0.03), charb, bv=0.012,
                rot=(lean*rng.choice((-1, 1)), rng.uniform(-0.3, 0.3), rng.uniform(0, 3.14)))
    # brasas entre los escombros
    for i in range(10):
        x = cx + rng.uniform(-W*0.4, W*0.4); y = cy + rng.uniform(-D*0.4, D*0.4)
        sph(rng.uniform(0.035, 0.065), (x, y, 0.04), ember, scale=(1.3, 1, 0.6), ico=True)

def build(n, M):
    if n == 'molino':
        return a_molino(M)
    return BLD[n](M)

if __name__ == '__main__':
    names = [a for a in sys.argv[1:] if not a.startswith('-')]
    if not names or 'all' in names: names = NAMES
    mf = os.path.join(OUTDIR, 'manifest.json')
    manifest = json.load(open(mf)) if os.path.exists(mf) else {}
    for i, n in enumerate(names):
        reset(); M = std_mats()
        anchor = build(n, M)
        seed = 101 + sum(ord(c) for c in n)
        keep = {'torre': 0.32, 'farol': 0.35, 'estatua': 0.4, 'molino': 0.38, 'cantera': 0.7, 'granja2': 0.6}.get(n, 0.45)
        x0, x1, y0, y1, base, rng = collapse(seed, keep)
        char_materials(rng)
        debris(M, x0, x1, y0, y1, base, rng)
        lights()
        key = ('granja' if n == 'granja2' else n) + '_ruina'
        render_bld(key, anchor, manifest)
        json.dump(manifest, open(mf, 'w'), indent=1)
        print('DONE', key, manifest.get(key), flush=True)
