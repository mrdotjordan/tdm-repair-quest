import bpy, sys, numpy as np
names = sys.argv[sys.argv.index('--')+1].split(','); out = sys.argv[-1]
arrs = []
for n in names:
    im = bpy.data.images.load('/tmp/b3d/close/'+n+'.png'); w, h = im.size
    arrs.append(np.array(im.pixels[:]).reshape(h, w, 4)[::-1, :, :3][::2, ::2])
rows = [np.concatenate(arrs[i:i+2], 1) for i in range(0, len(arrs), 2)]
if rows[-1].shape != rows[0].shape: rows[-1] = np.concatenate([rows[-1], np.ones_like(arrs[0])], 1)
s = np.concatenate(rows, 0); H, W, _ = s.shape
o = bpy.data.images.new('s', W, H); o.pixels[:] = np.concatenate([s[::-1], np.ones((H, W, 1))], 2).ravel()
o.filepath_raw = out; o.file_format = 'JPEG'; o.save()
