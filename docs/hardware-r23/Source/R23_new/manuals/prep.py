import trimesh, numpy as np, pickle, sys, time
out = {}
s = trimesh.load('/mnt/project-files/hw_r22/assembly_check_2026-12-12/Assembly_robot_coords.3mf')
for n, g in s.dump(concatenate=False) if False else []: pass
# use graph to apply transforms
for node in s.graph.nodes_geometry:
    T, gname = s.graph[node]
    g = s.geometry[gname].copy(); g.apply_transform(T)
    out['asm:' + gname] = (np.asarray(g.vertices, float), np.asarray(g.faces, int))
print('asm', len(out))
s = trimesh.load('/mnt/project-files/hw_r22/bolt_fix_2026-12-08/PhotoBuddy_HW_R22/Assembly/Camera_Lift_Assembly_q100.3mf')
for node in s.graph.nodes_geometry:
    T, gname = s.graph[node]
    g = s.geometry[gname].copy(); g.apply_transform(T)
    nf = len(g.faces); tgt = min(nf, 3000 if 'rod' not in gname else 300)
    if nf > tgt:
        g = g.simplify_quadric_decimation(face_count=tgt)
    out['lift:' + gname] = (np.asarray(g.vertices, float), np.asarray(g.faces, int))
    print(gname, nf, '->', len(g.faces))
pickle.dump(out, open('/tmp/r23/data/meshes.pkl', 'wb'))
