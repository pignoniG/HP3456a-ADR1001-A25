"""One-shot (2026-12-08): remove the dangling 0.01 mm REFGND stub inside C13 pad 2 and move the C13 reference
to a clear spot, hidden like the other island references.  usage: fix_silk_stub.py board.kicad_pcb [visible]"""
import sys

import pcbnew

mm, MM = pcbnew.ToMM, pcbnew.VECTOR2I_MM
fn = sys.argv[1]
b = pcbnew.LoadBoard(fn)
tracks = list(b.GetTracks())                      # snapshot before any Remove()
pad = [p for p in b.FindFootprintByReference('C13').Pads() if p.GetNetname() == 'REFGND'][0]
stubs = [t for t in tracks if t.GetClass() == 'PCB_TRACK' and t.GetNetname() == 'REFGND' and t.GetLayer() == pcbnew.F_Cu
         and mm(t.GetLength()) < 0.05 and pad.HitTest(t.GetStart()) and pad.HitTest(t.GetEnd())]   # wholly inside C13 pad 2
for t in stubs:
    print('removing stub', t.GetNetname(), (mm(t.GetStart().x), mm(t.GetStart().y)), (mm(t.GetEnd().x), mm(t.GetEnd().y)))
    b.Remove(t)
assert len(stubs) == 1, stubs
f = b.FindFootprintByReference('C13')
r = f.Reference()
r.SetPosition(MM(122.35, 106.05))
r.SetTextAngleDegrees(0)
r.SetVisible(len(sys.argv) > 2 and sys.argv[2] == 'visible')
b.Save(fn)
print('C13 reference at (122.35, 106.05), visible =', r.IsVisible())
