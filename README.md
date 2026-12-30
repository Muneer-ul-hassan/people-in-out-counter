# People IN / OUT Counter

Ek store entrance camera se live count: kitne log andar gaye, kitne bahar
aaye, aur abhi andar kitne hain. Buyer: retail stores, malls, hospitals,
supermarkets (UK pehle). Problem: manual tally galat hota hai, manager ko
live occupancy pata nahi hoti.

## Kaise chalta hai
- YOLOv8l person detection (existing model, naya download nahi)
- Filter: door reflection / mural wali false boxes bahar (`src/counter.py`)
- Nearest-centre tracking with expiry; door line cross = IN +1,
  door se nikal kar left = OUT +1
- Dashboard: PEOPLE IN / PEOPLE OUT / INSIDE NOW, hamesha events se match

## Demo footage
Pexels free licence https://www.pexels.com/video/6641527/ segment 8.0-19.5s
ek dafa natural speed, repeat/loop nahi. Is clip mein IN 2, OUT 1,
INSIDE 1 — asal detection se, frame tile se verify.

## Honest limits
- Door line per-camera calibrate hoti hai; overlapping log merge ho sakte hain
- Door ke andar khada banda sliver box ki wajah se count nahi hota jab tak
  bahar na nikle (yehi product logic hai)
- Production version buyer ke entrance camera par calibrate hoga

## Run
`python3 demo/reel_builder.py` (detections cache output/ mein hai)
Tests: `tests/test_counter.py` — 4 pass.
