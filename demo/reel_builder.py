"""People IN Counter reel (30 Dec 2026, forklift reject ke baad subject change).
Source: Pexels 6641527 store entrance, 1920x1080, segment 8.0-19.5s once
natural speed, no loop. Frames pehle dekhe: 4 log ek ek karke sliding
door se andar jate hain. Reject: 9206570 revolving door andhera/bheer.
Detection: existing yolov8l, person, filter+tracking src/counter.py,
door line cross = +1 entered. Layout horizontal full width zoom out,
title upar, counter neeche x80-820, safe zone x60-900/y240-1500."""
import asyncio, json, os, subprocess, sys
sys.path.insert(0, os.path.expanduser('~/.local/lib/python3.12/site-packages'))
ROOT = os.path.expanduser('~/workspace/cv-projects/people-in-out')
sys.path.insert(0, f'{ROOT}/src')
import cv2, numpy as np
from PIL import Image, ImageDraw, ImageFont
from counter import filter_people, Tracker

SRC = f'{ROOT}/assets/source_people_in.mp4'
OUT = f'{ROOT}/output'
MODEL = os.path.expanduser('~/workspace/cv-projects/checkout-queue-alert/assets/yolov8l.pt')
BED = os.path.expanduser('~/workspace/cv-projects/checkout-queue-alert/output/_bed_user.wav')
W, H, FPS = 1080, 1920, 30
START, DUR = 8.0, 11.5
FONT = '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'
FW, FH, FY = 1080, 608, 545
SC = FW / 1920.0
GREEN, RED, AMBER = (60,220,110), (255,60,60), (255,190,40)
def font(s): return ImageFont.truetype(FONT, s)
def text(d, xy, s, size, fill=(255,255,255), anchor='la'):
    d.text(xy, s, font=font(size), fill=fill, anchor=anchor, stroke_width=3, stroke_fill=(0,0,0))

cap = cv2.VideoCapture(SRC); sfps = cap.get(cv2.CAP_PROP_FPS)
cap.set(cv2.CAP_PROP_POS_FRAMES, int(START*sfps))
frames = []
while len(frames) < int(DUR*sfps):
    ok, f = cap.read()
    if not ok: break
    frames.append(f)
cap.release(); print('fps', sfps, 'frames', len(frames), flush=True)

cache = f'{OUT}/detections_inout.json'
if os.path.exists(cache):
    raw = {int(k): v for k, v in json.load(open(cache)).items()}
else:
    from ultralytics import YOLO
    model = YOLO(MODEL); raw = {}
    for i in range(0, len(frames), 6):
        r = model.predict(frames[i], classes=[0], imgsz=960, conf=0.35, verbose=False)[0]
        raw[i] = filter_people([[float(v) for v in b] for b in r.boxes.xyxy])
        print(f'{i/sfps:.1f}s people {len(raw[i])}', flush=True)
    json.dump({str(k): v for k, v in raw.items()}, open(cache,'w'), indent=1)

# tracking over sampled frames -> per-key (tid, box, counted), entered timeline
keys = sorted(raw); tracker = Tracker(); tracked = {}; entered_at = {}
for k in keys:
    tracked[k] = tracker.update(filter_people(raw[k]), k/sfps)
    entered_at[k] = (tracker.entered, tracker.exited)
events = tracker.events
metrics = {'source':'Pexels 6641527 1920x1080 segment 8.0-19.5s once, no loop',
 'people_in': tracker.entered, 'people_out': tracker.exited, 'events': events,
 'duration_s': DUR, 'model':'yolov8l existing, person, door-line tracking'}
json.dump(metrics, open(f'{OUT}/metrics.json','w'), indent=1); print(metrics, flush=True)

total = int(FPS*DUR)
writer = cv2.VideoWriter(f'{OUT}/_silent.mp4', cv2.VideoWriter_fourcc(*'mp4v'), FPS, (W,H))
cover, check = None, {}
for i in range(total):
    t = i/FPS; fi = min(int(t*sfps), len(frames)-1); f = frames[fi]
    dk = max([k for k in keys if k <= fi], default=0)
    people = tracked[dk]; entered, exited = entered_at[dk]
    flash = [kind for e,kind in events if 0 <= t-e < 1.0]
    bg = cv2.GaussianBlur(cv2.resize(f,(W,H)),(61,61),0); bg=(bg*0.35).astype(np.uint8)
    canvas = Image.fromarray(cv2.cvtColor(bg, cv2.COLOR_BGR2RGB))
    full = Image.fromarray(cv2.cvtColor(cv2.resize(f,(FW,FH),interpolation=cv2.INTER_CUBIC), cv2.COLOR_BGR2RGB))
    canvas.paste(full,(0,FY)); d = ImageDraw.Draw(canvas,'RGBA')
    d.rectangle([0,FY,W,FY+4],fill=GREEN); d.rectangle([0,FY+FH-4,W,FY+FH],fill=GREEN)
    # door line
    dx = 0.36*FW
    d.line([dx,FY+40,dx,FY+FH-40], fill=AMBER+(255,), width=6)
    text(d,(dx+14,FY+48),'DOOR',34,fill=AMBER)
    text(d,(80,258),"WHO'S INSIDE?",64,fill=(255,70,70))
    text(d,(80,334),'CAMERA COUNTS.',64)
    chip, fill = ((f'+1 IN  =  {entered} INSIDE', GREEN) if flash and flash[0]=='in'
                  else (f'+1 OUT  =  {entered-exited} INSIDE', RED) if flash
                  else ('WATCH THE DOOR...', AMBER))
    d.rounded_rectangle([80,418,820,486],18,fill=fill)
    text(d,(450,452),chip,40,fill=(10,10,10),anchor='mm')
    for tid,b,counted in people:
        x1,y1=b[0]*SC,FY+b[1]*SC; x2,y2=min(b[2]*SC,1076),FY+min(b[3]*SC,FH-6)
        col = GREEN if counted=='in' else RED if counted=='out' else AMBER
        d.rectangle([x1,y1,x2,y2],outline=col,width=6)
        bx=max(80,min(820-64,x1)); by=max(FY+14,y1+10)
        d.ellipse([bx,by,bx+64,by+64],fill=col,outline=(255,255,255),width=3)
        text(d,(bx+32,by+32),str(tid),36,fill=(10,10,10),anchor='mm')
    d.rounded_rectangle([80,1190,820,1485],24,fill=(10,14,20,225),outline=GREEN,width=3)
    text(d,(115,1222),'PEOPLE IN',44,fill=(90,255,140))
    text(d,(775,1214),str(entered),64,fill=(90,255,140),anchor='ra')
    text(d,(115,1298),'PEOPLE OUT',42,fill=(255,120,120))
    text(d,(775,1298),str(exited),52,fill=(255,120,120),anchor='ra')
    text(d,(115,1368),'INSIDE NOW',44,fill=(200,210,220))
    text(d,(775,1368),str(entered-exited),52,fill=AMBER,anchor='ra')
    text(d,(115,1438),'For stores & malls  •  Muneer Ul Hassan',29,fill=(200,210,220))
    if i==int(FPS*10): cover=canvas.copy()
    for sec in (2,5,8,11):
        if i==int(FPS*sec): check[sec]=canvas.copy()
    writer.write(cv2.cvtColor(np.array(canvas),cv2.COLOR_RGB2BGR))
writer.release()
cover.save(f'{OUT}/people_in_cover.jpg',quality=92)
tile=Image.new('RGB',(1080,480),(0,0,0))
for j,sec in enumerate((2,5,8,11)): tile.paste(check[sec].resize((270,480)),(j*270,0))
tile.save(f'{OUT}/check_tile.jpg',quality=90)
sz=check[11].copy(); ImageDraw.Draw(sz).rectangle([60,240,900,1500],outline=(0,255,0),width=6)
sz.save(f'{OUT}/safezone_check.jpg',quality=90)

VO=("Wait. How many people are inside your store right now? Watch the door. "
    "Two walk in. One walks out. The camera counts in and out, live. "
    "You always know exactly who is inside.")
async def tts():
    import edge_tts, ssl, edge_tts.communicate as ec
    ec.SSL_CTX=ssl.create_default_context(cafile=os.environ.get('SSL_CERT_FILE'))
    await edge_tts.Communicate(VO,'en-US-GuyNeural',rate='+8%',pitch='-8Hz',
        proxy=os.environ.get('https_proxy') or os.environ.get('HTTPS_PROXY')).save(f'{OUT}/_vo.mp3')
if not os.path.exists(f'{OUT}/_vo.mp3'): asyncio.run(tts())
subprocess.run(['ffmpeg','-y','-v','error','-i',f'{OUT}/_silent.mp4','-i',f'{OUT}/_vo.mp3',
 '-stream_loop','-1','-i',BED,'-filter_complex',
 '[1:a]adelay=300|300,volume=1.05[vo];[2:a]volume=0.55[m];[vo][m]amix=inputs=2:duration=first:dropout_transition=0,loudnorm=I=-16:TP=-1.5:LRA=11[a]',
 '-map','0:v','-map','[a]','-c:v','libx264','-pix_fmt','yuv420p','-r','30','-b:v','8M',
 '-c:a','aac','-t',str(DUR),f'{OUT}/people_inout_counter_reel.mp4'],check=True)
print('done in',tracker.entered,'out',tracker.exited,'events',events)
