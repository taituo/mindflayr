"""The mindflayr logo: an open hand crawling over a transcript, Bayer-dithered.

Usage: python3 site/logo.py SCALE [OUT.png]   (needs numpy and pillow)
"""
import numpy as np, sys
from PIL import Image
N = 200                     # dither pixels
y, x = np.mgrid[0:N, 0:N].astype(np.float32) + .5

def cap(ax, ay, bx, by, ra, rb):
    px, py = x-ax, y-ay; dx, dy = bx-ax, by-ay
    h = np.clip((px*dx+py*dy)/(dx*dx+dy*dy), 0, 1)
    return np.hypot(px-dx*h, py-dy*h) - (ra+(rb-ra)*h)
def smin(a, b, k):
    h = np.clip(.5+.5*(b-a)/k, 0, 1); return b+(a-b)*h - k*h*(1-h)

# wrist from the top, palm, five crawling fingers that arch and touch the record line
d = cap(100, -10, 100, 50, 17, 22)
palm = np.hypot((x-100)/1.15, (y-74)/0.95) - 27
d = smin(d, palm, 8)
tips = []
fingers = [  # base point, segment angles (deg, 0=down, + = right), lengths, radius
    ((74, 76),  [-82, -48, -12], [22, 18, 14], 7.2),   # thumb, reaching out left
    ((82, 92),  [-50, -14, 10],  [24, 24, 17], 6.2),
    ((98, 98),  [-12, 2, 14],    [27, 27, 18], 6.4),
    ((114, 94), [30, 8, -8],     [25, 24, 17], 6.0),
    ((127, 82), [66, 30, 4],     [21, 19, 14], 5.2),
]
for (bx, by), angs, lens, r in fingers:
    px_, py_ = bx, by
    fd = None
    for i, (a, L) in enumerate(zip(angs, lens)):
        t = np.radians(a)
        nx, ny = px_ + L*np.sin(t), py_ + L*np.cos(t)
        r0, r1 = r*(1-.12*i), r*(1-.12*(i+1))
        seg = cap(px_, py_, nx, ny, r0, r1)
        fd = seg if i == 0 else smin(fd, seg, 2.0)
        px_, py_ = nx, ny
    d = smin(d, fd, 3.0) if len(tips) == 0 else np.minimum(d, smin(palm, fd, 4.0))
    tips.append((px_, py_))

inside = d < 0
# fake relief: height from distance, normal from gradient
hgt = np.sqrt(np.clip(-d/9, 0, 1))
gy, gx = np.gradient(hgt)
nz = np.ones_like(hgt)*.35
nrm = np.sqrt(gx*gx+gy*gy+nz*nz)
L1 = np.array([-.55, -.65, .5]); L1 /= np.linalg.norm(L1)
diff = np.clip((-gx*L1[0] - gy*L1[1] + nz*L1[2])/nrm, 0, 1)
rim = np.clip((gy)/nrm*2.2, 0, 1)            # light rising from the record below
skin = .24 + .62*diff**1.2 + .38*rim
# knuckle creases
for (bx, by), angs, lens, r in fingers:
    skin -= .10*np.exp(-((x-bx)**2+(y-by)**2)/18)

# background: fog, ripples from each fingertip, a dithered transcript at the bottom
rng = np.random.default_rng(7)
def fbm(s):
    v = np.zeros_like(x); a = .5
    for o in range(4):
        g = rng.random((N//s+2, N//s+2)).astype(np.float32)
        im = np.array(Image.fromarray((g*255).astype(np.uint8)).resize((N, N), Image.BICUBIC), np.float32)/255
        v += a*im; a *= .5; s = max(2, s//2)
    return v
fog = fbm(40)
bg = .03 + .10*fog*(y/N)
ripple = np.zeros_like(x)
for tx, ty in tips:
    r = np.hypot(x-tx, (y-ty)*1.9)
    ripple += np.clip(np.cos(r*.55)*.5+.5, 0, 1)**6 * np.exp(-r/30) * (y > ty-6)
bg += .30*ripple
# transcript rows: short dashes of "text" on lines below the fingertips
line_y = [148, 156, 164, 172, 180, 188]
txt = np.zeros_like(x)
for j, ly in enumerate(line_y):
    row = (np.abs(y-ly) < 1.0)
    words = (np.sin(x*.9 + j*3.1) + np.sin(x*.37 + j*1.7) + .6*np.sin(x*.13+j)) > -.2
    fade = np.clip(1 - np.abs(x-100)/(70+12*j), 0, 1)
    txt += row*words*fade*(.62 - .07*j)
bg += txt
# a lit band where the fingers touch the record
contact = sum(np.exp(-((x-tx)**2/30 + (y-ty)**2/6)) for tx, ty in tips)
skin *= .30 + .70*np.clip((y-6)/50, 0, 1)**1.4          # forearm sinks into the dark
bg *= 1 - .55*np.clip(np.hypot(x-100, y-115)/130, 0, 1)**2  # vignette
v = np.where(inside, skin, bg)
v = np.clip(v, 0, 1)

# ordered dither (Bayer 8x8) into the slmradar "acid rain" ramp, red signal at the fingertips
B = np.array([0,32,8,40,2,34,10,42,48,16,56,24,50,18,58,26,12,44,4,36,14,46,6,38,60,28,52,20,62,30,54,22,
              3,35,11,43,1,33,9,41,51,19,59,27,49,17,57,25,15,47,7,39,13,45,5,37,63,31,55,23,61,29,53,21]).reshape(8,8)
B = (B+.5)/64
th = B[(np.arange(N)%8)[:,None], (np.arange(N)%8)[None,:]]
ramp = ['#040608','#090e12','#0f181d','#172429','#243437','#414a45','#86714f','#d9a35b','#f1d29a']
P = np.array([[int(h[i:i+2],16) for i in (1,3,5)] for h in ramp], np.uint8)
q = v*(len(P)-1); k = np.floor(q).astype(int); k = np.minimum(k + ((q-k) > th), len(P)-1)
img = P[k]
sig = (contact > .25) & (th < np.clip(contact, 0, 1)*.9)
img[sig & ~inside] = (196, 68, 47)
img[(contact > .6) & inside & (th < .5)] = (196, 68, 47)
scale = int(sys.argv[1]) if len(sys.argv) > 1 else 4
Image.fromarray(img).resize((N*scale, N*scale), Image.NEAREST).save(sys.argv[2] if len(sys.argv) > 2 else f'mindflayr-{N*scale}.png')
print('ok')
