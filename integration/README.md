# Transparent capture layer (hackerphone integration, v1)

Goal: standard Linux Wi-Fi capture tools "just work" on the internal chip with NO
custom commands and NO manual mode-switching. The user types the real tool name
(`airodump-ng wlan0`); everything else is automatic.

## How it works
The internal WCN36xx chip has two firmware personalities:
- **STA** (normal Wi-Fi) - the module's default load.
- **native monitor** (`con_mode=4`) - full-air capture INCLUDING beacons (airodump/tcpdump).

Switching between them needs a driver reload, so no standard tool can do it directly.
This layer hides that:

- **Termux PATH shims** (`/data/data/com.termux/files/usr/bin/{airodump-ng,tcpdump,airmon-ng,wash}`)
  have the SAME name as the real tools. Each just runs `su -c "/data/adb/hp_tool <name> <args>"`.
- **`hp_tool`** (root): calls `hp_mon_enter`, then runs the REAL tool inside the kali chroot.
- **`hp_mon_enter [chan]`**: if not already in monitor mode, reloads the driver as
  `con_mode=4`, brings wlan0 up, sets the channel via `/proc/hp_monstart`, bind-mounts
  /dev //proc /sys into the chroot, and launches the watcher once.
- **`hp_mon_watch`**: independent background poller; when no capture tool has run for a
  short grace period (reads /proc/<pid>/comm), reverts to normal Wi-Fi via `hp_mon_exit`.
- **`hp_mon_exit`**: unmounts, reloads the driver normally (STA) -> normal Wi-Fi back.

Mode marker used everywhere: `iw dev | grep -c Interface` == 0 means monitor (wlan0 is
WEXT-only in con_mode=4), >=1 means normal STA.

## Covered
- CAPTURE (transparent, monitor mode): airodump-ng, tcpdump, airmon-ng, wash - full air incl beacons.
- DEAUTH (transparent, associated mode): `aireplay-ng --deauth <n> -a <bssid> [-c <client>] wlan0`.
  The shim parses the aireplay deauth options and routes them to the associated-mode
  `/proc/hp_shoot` path (chan byte 0 = no-ROC inject on the current channel). The source MAC
  is the AP we are associated to (a known peer), so the firmware radiates the frame
  (confirmed on-air: `HACKERPHONE_TXCNF txCompleteStatus=1`). It auto-switches out of monitor
  and associates to your own AP first (TX needs the STA personality; monitor has no SME/TX).
  `hp_deauth` stages the 27-byte frame to a file and pushes it with `dd` (ONE write() -
  `printf > /proc/hp_shoot` dribbles byte-by-byte and the handler rejects count<25 as EINVAL).

## Handshake capture (transparent, SCC mode)
WPA 4-way handshake capture needs capture AND deauth at the same time. con_mode=4 pure
monitor can't TX, so the layer uses a THIRD mode for this: SCC (`hp_scc_enter`) - stay
ASSOCIATED to your own AP and run a same-channel monitor on `mon0` (native STA_MONITOR_SCC
via /proc/hp_monstart). In SCC, capture on mon0 and deauth via /proc/hp_shoot run together
on one radio (proven: ~8000 frames captured on mon0 while a deauth fired, stayed associated,
no crash). This is auto-selected: a capture tool WITH `--bssid <ap>` routes to SCC and the
`wlan0` argument is swapped to `mon0`; without `--bssid` it is con_mode=4 channel-hopping scan.

Standard two-command workflow just works:
```
airodump-ng --bssid <YOUR-AP> -c <ch> -w cap wlan0   # SCC capture (mon0, associated)
aireplay-ng --deauth 5 -a <YOUR-AP> -c <client> wlan0 # deauth runs WITHOUT breaking capture
```
A real handshake needs a client to (re)connect to your AP during the window - the deauth
forces that, OR toggle the client's Wi-Fi (ROUND 20 method). Verify with aircrack-ng/tshark
on the .cap (NOT the chroot's tcpdump - it can't read this pcap linktype; tshark/aircrack can).
Caveats: SCC is locked to the AP's channel (no hopping); after capture, mon0 may linger (a
reload or reboot clears it); only your own AP (association needs its stored conf).

## Fully-automatic handshake (hp_handshake)
`hp_handshake <your-ap> [client]` captures a WPA 4-way with NO user action: enters SCC,
starts the mon0 capture, auto-discovers an active client (data-frame sender that isn't the
AP/broadcast/multicast), fires a TARGETED deauth at it (src=AP, a known peer, so the firmware
radiates it), and loops deauth+check until >=4 EAPOL land, then runs aircrack-ng. A targeted
deauth is essential - broadcast deauth is widely ignored by clients. Proven on-device:
auto-found client 4e:4d:..:d9, deauthed it, caught TWO complete 4-ways (EAPOL msgs 1-2-3-4
twice) with NightCity on the FIRST round, phone stayed associated and alive. Verify with
tshark `-Y eapol` or aircrack-ng (NOT the chroot tcpdump).

## Not covered
- Other aireplay attack modes (fakeauth, arpreplay, etc.) - the chip's TX is limited to this
  deauth path. Simultaneous capture+inject on one radio is a firmware either/or (two
  personalities), so the layer does capture in monitor and deauth in associated mode, never both at once.

## Install (on the phone, as root)
Copy hp_tool/hp_mon_enter/hp_mon_exit/hp_mon_watch to /data/adb/ (chmod 755), and the
shim (shim-airodump-ng as a template) to the Termux bin for each tool name.
