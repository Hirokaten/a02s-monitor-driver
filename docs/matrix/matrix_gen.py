import os, random
root = os.path.dirname(os.path.abspath(__file__))
random.seed(23)
GLY="0123478ABCFHKLXYZ#%*+=:.|/{}[]アカサタナハマヤ"
G_DIM="#0d3b16"; G_MID="#2ea043"; G_HI="#3fb950"; G_LEAD="#d6ffe0"; SUB="#3fb950"

def rain(W, H, step=18, fs=15, seed=0):
    random.seed(seed)
    out=[]
    for x in range(8, W-6, step):
        n=random.randint(max(4,H//24), H//14+2); colh=n*16
        dur=round(random.uniform(3.0,7.0),2); ph=round(random.uniform(0,dur),2)
        ts=[]
        for k in range(n):
            ts.append(f'<tspan x="{x}" dy="16">{random.choice(GLY)}</tspan>')
        ts[-1]=ts[-1].replace('<tspan','<tspan fill="'+G_LEAD+'"')
        out.append(f'<text font-size="{fs}" fill="url(#mg)" opacity="0.8">{"".join(ts)}'
          f'<animateTransform attributeName="transform" type="translate" dur="{dur}s" begin="-{ph}s" '
          f'repeatCount="indefinite" values="0 {-colh};0 {H+16}"/></text>')
    return "".join(out)

DEFS=('<defs><linearGradient id="mg" x1="0" y1="0" x2="0" y2="1">'
      f'<stop offset="0" stop-color="{G_DIM}"/><stop offset="0.7" stop-color="{G_MID}"/>'
      f'<stop offset="1" stop-color="{G_HI}"/></linearGradient>'
      '<pattern id="scan" width="3" height="3" patternUnits="userSpaceOnUse">'
      '<rect width="3" height="3" fill="#000" fill-opacity="0"/><rect width="3" height="1.3" fill="#001200" fill-opacity="0.55"/></pattern></defs>')

# ---------- TITLE ----------
W,H=760,220
T="hackerphone"; S="a02s // wifi monitor + packet injection // internal chip"
title=(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" '
 f'font-family="Consolas,\'SFMono-Regular\',Menlo,monospace">{DEFS}'
 f'<rect width="{W}" height="{H}" fill="#010703"/>'
 f'{rain(W,H,step=17,seed=1)}'
 # dark band behind title so text is crisp
 f'<rect x="0" y="78" width="{W}" height="74" fill="#010703" opacity="0.74"/>'
 f'<rect x="0" y="78" width="{W}" height="74" fill="url(#mg)" opacity="0.05"/>'
 # title glow stack
 f'<text x="{W/2}" y="120" text-anchor="middle" font-size="64" font-weight="bold" fill="{G_HI}" opacity="0.30">{T}</text>'
 f'<text x="{W/2}" y="119" text-anchor="middle" font-size="64" font-weight="bold" fill="{G_HI}" opacity="0.5">{T}</text>'
 f'<text x="{W/2}" y="118" text-anchor="middle" font-size="64" font-weight="bold" fill="{G_LEAD}">{T}</text>'
 f'<text x="{W/2}" y="150" text-anchor="middle" font-size="15" fill="{SUB}" letter-spacing="1">{S}</text>'
 f'<rect x="{W/2+214}" y="138" width="9" height="15" fill="{G_LEAD}"><animate attributeName="opacity" dur="0.9s" repeatCount="indefinite" values="1;1;0;0" keyTimes="0;0.5;0.5;1" calcMode="discrete"/></rect>'
 f'<text x="{W/2}" y="184" text-anchor="middle" font-size="12" fill="#2ea043">[ no external hardware ]  [ lab use only ]  [ 2.4 GHz ]</text>'
 f'<rect width="{W}" height="{H}" fill="url(#scan)" opacity="0.4"/></svg>')
open(os.path.join(root,'title.svg'),'w',encoding='utf-8').write(title)

# ---------- DIVIDER ----------
W2,H2=760,58
div=(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W2} {H2}" width="{W2}" height="{H2}" '
 f'font-family="Consolas,monospace">{DEFS}<rect width="{W2}" height="{H2}" fill="#010703"/>'
 f'{rain(W2,H2,step=16,fs=14,seed=5)}'
 f'<rect width="{W2}" height="{H2}" fill="url(#scan)" opacity="0.4"/></svg>')
open(os.path.join(root,'divider.svg'),'w',encoding='utf-8').write(div)
print("wrote matrix title.svg + divider.svg")
