import sys, pcbnew
P = sys.argv[1]; b = pcbnew.LoadBoard(P); V = pcbnew.VECTOR2I_MM; MM = pcbnew.FromMM
def trk(net, L, pts, w=0.3):
    for a, c in zip(pts, pts[1:]):
        t = pcbnew.PCB_TRACK(b); t.SetStart(V(*a)); t.SetEnd(V(*c)); t.SetWidth(MM(w)); t.SetLayer(L); t.SetNet(b.FindNet(net)); b.Add(t)
# R8 current path: star via -> B.Cu -> across the bridge -> R8 pad 1 (bottom side)
trk('/ZGND', pcbnew.B_Cu, [(113.63, 98.53), (115.40, 98.53), (115.40, 112.04), (116.20, 112.04)])
# R8 pad 2 (-15V, bottom) -> via -> -15V trace on top
v = pcbnew.PCB_VIA(b); v.SetPosition(V(116.70, 115.25)); v.SetWidth(MM(0.7)); v.SetDrill(MM(0.35)); v.SetNet(b.FindNet('-15V')); b.Add(v)
trk('-15V', pcbnew.B_Cu, [(116.20, 114.96), (116.70, 115.25)])
pcbnew.SaveBoard(P, b); print('routed')
