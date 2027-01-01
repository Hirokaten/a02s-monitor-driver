import os, math
root = os.path.dirname(os.path.abspath(__file__))

CW, LH, FS = 9.0, 20.0, 15
PAD_X, PAD_Y = 20, 30
CARD_W = 780
FRAMES = 48
LOOP = 6.0           # seconds -> 8 fps, smooth counters

GREEN="#3fb950"; DIM="#6e7681"; GREY="#8b949e"; BLUE="#58a6ff"
YEL="#d29922"; RED="#f85149"; TXT="#c9d1d9"

COL = dict(BSSID=(1,17), PWR=(20,4), BEAC=(26,8), DATA=(36,6),
           CH=(45,3), ENC=(49,5), ESSID=(56,14))
ST = dict(BSSID=1, STATION=20, PWR=40, LOST=46, FRAMES=54)
ST_W = 7

def X(col): return PAD_X + col*CW

# bssid, channel, enc, base_pwr, beac_rate, base_data, data_rate
aps_base = [
    ("AA:BB:CC:DD:EE:FF", 3,  "WPA2", -41, 7, 210, 9),
    ("22:33:44:55:66:77", 1,  "WPA2", -58, 5,  34, 2),
    ("11:22:33:44:55:66", 6,  "WPA2", -71, 4,  12, 1),
    ("99:88:77:66:55:44", 11, "WPA3", -49, 6, 140, 4),
    ("DE:AD:BE:EF:00:11", 9,  "WPA2", -77, 3,   3, 0),
]
client = "9A:1F:C4:0B:77:3C"

EN = ["Pretty_Fly_4_a_WiFi", "FBI_surveillance_van", "Martin_Router_King",
      "LAN_before_time", "definitely_not_a_trap"]
UK = ["Доброго_вечора_ми_з_вайфаю", "Зеленський_обіцяв_5G", "СБУ_слухає",
      "Слава_Вайфаю", "Пароль_за_борщ"]

def esc(s): s=str(s); return s.replace("&","&amp;").replace("<","&lt;").replace(">","&gt;")
def pwr_col(p): return GREEN if p>=-55 else (YEL if p>=-70 else RED)

def build(ssids, outfile):
    aps = [(b,ch,enc,ssids[i],bp,br,bd,dr) for i,(b,ch,enc,bp,br,bd,dr) in enumerate(aps_base)]

    rowN = 2 + 1 + len(aps) + 3 + 1
    maxessid = max(len(a[3]) for a in aps)
    right = max(COL["ESSID"][0] + maxessid, ST["FRAMES"] + ST_W)
    W = max(CARD_W, int(X(right) + PAD_X))
    Hh = int(PAD_Y + rowN*LH + 14)

    def txt(col,y,s,fill):
        return f'<text x="{X(col):.0f}" y="{y:.0f}" fill="{fill}">{esc(s)}</text>'

    out=[f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {Hh}" width="{W}" height="{Hh}" xml:space="preserve" font-family="SFMono-Regular,Consolas,Menlo,monospace" font-size="{FS}">']
    out.append(f'<rect x="1" y="1" width="{W-2}" height="{Hh-2}" rx="10" fill="#0d1117" stroke="#30363d"/>')

    y_status = PAD_Y
    y_head   = PAD_Y + LH*2
    y_ap0    = y_head + LH
    y_sthead = y_ap0 + len(aps)*LH + LH
    y_st0    = y_sthead + LH

    # static header
    for key,label in [("BSSID","BSSID"),("PWR","PWR"),("BEAC","Beacons"),("DATA","#Data"),("CH","CH"),("ENC","ENC"),("ESSID","ESSID")]:
        out.append(txt(COL[key][0], y_head, label, DIM))
    # static AP fields
    for i,(b,ch,enc,essid,*_ ) in enumerate(aps):
        y=y_ap0+i*LH
        out.append(txt(COL["BSSID"][0], y, b, TXT))
        out.append(txt(COL["CH"][0],    y, ch, DIM))
        out.append(txt(COL["ENC"][0],   y, enc, GREY))
        out.append(txt(COL["ESSID"][0], y, essid, BLUE))
    # station static
    for col,label in [(ST["BSSID"],"BSSID"),(ST["STATION"],"STATION"),(ST["PWR"],"PWR"),(ST["LOST"],"Lost"),(ST["FRAMES"],"Frames")]:
        out.append(txt(col, y_sthead, label, DIM))
    out.append(txt(ST["BSSID"],   y_st0, aps[0][0], TXT))
    out.append(txt(ST["STATION"], y_st0, client,    TXT))

    # animated frames
    for f in range(FRAMES):
        a=f/FRAMES; b=(f+1)/FRAMES
        kt=f"0;{a:.4f};{a:.4f};{b:.4f};{b:.4f};1"
        g=[f'<g opacity="0"><animate attributeName="opacity" dur="{LOOP}s" repeatCount="indefinite" values="0;0;1;1;0;0" keyTimes="{kt}" calcMode="discrete"/>']
        hop=[1,6,11,6][(f//4)%4]; sec=5+f
        status=f"[ CH {hop:>2} ][ Elapsed: {sec//60}:{sec%60:02d} ][ 2.4 GHz ][ internal chip ]"
        g.append(f'<text x="{X(1):.0f}" y="{y_status:.0f}" fill="{GREEN}">{esc(status)}</text>')
        for i,(bb,ch,enc,essid,bp,br,bd,dr) in enumerate(aps):
            y=y_ap0+i*LH
            pwr=int(round(bp+3*math.sin(f*0.35+i*1.3)))
            beac=br*f + [120,40,15,90,5][i]
            data=bd + int(dr*f*0.6)
            g.append(f'<text x="{X(COL["PWR"][0]):.0f}" y="{y:.0f}" fill="{pwr_col(pwr)}">{pwr:>4}</text>')
            g.append(f'<text x="{X(COL["BEAC"][0]):.0f}" y="{y:.0f}" fill="{GREEN}">{beac:>7}</text>')
            g.append(f'<text x="{X(COL["DATA"][0]):.0f}" y="{y:.0f}" fill="{GREEN}">{data:>6}</text>')
        spwr=int(round(-46+4*math.sin(f*0.3)))
        lost=max(0,int(round(2*math.sin(f*0.5+1))))
        frames_ct=180+f*6
        g.append(f'<text x="{X(ST["PWR"]):.0f}" y="{y_st0:.0f}" fill="{pwr_col(spwr)}">{spwr:>4}</text>')
        g.append(f'<text x="{X(ST["LOST"]):.0f}" y="{y_st0:.0f}" fill="{DIM}">{lost:>4}</text>')
        g.append(f'<text x="{X(ST["FRAMES"]):.0f}" y="{y_st0:.0f}" fill="{GREEN}">{frames_ct:>{ST_W}}</text>')
        g.append('</g>')
        out.append("".join(g))

    out.append('</svg>')
    open(os.path.join(root,outfile),'w',encoding='utf-8').write("\n".join(out))
    print("wrote", outfile, W,"x",Hh)

build(EN, 'scan.svg')
build(UK, 'scan.uk.svg')
