import os
root = os.path.dirname(os.path.abspath(__file__))

CW, LH, FS = 9.0, 20.0, 15
PAD_X, PAD_Y = 20, 52
CARD_W = 780
FRAMES, LOOP = 60, 5.4      # ~11 fps, paced like a real terminal
GREEN="#3fb950"; DIM="#6e7681"; BLUE="#58a6ff"; YEL="#d29922"; RED="#f85149"; TXT="#c9d1d9"

bssid="AA:BB:CC:DD:EE:FF"; client="9A:1F:C4:0B:77:3C"

STR = {
 "en": dict(
   title="hackerphone \u2014 deauth + handshake",
   status=f"[ AP {bssid}  ch 3 ]   [ client {client} ]",
   me="a02s", peer="client",
   frame="    frame:  c0 00 00 00 <cli> <bssid> <bssid> 00 00 07 00",
   send="  >> deauth via /proc/hp_shoot   sent: {s:>4}   txStatus= 1",
   recon="[*] client deauthenticated  ->  reconnecting...",
   eapol="[+] EAPOL ",
   cap="[+] WPA 4-way handshake  CAPTURED  \u2713  ->  /sdcard/hs.cap"),
 "uk": dict(
   title="hackerphone \u2014 deauth + \u0440\u0443\u043a\u043e\u0441\u0442\u0438\u0441\u043a\u0430\u043d\u043d\u044f",
   status=f"[ AP {bssid}  \u043a\u0430\u043d.3 ]   [ \u043a\u043b\u0456\u0454\u043d\u0442 {client} ]",
   me="a02s", peer="\u043a\u043b\u0456\u0454\u043d\u0442",
   frame="    \u043a\u0430\u0434\u0440:   c0 00 00 00 <cli> <bssid> <bssid> 00 00 07 00",
   send="  >> deauth \u0447\u0435\u0440\u0435\u0437 /proc/hp_shoot   \u043d\u0430\u0434\u0456\u0441\u043b.: {s:>4}   txStatus= 1",
   recon="[*] \u043a\u043b\u0456\u0454\u043d\u0442\u0430 \u0432\u0456\u0434\u043a\u043b\u044e\u0447\u0435\u043d\u043e  ->  \u043f\u0435\u0440\u0435\u043f\u0456\u0434\u043a\u043b\u044e\u0447\u0435\u043d\u043d\u044f...",
   eapol="[+] EAPOL ",
   cap="[+] WPA \u0440\u0443\u043a\u043e\u0441\u0442\u0438\u0441\u043a\u0430\u043d\u043d\u044f  \u041f\u0406\u0419\u041c\u0410\u041d\u041e  \u2713  ->  /sdcard/hs.cap"),
}

# sequential appearance thresholds (frame index)
# only the dynamic [*]/[+] block uses thresholds; the top block is always drawn
T_RECON, T_EAPOL = 16, 26
T_M=[29,34,39,44]; T_CAP=50

def X(c): return PAD_X + c*CW
def esc(s): s=str(s); return s.replace("&","&amp;").replace("<","&lt;").replace(">","&gt;")

def build(lang):
    S=STR[lang]
    R={k:PAD_Y+i*LH for i,k in enumerate(["status","vis","send","frame","g","recon","eapol","cap"])}
    Fw=22; peer_col=7+Fw            # track runs right up to the client (col 7..28, client at 29)
    maxlen=max(len(S["status"]), len(S["send"].format(s=9999)), len(S["cap"]), peer_col+len(S["peer"])+1)
    W=max(CARD_W, int(X(maxlen)+PAD_X)); Hh=int(PAD_Y+len(R)*LH+14)
    def T(c,y,s,fill): return f'<text x="{X(c):.0f}" y="{y:.0f}" fill="{fill}">{esc(s)}</text>'

    out=[f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {Hh}" width="{W}" height="{Hh}" xml:space="preserve" font-family="SFMono-Regular,Consolas,Menlo,monospace" font-size="{FS}">']
    out.append(f'<rect x="1" y="1" width="{W-2}" height="{Hh-2}" rx="10" fill="#0d1117" stroke="#30363d"/>')
    out.append('<circle cx="24" cy="24" r="6" fill="#ff5f56"/><circle cx="44" cy="24" r="6" fill="#ffbd2e"/><circle cx="64" cy="24" r="6" fill="#27c93f"/>')
    out.append(f'<text x="{W/2:.0f}" y="29" fill="#8b949e" font-size="12" text-anchor="middle">{esc(S["title"])}</text>')

    for f in range(FRAMES):
        a=f/FRAMES; b=(f+1)/FRAMES
        kt=f"0;{a:.4f};{a:.4f};{b:.4f};{b:.4f};1"
        g=[f'<g opacity="0"><animate attributeName="opacity" dur="{LOOP}s" repeatCount="indefinite" values="0;0;1;1;0;0" keyTimes="{kt}" calcMode="discrete"/>']
        # --- MONOLITHIC block: always present every frame, ends on the frame: line ---
        g.append(T(1,R["status"],S["status"],DIM))
        g.append(T(0,R["vis"],"\u25cf",RED))              # solid TX dot, no blink
        g.append(T(1,R["vis"]," "+S["me"],GREEN))
        ph=f % 20                          # volley: flight+absorb, then a clear PAUSE; 20 divides 60 -> seamless
        if ph < 11:                                       # flies a02s -> INTO the client
            head=7+ph*3                                    # 7 -> 37 (absorbed past the client at col 29)
            for k in range(9):
                c=head-k
                if 7<=c<peer_col:                         # packets reaching the client column are absorbed (not drawn)
                    g.append(T(c,R["vis"],")",RED))       # each packet on its OWN hard x (no space drift)
        g.append(T(peer_col,R["vis"],S["peer"],BLUE))
        g.append(T(1,R["send"],S["send"].format(s=8+f*12),GREEN))
        g.append(T(1,R["frame"],S["frame"],DIM))
        # --- DYNAMIC [*]/[+] block: appears in sequence, then clears each loop ---
        if f>=T_RECON: g.append(T(1,R["recon"],S["recon"],YEL))
        if f>=T_EAPOL:
            g.append(T(1,R["eapol"],S["eapol"],GREEN)); col=11
            for thr in T_M:
                if f>=thr: g.append(T(col,R["eapol"],f"M{T_M.index(thr)+1}",BLUE))
                col+=4
        if f>=T_CAP: g.append(T(1,R["cap"],S["cap"],GREEN))
        g.append('</g>')
        out.append("".join(g))
    out.append('</svg>')
    fn="deauth.svg" if lang=="en" else f"deauth.{lang}.svg"
    open(os.path.join(root,fn),'w',encoding='utf-8').write("\n".join(out))
    print("wrote",fn,W,"x",Hh,FRAMES,"frames")

for lang in ("en","uk"): build(lang)
