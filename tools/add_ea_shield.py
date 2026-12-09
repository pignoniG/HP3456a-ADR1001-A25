#!/usr/bin/env python3
"""KiCad Python: REFGND shield pour on In1/In2 under the error amplifier (U2, R10, C9, C10, R11, C11, C12).
Tied to REFGND at ONE point only: a via in C9 pad 2, so no current flows in it."""
import sys
import pcbnew
P = sys.argv[1]
b = pcbnew.LoadBoard(P); MM = pcbnew.FromMM
net = b.FindNet('REFGND')
v = pcbnew.PCB_VIA(b); v.SetPosition(pcbnew.VECTOR2I_MM(113.58, 127.65))
v.SetWidth(MM(0.7)); v.SetDrill(MM(0.35)); v.SetNet(net); b.Add(v)
for layer in (pcbnew.In1_Cu, pcbnew.In2_Cu):
    z = pcbnew.ZONE(b); z.SetLayer(layer); z.SetNet(net); z.SetZoneName('EA_SHIELD')
    z.SetLocalClearance(MM(0.3)); z.SetMinThickness(MM(0.25)); z.SetPadConnection(pcbnew.ZONE_CONNECTION_FULL)
    z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS)
    ol = z.Outline(); ol.NewOutline()
    for (x, y) in ((110.5, 117.6), (128.4, 117.6), (128.4, 130.0), (110.5, 130.0)):
        ol.Append(MM(x), MM(y))
    b.Add(z)
pcbnew.SaveBoard(P, b)
print('shield zones + tie via added')
