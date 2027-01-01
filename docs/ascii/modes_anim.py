import os
root = os.path.dirname(os.path.abspath(__file__))

CW, LH, FS = 9.0, 20.0, 15
PAD_X, PAD_Y = 20, 34
CARD_W = 780
FRAMES, LOOP = 36, 6.0
GREEN="#3fb950"; DIM="#6e7681"; BLUE="#58a6ff"; ORA="#d29922"; RED="#f85149"; TXT="#c9d1d9"
COLS=[GREEN,BLUE,ORA]

STR={
 "en": dict(
   title="WCN36xx radio  -  one chip, three personalities",
   names=["con_mode=4","SCC","2nd vif"],
   short=["pure monitor","associated + mon0","independent"],
   long=["full air, beacons, NO TX","capture + deauth together","deauth without joining AP"],
   active="active:",
   r0="beacons {bc:>4}  #data {da:>4}  hop 1>6>11  [ RX only ]",
   r1="assoc OK   cap + deauth   EAPOL {e}/4   {hs}",
   hs_ok="handshake \u2713", hs_wait="capturing\u2026",
   r2="vif0=STA  vif1=MON   deauth sent {s:>3}   join AP: no"),
 "uk": dict(
   title="WCN36xx \u0440\u0430\u0434\u0456\u043e  -  \u043e\u0434\u0438\u043d \u0447\u0438\u043f, \u0442\u0440\u0438 \u0440\u043e\u043b\u0456",
   names=["con_mode=4","SCC","2nd vif"],
   short=["\u0447\u0438\u0441\u0442\u0438\u0439 \u043c\u043e\u043d\u0456\u0442\u043e\u0440","\u0430\u0441\u043e\u0446. + mon0","\u043d\u0435\u0437\u0430\u043b\u0435\u0436\u043d\u0438\u0439"],
   long=["\u0432\u0441\u0435 \u043f\u043e\u0432\u0456\u0442\u0440\u044f, beacons, \u0411\u0415\u0417 TX","\u0437\u0430\u0445\u043e\u043f\u043b\u0435\u043d\u043d\u044f + deauth \u0440\u0430\u0437\u043e\u043c","deauth \u0431\u0435\u0437 \u043f\u0456\u0434\u043a\u043b. \u0434\u043e AP"],
   active="\u0430\u043a\u0442\u0438\u0432\u043d\u0438\u0439:",
   r0="beacons {bc:>4}  #data {da:>4}  \u0445\u043e\u043f 1>6>11  [ \u043b\u0438\u0448\u0435 RX ]",
   r1="\u0430\u0441\u043e\u0446. OK   \u0437\u0430\u0445\u043e\u043f.+deauth   EAPOL {e}/4   {hs}",
   hs_ok="\u0440\u0443\u043a\u043e\u0441\u0442\u0438\u0441\u043a. \u2713", hs_wait="\u043b\u043e\u0432\u043b\u044e\u2026",
   r2="vif0=STA  vif1=MON   deauth \u043d\u0430\u0434\u0456\u0441\u043b. {s:>3}   \u043f\u0456\u0434\u043a\u043b. AP: \u043d\u0456"),
}

C_PTR, C_NAME, C_SHORT, C_LONG = 1, 3, 16, 36
BAR_COL, BAR_W = 10, 24

def X(c): return PAD_X + c*CW
def esc(s): s=str(s); return s.replace("&","&amp;").replace("<","&lt;").replace(">","&gt;")

def readout(S, mode, local):
    if mode==0:
        return S["r0"].format(bc=180+local*47, da=40+local*19), GREEN
    if mode==1:
        hs = S["hs_ok"] if local>=10 else S["hs_wait"]
        return S["r1"].format(e=min(4,1+local//3), hs=hs), BLUE
    return S["r2"].format(s=local*9), ORA

def build(lang):
    S=STR[lang]
    y_title=PAD_Y
    y_m=[PAD_Y+LH*2+i*LH for i in range(3)]
    y_act=y_m[2]+LH*2; y_bar=y_act+LH; y_read=y_bar+int(LH*1.4)
    maxlen=max(len(readout(S,m,11)[0]) for m in range(3))+4
    maxlen=max(maxlen, C_LONG+max(len(x) for x in S["long"])+2, BAR_COL+BAR_W+16)
    W=max(CARD_W, int(X(maxlen)+PAD_X)); Hh=int(y_read+LH+14)
    def T(c,y,s,fill): return f'<text x="{X(c):.0f}" y="{y:.0f}" fill="{fill}">{esc(s)}</text>'

    out=[f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {Hh}" width="{W}" height="{Hh}" xml:space="preserve" font-family="SFMono-Regular,Consolas,Menlo,monospace" font-size="{FS}">']
    out.append(f'<rect x="1" y="1" width="{W-2}" height="{Hh-2}" rx="10" fill="#0d1117" stroke="#30363d"/>')
    out.append(T(C_PTR, y_title, S["title"], TXT))
    for i in range(3):
        y=y_m[i]
        out.append(T(C_NAME,y,S["names"][i],DIM)); out.append(T(C_SHORT,y,S["short"][i],DIM)); out.append(T(C_LONG,y,S["long"][i],DIM))
    out.append(T(C_PTR,y_act,S["active"],DIM))
    out.append(T(BAR_COL-1,y_bar,"[",DIM)); out.append(T(BAR_COL+BAR_W,y_bar,"]",DIM))
    bx=X(BAR_COL); bw=BAR_W*CW; by=y_bar-FS+2

    for f in range(FRAMES):
        mode=f//12; local=f%12; prog=local/11.0; col=COLS[mode]
        a=f/FRAMES; b=(f+1)/FRAMES
        kt=f"0;{a:.4f};{a:.4f};{b:.4f};{b:.4f};1"
        g=[f'<g opacity="0"><animate attributeName="opacity" dur="{LOOP}s" repeatCount="indefinite" values="0;0;1;1;0;0" keyTimes="{kt}" calcMode="discrete"/>']
        for i in range(3):
            y=y_m[i]
            if i==mode:
                g.append(T(C_PTR,y,">",col)); g.append(T(C_NAME,y,S["names"][i],col))
                g.append(T(C_SHORT,y,S["short"][i],TXT)); g.append(T(C_LONG,y,S["long"][i],col))
            else:
                g.append(T(C_NAME,y,S["names"][i],DIM)); g.append(T(C_SHORT,y,S["short"][i],DIM)); g.append(T(C_LONG,y,S["long"][i],DIM))
        g.append(T(BAR_COL+BAR_W+2,y_act,S["names"][mode],col))
        g.append(f'<rect x="{bx:.0f}" y="{by:.0f}" height="{FS-2}" width="{prog*bw:.0f}" fill="{col}" opacity="0.85"/>')
        rtxt,rcol=readout(S,mode,local)
        g.append(T(C_PTR,y_read,"\u25cf" if f%2==0 else "\u25cb",rcol))
        g.append(T(C_PTR+2,y_read,rtxt,rcol))
        g.append('</g>')
        out.append("".join(g))
    out.append('</svg>')
    fn="modes.svg" if lang=="en" else f"modes.{lang}.svg"
    open(os.path.join(root,fn),'w',encoding='utf-8').write("\n".join(out))
    print("wrote",fn,W,"x",Hh,FRAMES,"frames")

for lang in ("en","uk"): build(lang)
