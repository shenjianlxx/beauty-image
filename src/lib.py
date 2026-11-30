import bpy, math, random
import numpy as np
from mathutils import Vector, Matrix, Euler, noise

# ---------- setup ----------
def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'
    p = bpy.context.preferences.addons['cycles'].preferences
    p.compute_device_type = 'METAL'
    p.get_devices()
    for d in p.devices:
        d.use = (d.type == 'METAL')
    c = sc.cycles
    c.device = 'GPU'
    c.use_denoising = True
    c.denoiser = 'OPENIMAGEDENOISE'
    c.max_bounces = 24
    c.transmission_bounces = 20
    c.glossy_bounces = 8
    c.diffuse_bounces = 4
    c.transparent_max_bounces = 24
    c.sample_clamp_indirect = 6
    c.blur_glossy = 0.4
    c.caustics_refractive = True
    c.caustics_reflective = False
    sc.view_settings.view_transform = 'AgX'
    sc.view_settings.look = 'None'
    w = bpy.data.worlds.new('w'); sc.world = w
    w.use_nodes = True
    return sc

def world(color, strength):
    bg = [n for n in bpy.context.scene.world.node_tree.nodes if n.type == 'BACKGROUND']
    nt = bpy.context.scene.world.node_tree
    if not bg:
        b = nt.nodes.new('ShaderNodeBackground'); o = nt.nodes.new('ShaderNodeOutputWorld')
        nt.links.new(b.outputs[0], o.inputs[0]); bg = [b]
    bg[0].inputs[0].default_value = (*color, 1); bg[0].inputs[1].default_value = strength

def hexc(h):
    h = h.lstrip('#'); v = [int(h[i:i+2], 16)/255 for i in (0, 2, 4)]
    return tuple((x/12.92 if x <= 0.04045 else ((x+0.055)/1.055)**2.4) for x in v)

def camera(loc, target, lens=70, focus=None, fstop=None, shift=(0, 0)):
    cam = bpy.data.cameras.new('cam'); ob = bpy.data.objects.new('cam', cam)
    bpy.context.collection.objects.link(ob)
    ob.location = loc
    ob.rotation_euler = (Vector(target)-Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    cam.lens = lens; cam.shift_x, cam.shift_y = shift
    cam.sensor_fit = 'VERTICAL'; cam.sensor_height = 24
    if fstop:
        cam.dof.use_dof = True; cam.dof.aperture_fstop = fstop
        cam.dof.focus_distance = (Vector(focus if focus is not None else target)-Vector(loc)).length
        cam.dof.aperture_blades = 0
    bpy.context.scene.camera = ob
    return ob

def area(loc, target, size, power, color=(1, 1, 1), size_y=None, cam_vis=False, spread=None):
    l = bpy.data.lights.new('a', 'AREA'); l.energy = power; l.color = color
    l.shape = 'RECTANGLE'; l.size = size; l.size_y = size_y or size
    if spread: l.spread = math.radians(spread)
    ob = bpy.data.objects.new('a', l); bpy.context.collection.objects.link(ob)
    ob.location = loc
    ob.rotation_euler = (Vector(target)-Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    ob.visible_camera = cam_vis
    return ob

def spot(loc, target, power, color=(1, 1, 1), radius=0.02, angle=40, blend=0.3):
    l = bpy.data.lights.new('s', 'SPOT'); l.energy = power; l.color = color
    l.shadow_soft_size = radius; l.spot_size = math.radians(angle); l.spot_blend = blend
    ob = bpy.data.objects.new('s', l); bpy.context.collection.objects.link(ob)
    ob.location = loc
    ob.rotation_euler = (Vector(target)-Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    return ob

def render(path, w, h, spp, scale=100, exposure=0.0):
    sc = bpy.context.scene
    sc.render.resolution_x = w; sc.render.resolution_y = h
    sc.render.resolution_percentage = scale
    sc.cycles.samples = spp
    sc.cycles.use_adaptive_sampling = True
    sc.cycles.adaptive_threshold = 0.012
    sc.view_settings.exposure = exposure
    sc.render.image_settings.file_format = 'PNG'
    sc.render.image_settings.color_depth = '16'
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True)

# ---------- mesh helpers ----------
def mesh_obj(name, verts, faces, mat=None, uvs=None, smooth=True):
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(v) for v in verts], [], faces)
    me.update()
    if uvs is not None:
        lay = me.uv_layers.new(name='UVMap')
        for poly in me.polygons:
            for li in poly.loop_indices:
                lay.data[li].uv = uvs[me.loops[li].vertex_index]
    if smooth:
        me.polygons.foreach_set('use_smooth', [True]*len(me.polygons))
    ob = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(ob)
    if mat: me.materials.append(mat)
    return ob

def fix_normals(ob, inside=False):
    import bmesh
    bm = bmesh.new(); bm.from_mesh(ob.data)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(ob.data); bm.free()

def section(a, b, n, N=160):
    t = np.linspace(0, 2*np.pi, 2401)
    c, s = np.cos(t), np.sin(t)
    r = (np.abs(c/a)**n+np.abs(s/b)**n)**(-1.0/n)
    x, y = r*c, r*s
    L = np.concatenate([[0], np.cumsum(np.hypot(np.diff(x), np.diff(y)))]); L /= L[-1]
    q = np.arange(N)/N
    return np.stack([np.interp(q, L, x), np.interp(q, L, y)], 1)

def fillet_profile(pts):
    """pts: (a, b, n, z, fillet). Returns filleted list of (a,b,n,z)."""
    P = [np.array(p[:4], float) for p in pts]; F = [p[4] if len(p) > 4 else 0 for p in pts]
    out = []
    def d2(u, v): return math.hypot(u[0]-v[0], u[3]-v[3])+1e-9
    for i, p in enumerate(P):
        if i == 0 or i == len(P)-1 or F[i] <= 0:
            out.append(p); continue
        din, dout = d2(P[i-1], p), d2(P[i+1], p)
        f1, f2 = min(F[i], din*.49), min(F[i], dout*.49)
        A = p+(P[i-1]-p)*f1/din; B = p+(P[i+1]-p)*f2/dout
        for k in range(13):
            t = k/12
            out.append((1-t)**2*A+2*t*(1-t)*p+t*t*B)
    dense = [out[0]]
    for q in out[1:]:
        m = 5 if d2(dense[-1], q) > .08 else 1
        s = dense[-1]
        for k in range(1, m+1): dense.append(s+(q-s)*k/m)
    return dense

def loft(name, prof, mat, cap_start=True, cap_end=True, N=160):
    V, F = [], []
    for (a, b, n, z) in prof:
        for x, y in section(max(a, 1e-4), max(b, 1e-4), n, N): V.append((x, y, z))
    R = len(prof)
    for i in range(R-1):
        for j in range(N):
            k = (j+1) % N
            F.append((i*N+j, i*N+k, (i+1)*N+k, (i+1)*N+j))
    if cap_start: F.append(tuple(range(N-1, -1, -1)))
    if cap_end: F.append(tuple((R-1)*N+j for j in range(N)))
    ob = mesh_obj(name, V, F, mat)
    fix_normals(ob)
    return ob

# ---------- materials ----------
def new_mat(name):
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    return m, nt, out

def principled(nt, **kw):
    p = nt.nodes.new('ShaderNodeBsdfPrincipled')
    for k, v in kw.items():
        k = k.replace('_', ' ')
        if k in p.inputs:
            if isinstance(v, tuple) and len(v) == 3: v = (*v, 1)
            p.inputs[k].default_value = v
    return p

def glass(name, color=(1, 1, 1), rough=0.0, ior=1.5, absorb=None, density=0, shadow=(.93, .95, .97), shadow_mix=.85, bump=0, bump_scale=6, film=0):
    m, nt, out = new_mat(name)
    g = principled(nt, Base_Color=color, Roughness=rough, IOR=ior, Transmission_Weight=1.0)
    if film and 'Thin Film Thickness' in g.inputs:
        g.inputs['Thin Film Thickness'].default_value = film
        g.inputs['Thin Film IOR'].default_value = 1.42
    if bump:
        tc = nt.nodes.new('ShaderNodeTexCoord')
        nz = nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = bump_scale
        nz.inputs['Detail'].default_value = 1.5
        bp = nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = bump
        bp.inputs['Distance'].default_value = .02
        nt.links.new(tc.outputs['Object'], nz.inputs['Vector'])
        nt.links.new(nz.outputs[0], bp.inputs['Height']); nt.links.new(bp.outputs[0], g.inputs['Normal'])
    tr = nt.nodes.new('ShaderNodeBsdfTransparent'); tr.inputs[0].default_value = (*shadow, 1)
    lp = nt.nodes.new('ShaderNodeLightPath')
    mul = nt.nodes.new('ShaderNodeMath'); mul.operation = 'MULTIPLY'; mul.inputs[1].default_value = shadow_mix
    nt.links.new(lp.outputs['Is Shadow Ray'], mul.inputs[0])
    mx = nt.nodes.new('ShaderNodeMixShader')
    nt.links.new(mul.outputs[0], mx.inputs[0]); nt.links.new(g.outputs[0], mx.inputs[1]); nt.links.new(tr.outputs[0], mx.inputs[2])
    nt.links.new(mx.outputs[0], out.inputs['Surface'])
    if absorb:
        va = nt.nodes.new('ShaderNodeVolumeAbsorption')
        va.inputs['Color'].default_value = (*absorb, 1); va.inputs['Density'].default_value = density
        nt.links.new(va.outputs[0], out.inputs['Volume'])
    return m

def solid(name, color, rough=.5, metallic=0, coat=0, sss=0, sss_color=None, noise_amt=0, noise_scale=8, color2=None, bump=0, spec=.5):
    m, nt, out = new_mat(name)
    p = principled(nt, Base_Color=color, Roughness=rough, Metallic=metallic, Coat_Weight=coat, Coat_Roughness=.12, Subsurface_Weight=sss, Specular_IOR_Level=spec)
    if sss:
        p.inputs['Subsurface Scale'].default_value = .05
        p.inputs['Subsurface Radius'].default_value = sss_color or (1, .6, .4)
    tc = nt.nodes.new('ShaderNodeTexCoord')
    if color2:
        nz = nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = noise_scale; nz.inputs['Detail'].default_value = 6
        rp = nt.nodes.new('ShaderNodeValToRGB')
        rp.color_ramp.elements[0].position = .38; rp.color_ramp.elements[1].position = .66
        rp.color_ramp.elements[0].color = (*color, 1); rp.color_ramp.elements[1].color = (*color2, 1)
        nt.links.new(tc.outputs['Object'], nz.inputs['Vector'])
        nt.links.new(nz.outputs[0], rp.inputs[0]); nt.links.new(rp.outputs[0], p.inputs['Base Color'])
    if bump:
        n2 = nt.nodes.new('ShaderNodeTexNoise'); n2.inputs['Scale'].default_value = 45; n2.inputs['Detail'].default_value = 5
        bp = nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = bump; bp.inputs['Distance'].default_value = .01
        nt.links.new(tc.outputs['Object'], n2.inputs['Vector'])
        nt.links.new(n2.outputs[0], bp.inputs['Height']); nt.links.new(bp.outputs[0], p.inputs['Normal'])
    nt.links.new(p.outputs[0], out.inputs['Surface'])
    return m

def petal_mat(name, base, tip, transl=.5, vein=.35, crinkle=.0, rough=.5):
    """u along petal in UV.x, v across in UV.y"""
    m, nt, out = new_mat(name)
    N, L = nt.nodes, nt.links
    uv = N.new('ShaderNodeUVMap'); sp = N.new('ShaderNodeSeparateXYZ'); L.new(uv.outputs[0], sp.inputs[0])
    rp = N.new('ShaderNodeValToRGB')
    rp.color_ramp.elements[0].position = .02; rp.color_ramp.elements[0].color = (*base, 1)
    rp.color_ramp.elements[1].position = .5; rp.color_ramp.elements[1].color = (*tip, 1)
    L.new(sp.outputs[0], rp.inputs[0])
    mp = N.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (1.6, 26, 1); L.new(uv.outputs[0], mp.inputs[0])
    nz = N.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 1.6; nz.inputs['Detail'].default_value = 5; nz.inputs['Distortion'].default_value = .25
    L.new(mp.outputs[0], nz.inputs['Vector'])
    mr = N.new('ShaderNodeMapRange'); mr.inputs['From Min'].default_value = .3; mr.inputs['From Max'].default_value = .7
    mr.inputs['To Min'].default_value = 1-vein*.35; mr.inputs['To Max'].default_value = 1.0
    L.new(nz.outputs[0], mr.inputs['Value'])
    vm = N.new('ShaderNodeVectorMath'); vm.operation = 'SCALE'
    L.new(rp.outputs[0], vm.inputs[0]); L.new(mr.outputs[0], vm.inputs['Scale'])
    bp = N.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = vein; bp.inputs['Distance'].default_value = .012
    L.new(nz.outputs[0], bp.inputs['Height'])
    nrm = bp.outputs[0]
    if crinkle:
        tc = N.new('ShaderNodeTexCoord')
        n2 = N.new('ShaderNodeTexNoise'); n2.inputs['Scale'].default_value = 9; n2.inputs['Detail'].default_value = 4; n2.inputs['Distortion'].default_value = 1.2
        L.new(tc.outputs['Object'], n2.inputs['Vector'])
        b2 = N.new('ShaderNodeBump'); b2.inputs['Strength'].default_value = crinkle; b2.inputs['Distance'].default_value = .03
        L.new(n2.outputs[0], b2.inputs['Height']); L.new(nrm, b2.inputs['Normal']); nrm = b2.outputs[0]
    p = principled(nt, Roughness=rough, Specular_IOR_Level=.3, Sheen_Weight=.25)
    L.new(vm.outputs[0], p.inputs['Base Color']); L.new(nrm, p.inputs['Normal'])
    t = N.new('ShaderNodeBsdfTranslucent'); L.new(vm.outputs[0], t.inputs[0]); L.new(nrm, t.inputs['Normal'])
    mx = N.new('ShaderNodeMixShader'); mx.inputs[0].default_value = transl
    L.new(p.outputs[0], mx.inputs[1]); L.new(t.outputs[0], mx.inputs[2]); L.new(mx.outputs[0], out.inputs['Surface'])
    return m

def emission_gradient(name, stops, strength=1.0, axis='Y', warp=0.0, scale=1.0, radial=None):
    """UV-driven emissive backdrop. stops: [(pos,color)]."""
    m, nt, out = new_mat(name); N, L = nt.nodes, nt.links
    uv = N.new('ShaderNodeUVMap')
    vec = uv.outputs[0]
    if warp:
        nz = N.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = scale; nz.inputs['Detail'].default_value = 1.0
        L.new(uv.outputs[0], nz.inputs['Vector'])
        sub = N.new('ShaderNodeVectorMath'); sub.operation = 'SUBTRACT'; sub.inputs[1].default_value = (.5, .5, .5)
        L.new(nz.outputs['Color'], sub.inputs[0])
        sc = N.new('ShaderNodeVectorMath'); sc.operation = 'SCALE'; sc.inputs['Scale'].default_value = warp
        L.new(sub.outputs[0], sc.inputs[0])
        ad = N.new('ShaderNodeVectorMath'); ad.operation = 'ADD'
        L.new(uv.outputs[0], ad.inputs[0]); L.new(sc.outputs[0], ad.inputs[1]); vec = ad.outputs[0]
    if radial:
        ds = N.new('ShaderNodeVectorMath'); ds.operation = 'DISTANCE'; ds.inputs[1].default_value = (*radial, 0)
        L.new(vec, ds.inputs[0]); fac = ds.outputs['Value']
    else:
        sp = N.new('ShaderNodeSeparateXYZ'); L.new(vec, sp.inputs[0]); fac = sp.outputs[axis]
    rp = N.new('ShaderNodeValToRGB'); rp.color_ramp.interpolation = 'B_SPLINE' if radial else 'EASE'
    e = rp.color_ramp.elements
    while len(e) < len(stops): e.new(.5)
    for el, (p, c) in zip(e, stops):
        el.position = p
    for el, (p, c) in zip(e, stops):
        el.color = (*c, 1)
    L.new(fac, rp.inputs[0])
    em = N.new('ShaderNodeEmission'); em.inputs[1].default_value = strength
    L.new(rp.outputs[0], em.inputs[0]); L.new(em.outputs[0], out.inputs['Surface'])
    return m

def quad(name, center, w, h, mat, rot=(math.pi/2, 0, 0)):
    V = [(-w/2, -h/2, 0), (w/2, -h/2, 0), (w/2, h/2, 0), (-w/2, h/2, 0)]
    ob = mesh_obj(name, V, [(0, 1, 2, 3)], mat, uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], smooth=False)
    ob.location = center; ob.rotation_euler = rot
    return ob

def sweep_floor(mat, width=30, front=-12, back=5, height=9, r=2.5):
    pts = [(front, 0), (back-r, 0)]
    for k in range(1, 25):
        t = k/24*math.pi/2
        pts.append((back-r+r*math.sin(t), r-r*math.cos(t)))
    pts.append((back, height))
    V, F = [], []
    for y, z in pts: V += [(-width/2, y, z), (width/2, y, z)]
    for i in range(len(pts)-1): F.append((2*i, 2*i+1, 2*i+3, 2*i+2))
    return mesh_obj('sweep', V, F, mat)

# ---------- objects ----------
def join_parent(obs, loc=(0, 0, 0), rot=(0, 0, 0), scale=1):
    e = bpy.data.objects.new('grp', None); bpy.context.collection.objects.link(e)
    for o in obs:
        if o.parent is None: o.parent = e
    e.location = loc; e.rotation_euler = rot; e.scale = (scale,)*3
    return e

def bottle(a, b, n, h, wall, base, shoulder, neck_r, neck_h, gmat, lmat=None, fill=.7, fil=.06, foot=.03, shoulder_drop=.0):
    """Hollow glass vessel with thick base and separate liquid volume. z=0 at foot."""
    top = h
    outer = [(a*.86, b*.86, n, 0, 0), (a, b, n, 0.0, foot+.02), (a, b, n, top-shoulder_drop, fil),
             (neck_r, neck_r, 2, top+shoulder, .02), (neck_r, neck_r, 2, top+shoulder+neck_h, .006)]
    ia, ib = a-wall, b-wall
    nr = neck_r*.68
    inner = [(nr, nr, 2, top+shoulder+neck_h, .006), (nr, nr, 2, top+shoulder-wall*.2, .02),
             (ia, ib, n, top-shoulder_drop-wall*.5, fil*.9), (ia, ib, n, base, fil*.9), (ia*.55, ib*.55, n, base-.0, 0)]
    prof = fillet_profile(outer+inner)
    g = loft('glass', prof, gmat)
    obs = [g]
    if lmat:
        e = .0015
        zt = base+(top-shoulder_drop-base)*fill
        lq = [(ia*.55, ib*.55, n, base-e, 0), (ia+e, ib+e, n, base-e, fil*.9), (ia+e, ib+e, n, zt+.006, .0),
              (ia-.012, ib-.012, n, zt-.001, .0), (ia*.7, ib*.7, n, zt-.002, 0)]
        obs.append(loft('liquid', fillet_profile(lq), lmat))
    return obs, top+shoulder+neck_h

def lathe(name, pts, mat, n=2, N=128):
    return loft(name, fillet_profile([(r, r, n, z, f) for r, z, f in pts]), mat, N=N)

def tube_path(name, pts, rad, mat, taper=None, res=14, twist_noise=0.0, resol=24):
    cu = bpy.data.curves.new(name, 'CURVE'); cu.dimensions = '3D'
    sp = cu.splines.new('NURBS'); sp.points.add(len(pts)-1)
    for i, p in enumerate(pts):
        sp.points[i].co = (*p, 1)
        sp.points[i].radius = taper[i] if taper else 1
    sp.use_endpoint_u = True; sp.order_u = min(4, len(pts)); sp.resolution_u = resol
    cu.bevel_depth = rad; cu.bevel_resolution = 8; cu.use_fill_caps = True
    ob = bpy.data.objects.new(name, cu); bpy.context.collection.objects.link(ob)
    if mat: cu.materials.append(mat)
    return ob

def nurbs_eval(pts, t):
    # uniform clamped cubic B-spline evaluation (matches blender's endpoint NURBS)
    P = [np.array(p, float) for p in pts]; n = len(P); k = min(4, n)
    kn = [0]*k+list(range(1, n-k+1))+[n-k+1]*k
    u = min(max(t, 0), 1-1e-6)*(n-k+1)
    def N_(i, d):
        if d == 1: return 1.0 if kn[i] <= u < kn[i+1] else 0.0
        a = kn[i+d-1]-kn[i]; b = kn[i+d]-kn[i+1]
        return ((u-kn[i])/a*N_(i, d-1) if a else 0)+((kn[i+d]-u)/b*N_(i+1, d-1) if b else 0)
    return sum(N_(i, k)*P[i] for i in range(n))

def petal(L, W, mat, curl0=0.3, curl1=0.8, cup=0.25, wide=0.6, point=1.0, ruffle=0.0, seed=0, nu=44, nv=30, fold=0.0, crease=0.0):
    """Petal rooted at origin, growing along +Z and opening toward +X.
    curl0: opening angle from vertical at root, curl1: added bend by the tip."""
    rnd = random.Random(seed)
    off = Vector((rnd.random()*50, rnd.random()*50, rnd.random()*50))
    cx = cz = 0.0
    V, UV, F = [], [], []
    for i in range(nu+1):
        u = i/nu
        ang = curl0+curl1*(u**1.6)
        if i:
            cx += math.sin(ang)*L/nu; cz += math.cos(ang)*L/nu
        tx, tz = math.sin(ang), math.cos(ang)
        nx, nz = -math.cos(ang), math.sin(ang)   # inner side normal (toward the flower axis)
        # width profile: narrow claw, widest at `wide`, rounded or pointed tip
        uu = u**(math.log(.5)/math.log(wide))
        w = W*(math.sin(math.pi*min(uu, .99999)))**(.62*point if uu > .5 else .85)
        w = max(w, W*.10*(1-u)**2+.0015)
        for j in range(nv+1):
            v = -1+2*j/nv
            lift = cup*W*(v*v)*(0.35+0.65*math.sin(math.pi*min(1, u*.9+.1)))
            lift += fold*W*abs(v)
            y = v*w*(1-.12*cup*v*v)
            edge = abs(v)**2*.8+max(0, u-.6)*1.6
            nn = noise.noise(Vector((u*2.6, v*1.5, 0))+off)
            n2 = noise.noise(Vector((u*6, v*5.5, 3))+off)
            lift += ruffle*W*(nn*.9+n2*.35)*edge
            lift += crease*W*noise.noise(Vector((u*1.2, v*9, 7))+off)*(.3+u)
            V.append((cx+nx*lift, y, cz+nz*lift)); UV.append((u, (v+1)/2))
    for i in range(nu):
        for j in range(nv):
            a = i*(nv+1)+j
            F.append((a, a+1, a+nv+2, a+nv+1))
    ob = mesh_obj('petal', V, F, mat, uvs=UV)
    s = ob.modifiers.new('s', 'SUBSURF'); s.levels = 1; s.render_levels = 1
    return ob

def flower(whorls, mat, seed=1, center=None):
    """whorls: list of dict(n, L, W, curl0, curl1, ...)"""
    rnd = random.Random(seed); obs = []
    for wi, wh in enumerate(whorls):
        wh = dict(wh); n = wh.pop('n'); phase = wh.pop('phase', wi*.5); jit = wh.pop('jit', .12); r0 = wh.pop('r0', .02)
        for k in range(n):
            kw = dict(wh)
            kw['L'] *= 1+rnd.uniform(-jit, jit)*.6; kw['W'] *= 1+rnd.uniform(-jit, jit)*.6
            kw['curl0'] += rnd.uniform(-jit, jit); kw['curl1'] += rnd.uniform(-jit, jit)*1.4
            p = petal(mat=mat, seed=seed*100+wi*20+k, **kw)
            ang = (k+phase)/n*2*math.pi+rnd.uniform(-jit, jit)*.6
            p.rotation_euler = (rnd.uniform(-.06, .06), 0, ang)
            p.location = (r0*math.cos(ang), r0*math.sin(ang), wi*-.004)
            obs.append(p)
    if center: obs += center
    return obs

def stamens(n, L, mat_f, mat_a, spread=.7, seed=3, r=.004, anther=.012):
    rnd = random.Random(seed); obs = []
    V = []
    for i in range(n):
        a = rnd.uniform(0, 2*math.pi); s = spread*math.sqrt(rnd.uniform(.12, 1)); l = L*rnd.uniform(.75, 1.1)
        d = Vector((math.sin(s)*math.cos(a), math.sin(s)*math.sin(a), math.cos(s)))
        b = d*l
        mid = Vector((d.x*.35, d.y*.35, d.z))*l*.55
        obs.append(tube_path('st', [(0, 0, 0), tuple(mid), tuple(b*.85), tuple(b)], r, mat_f, resol=6))
        bpy.ops.mesh.primitive_uv_sphere_add(segments=10, ring_count=8, radius=anther, location=b)
        o = bpy.context.object; o.scale = (.6, .6, 1.5); o.rotation_euler = (rnd.uniform(-1, 1), rnd.uniform(-1, 1), 0)
        o.data.materials.append(mat_a); bpy.ops.object.shade_smooth(); obs.append(o)
    return obs

def leaf_mat(name, c1, c2, transl=.3):
    return petal_mat(name, c1, c2, transl=transl, vein=.5, rough=.42)

def orient_z(ob, direction, loc, roll=0):
    q = Vector(direction).normalized().to_track_quat('Z', 'Y')
    ob.rotation_mode = 'QUATERNION'
    ob.rotation_quaternion = q @ Euler((0, 0, roll)).to_quaternion()
    ob.location = loc

def pear(mat, stem_mat, h=.95, seed=2):
    pts = [(.02, 0.045, 0), (.14, 0.0, .05), (.36, .12, .22), (.385, .34, .22), (.25, .62, .22), (.155, .84, .12), (.07, .935, .06), (.012, .905, 0)]
    ob = lathe('pear', pts, mat, N=96)
    s = h/.935
    for v in ob.data.vertices:
        p = v.co*s
        d = noise.noise(p*2.2+Vector((seed, 0, 0)))*.028
        r = Vector((p.x, p.y, 0))
        v.co = p+(r.normalized()*d if r.length > .03 else Vector())+Vector((.07*(p.z/h)**2, 0, 0))
    st = tube_path('pst', [(.07, 0, h*.94), (.075, 0, h*1.02), (.11, .01, h*1.10), (.17, .02, h*1.16)], .013, stem_mat, taper=[1, .8, .85, 1.5])
    return [ob, st]

def droplets(mat, count, region, seed=5, rmin=.006, rmax=.022, z=0):
    rnd = random.Random(seed); obs = []
    for _ in range(count):
        r = rmin+(rmax-rmin)*rnd.random()**2.5
        bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=16, radius=r,
            location=(rnd.uniform(*region[0]), rnd.uniform(*region[1]), z+r*.15))
        o = bpy.context.object; o.scale = (1, rnd.uniform(.85, 1.1), .55); o.data.materials.append(mat)
        bpy.ops.object.shade_smooth(); obs.append(o)
    return obs

def frond_shadow(light, target, frac, size, angle=0.0, n=15, seed=1, droop=.5, leaf=.50, width=.0115):
    """Palm-like spray, invisible to the camera, placed at `frac` of the way from light to target so
    its shadow lands on target. size = length of the shadow at the target."""
    Lp, T_ = Vector(light), Vector(target); s = size*frac
    mat = bpy.data.materials.get('cutm') or solid('cutm', (.02, .03, .02), rough=1)
    rnd = random.Random(seed); V, F = [], []
    def spine(t): return (t*s, -droop*s*t*t*.6)
    for i in range(n):
        t = .10+.9*i/(n-1); x, z = spine(t)
        sl = math.atan2(-droop*1.2*t, 1)
        for side in (1, -1):
            a = sl+side*(1.05-.55*t)+rnd.uniform(-.1, .1); l = s*leaf*math.sin(math.pi*(.22+.74*t))*rnd.uniform(.85, 1.1)
            b = len(V); K = 12
            for k in range(K+1):
                u = k/K; w = s*width*math.sin(math.pi*min(u**.8, 1))
                bend = -side*.10*l*u*u
                px = x+math.cos(a)*l*u-math.sin(a)*bend; pz = z+math.sin(a)*l*u+math.cos(a)*bend
                V += [(px-math.sin(a)*w, 0, pz+math.cos(a)*w), (px+math.sin(a)*w, 0, pz-math.cos(a)*w)]
            for k in range(K): F.append((b+2*k, b+2*k+1, b+2*k+3, b+2*k+2))
    for i in range(24):
        (x0, z0), (x1, z1) = spine(i/24), spine((i+1)/24); b = len(V); w = s*.007
        V += [(x0, 0, z0-w), (x1, 0, z1-w), (x1, 0, z1+w), (x0, 0, z0+w)]; F.append((b, b+1, b+2, b+3))
    ob = mesh_obj('frond', V, F, mat, smooth=False)
    ob.location = Lp+(T_-Lp)*frac; ob.rotation_euler = (0, angle, 0)
    ob.visible_camera = ob.visible_glossy = ob.visible_transmission = ob.visible_diffuse = False
    return ob
