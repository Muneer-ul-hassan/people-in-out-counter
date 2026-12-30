"""People entering counter: filter + nearest-centre tracking.
Count +1 jab tracked banda door line (centre x >= 0.36 frame width)
cross kare. Filter: height>=0.35 frame (door reflection/far chhoti
false boxes bahar), width>=0.03 frame (mural wali patli box bahar)."""
DOOR_X = 0.36
OUT_X = 0.32

def filter_people(boxes, fw=1920, fh=1080):
    out = []
    for b in boxes:
        w, h = b[2]-b[0], b[3]-b[1]
        if h >= 0.35*fh and w >= 0.035*fw and not (b[0] >= 0.385*fw and w <= 0.06*fw):
            out.append(b)
    # dedupe overlap IoU>0.5
    keep = []
    for b in sorted(out, key=lambda b: -(b[2]-b[0])*(b[3]-b[1])):
        dup = False
        for k in keep:
            ix = max(0, min(b[2], k[2])-max(b[0], k[0]))
            iy = max(0, min(b[3], k[3])-max(b[1], k[1]))
            inter = ix*iy
            union = (b[2]-b[0])*(b[3]-b[1])+(k[2]-k[0])*(k[3]-k[1])-inter
            if union and inter/union > 0.5:
                dup = True; break
        if not dup:
            keep.append(b)
    return sorted(keep, key=lambda b: b[0])

class Tracker:
    def __init__(self, fw=1920):
        self.fw = fw; self.tracks = {}; self.next_id = 1
        self.entered = 0; self.exited = 0; self.events = []
    def update(self, boxes, t):
        centres = [((b[0]+b[2])/2, (b[1]+b[3])/2) for b in boxes]
        pairs = []
        for tid, tr in list(self.tracks.items()):
            if t - tr.get('seen', t) > 0.6:
                continue
            for j, c in enumerate(centres):
                d = ((c[0]-tr['c'][0])**2 + (c[1]-tr['c'][1])**2) ** 0.5
                if d < 0.18*self.fw:
                    pairs.append((d, tid, j))
        assigned = {}
        for d, tid, j in sorted(pairs):
            if tid not in assigned and j not in assigned.values():
                assigned[tid] = j
        result = []
        for j, b in enumerate(boxes):
            tid = [k for k, v in assigned.items() if v == j]
            if tid:
                tid = tid[0]
            else:
                tid = self.next_id; self.next_id += 1
                self.tracks[tid] = {'c': centres[j], 'seen': t, 'counted': None, 'max_x': centres[j][0]}
            tr = self.tracks[tid]; prev_x = tr['c'][0]; tr['c'] = centres[j]; tr['seen'] = t; tr['max_x'] = max(tr.get('max_x',0), centres[j][0])
            cx = centres[j][0]
            if tr['counted'] is None and prev_x < DOOR_X*self.fw <= cx:
                tr['counted'] = 'in'; self.entered += 1
                self.events.append((round(t, 2), 'in'))
            elif (tr['counted'] is None and tr['max_x'] >= DOOR_X*self.fw
                  and cx < OUT_X*self.fw):
                tr['counted'] = 'out'; self.exited += 1
                self.events.append((round(t, 2), 'out'))
            result.append((tid, b, tr['counted']))
        return result
