import os
root = os.path.dirname(os.path.abspath(__file__))

CW, LH, FS = 9.0, 20.0, 15
PAD_X, PAD_Y = 20, 40
CARD_W = 780
GREEN="#3fb950"; DIM="#6e7681"; BLUE="#58a6ff"; YEL="#d29922"; TXT="#e6edf3"; CARET="#58a6ff"

# kind: cmd (typed char-by-char) / out (appears) / blank
LINES = {
 "en": [
  ("cmd", "$ airodump-ng wlan0", TXT),
  ("out", " CH  BSSID               PWR   ENC    ESSID", DIM),
  ("out", "  3  AA:BB:CC:DD:EE:FF   -42   WPA2   Pretty_Fly_4_a_WiFi", GREEN),
  ("blank","",TXT),
  ("cmd", "$ hp_handshake AA:BB:CC:DD:EE:FF", TXT),
  ("out", "[*] SCC monitor up on channel 3", BLUE),
  ("out", "[*] target client 9A:1F:C4:0B:77:3C  ->  deauth", BLUE),
  ("out", "[+] EAPOL  1/4  2/4  3/4  4/4", YEL),
  ("out", "[+] WPA handshake captured  \u2713", GREEN),
  ("blank","",TXT),
  ("cmd", "$ aircrack-ng -w rockyou.txt hs.cap", TXT),
  ("out", "    [00:09]  184207/14344392 keys tested", DIM),
 ],
 "uk": [
  ("cmd", "$ airodump-ng wlan0", TXT),
  ("out", " \u041a\u0410\u041d BSSID               PWR   ENC    ESSID", DIM),
  ("out", "  3  AA:BB:CC:DD:EE:FF   -42   WPA2   Pretty_Fly_4_a_WiFi", GREEN),
  ("blank","",TXT),
  ("cmd", "$ hp_handshake AA:BB:CC:DD:EE:FF", TXT),
  ("out", "[*] SCC \u043c\u043e\u043d\u0456\u0442\u043e\u0440 \u043d\u0430 \u043a\u0430\u043d\u0430\u043b\u0456 3", BLUE),
  ("out", "[*] \u0446\u0456\u043b\u044c-\u043a\u043b\u0456\u0454\u043d\u0442 9A:1F:C4:0B:77:3C  ->  deauth", BLUE),
  ("out", "[+] EAPOL  1/4  2/4  3/4  4/4", YEL),
  ("out", "[+] WPA \u0440\u0443\u043a\u043e\u0441\u0442\u0438\u0441\u043a\u0430\u043d\u043d\u044f \u043f\u0456\u0439\u043c\u0430\u043d\u043e  \u2713", GREEN),
  ("blank","",TXT),
  ("cmd", "$ aircrack-ng -w rockyou.txt hs.cap", TXT),
  ("out", "    [00:09]  184207/14344392 \u043a\u043b\u044e\u0447\u0456\u0432 \u043f\u0435\u0440\u0435\u0432\u0456\u0440\u0435\u043d\u043e", DIM),
 ],
}
TITLE="hackerphone \u2014 a02s"

def esc(s): s=str(s); return s.replace("&","&amp;").replace("<","&lt;").replace(">","&gt;").replace(" ", chr(160))

def build(lang):
    L=LINES[lang]
    # timeline (seconds)
    t=0.4; seg=[]
    for kind,txt,col in L:
        if kind=="cmd":
            d=max(0.4,len(txt)*0.06); seg.append((kind,txt,col,t,t+d)); t+=d+0.3
        elif kind=="out":
            seg.append((kind,txt,col,t,t)); t+=0.5
        else:
            seg.append((kind,txt,col,t,t)); t+=0.25
    HOLD=1.8; total=t+HOLD; LOOP=round(total,2)
    def fr(x): return x/total
    END=0.965

    maxlen=max(len(x[1]) for x in L)
    W=max(CARD_W, int(PAD_X*2+maxlen*CW)); Hh=int(PAD_Y+len(L)*LH+14)
    out=[f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {Hh}" width="{W}" height="{Hh}" xml:space="preserve" font-family="SFMono-Regular,Consolas,Menlo,monospace" font-size="{FS}">']
    out.append(f'<rect x="1" y="1" width="{W-2}" height="{Hh-2}" rx="10" fill="#0d1117" stroke="#30363d"/>')
    out.append('<circle cx="24" cy="22" r="6" fill="#ff5f56"/><circle cx="44" cy="22" r="6" fill="#ffbd2e"/><circle cx="64" cy="22" r="6" fill="#27c93f"/>')
    out.append(f'<text x="{W/2:.0f}" y="27" fill="#8b949e" font-size="12" text-anchor="middle">{esc(TITLE)}</text>')

    defs=['<defs>']; body=[]
    for idx,(kind,txt,col,t0,t1) in enumerate(seg):
        y=PAD_Y+idx*LH+FS
        if kind=="blank": continue
        if kind=="out":
            a=fr(t0)
            body.append(f'<text x="{PAD_X}" y="{y:.0f}" fill="{col}" opacity="0">{esc(txt)}'
                        f'<animate attributeName="opacity" dur="{LOOP}s" repeatCount="indefinite" values="0;0;1;1;0" keyTimes="0;{a:.4f};{a:.4f};{END};1" calcMode="discrete"/></text>')
        else:  # cmd: typed char by char via stepped clip + following caret
            n=len(txt); full=n*CW; a0=fr(t0); a1=fr(t1)
            kts=[0.0,a0]; vals=[0,0]
            for i in range(n+1):
                kts.append(a0+(a1-a0)*(i/n if n else 1.0)); vals.append(i*CW)
            kts+=[END,1.0]; vals+=[full,0]
            ktss=";".join(f"{k:.4f}" for k in kts); vss=";".join(f"{v:.0f}" for v in vals)
            cid=f"clip{lang}{idx}"
            defs.append(f'<clipPath id="{cid}"><rect x="{PAD_X}" y="{y-FS:.0f}" height="{FS+6}" width="0">'
                        f'<animate attributeName="width" dur="{LOOP}s" repeatCount="indefinite" values="{vss}" keyTimes="{ktss}" calcMode="discrete"/></rect></clipPath>')
            body.append(f'<text x="{PAD_X}" y="{y:.0f}" fill="{col}" clip-path="url(#{cid})">{esc(txt)}</text>')
            # caret steps to the typing head, then blinks at end of line
            cx=[PAD_X,PAD_X]+[PAD_X+i*CW for i in range(n+1)]+[PAD_X+full,PAD_X]
            cxs=";".join(f"{x:.0f}" for x in cx)
            body.append(f'<rect y="{y-FS+2:.0f}" width="{CW:.0f}" height="{FS}" fill="{CARET}" opacity="0">'
                        f'<animate attributeName="x" dur="{LOOP}s" repeatCount="indefinite" values="{cxs}" keyTimes="{ktss}" calcMode="discrete"/>'
                        f'<animate attributeName="opacity" dur="{LOOP}s" repeatCount="indefinite" values="0;0;0.85;0.85;0" keyTimes="0;{a0:.4f};{a0+0.0005:.4f};{END};1" calcMode="discrete"/></rect>')
    defs.append('</defs>')
    out += defs + body + ['</svg>']
    fn="term.svg" if lang=="en" else f"term.{lang}.svg"
    open(os.path.join(root,fn),'w',encoding='utf-8').write("\n".join(out))
    print("wrote",fn,W,"x",Hh,"dur~",LOOP,"s")

for lang in ("en","uk"): build(lang)
