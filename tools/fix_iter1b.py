import sys, pcbnew
P = sys.argv[1]; b = pcbnew.LoadBoard(P); mm = pcbnew.ToMM
for t in list(b.GetTracks()):
    if t.GetClass() == 'PCB_VIA' and abs(mm(t.GetPosition().x) - 113.97) < 0.02 and abs(mm(t.GetPosition().y) - 111.31) < 0.02:
        b.Remove(t); print('via removed')
pcbnew.SaveBoard(P, b); print('saved')
