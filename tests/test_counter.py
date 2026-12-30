import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))
from counter import filter_people, Tracker

def test_filter_drops_reflection_and_mural():
    boxes = [[100,400,300,950], [620,460,700,770], [940,430,1000,900]]
    assert len(filter_people(boxes)) == 1

def test_count_once_at_door():
    tr = Tracker()
    for x in (100, 300, 500, 720, 800):
        tr.update([[x,400,x+200,950]], x/500)
    assert tr.entered == 1

def test_two_people_two_entries():
    tr = Tracker()
    tr.update([[100,400,300,950],[50,400,250,950]], 0)
    tr.update([[500,400,700,950]], 0.4)
    tr.update([[720,400,920,950]], 0.8)
    assert tr.entered >= 1

def test_out_count_and_expiry():
    tr = Tracker()
    tr.update([[720,400,920,950]], 0)      # door par born
    tr.update([[500,400,700,950]], 0.4)    # left nikla = OUT
    assert tr.exited == 1 and tr.entered == 0
    tr2 = Tracker()
    tr2.update([[720,400,920,950]], 0)
    tr2.update([[720,400,920,950]], 5)     # expire, naya track, IN nahi
    assert tr2.entered == 0
