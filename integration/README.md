# Transparent capture layer (hackerphone integration)

Goal: standard Linux Wi-Fi tools "just work" on the internal chip — you type the real tool
name (`airodump-ng wlan0`) and the mode-switching the chip needs happens automatically
underneath. The **real** aircrack-ng tools run inside a Kali chroot; this layer is the glue.

## How it works

The internal WCN36xx chip is an either/or — it can't capture and inject on one radio at the
same time — so the layer uses three driver modes, switching by reloading the module:
- **Normal** — the stock driver, loaded by the Android framework: the phone's everyday Wi-Fi.
  This is the boot default; the patched module is loaded only on demand.
- **native monitor** (`con_mode=4`) — full-air capture incl beacons; can't TX.
- **SCC** — associated to your own AP + a same-channel monitor on `mon0`, so capture and
  deauth run together (handshake mode).

The glue that hides the switching:
- **Termux PATH shims** (`/data/data/com.termux/files/usr/bin/{airodump-ng,aireplay-ng,tcpdump,airmon-ng,wash}`)
  have the same name as the real tools; each just runs `su -c "/data/adb/hp_tool <name> <args>"`.
- **`hp_tool`** (root): with `--bssid` it enters SCC (`hp_scc_enter`) and swaps `wlan0`→`mon0`;
  otherwise it enters monitor (`hp_mon_enter`). Then it runs the REAL tool inside the Kali chroot.
- **`hp_to_research [conmode]`** / **`hp_to_normal`**: the single source of truth for mode
  switching. `hp_to_research` takes the radio back from the framework (`svc wifi disable`) and
  loads the patched module (`conmode` `4` = monitor, empty = STA/SCC). `hp_to_normal` unloads
  it, drops any overlay, and restores the stock module with a `svc wifi disable; enable` cycle.
  Every script below calls these, so entry from normal Wi-Fi and the return to it are automatic.
- **`hp_mon_enter [chan]`**: if not already in monitor, calls `hp_to_research 4`, sets the
  channel via `/proc/hp_monstart`, bind-mounts `/dev /proc /sys` into the chroot, and launches
  the watcher once.
- **`hp_mon_watch`**: background poller; when no capture tool has run for a short grace period,
  returns the phone to normal everyday Wi-Fi via `hp_to_normal`.
- **`hp_mon_exit`**: legacy research-internal STA reload (kept for back-compat; the autopilot
  now reverts via `hp_to_normal` instead).

Mode marker: `iw dev | grep -c Interface` == 0 means monitor (`wlan0` is WEXT-only in
con_mode=4), >=1 means normal STA.

## Covered

- **Capture** (monitor): `airodump-ng`, `tcpdump`, `airmon-ng`, `wash` — full air incl beacons.
- **Deauth** (associated): `aireplay-ng --deauth <n> -a <bssid> [-c <client>] wlan0`. The shim
  parses the deauth options and routes them to the associated-mode `/proc/hp_shoot` path
  (channel byte 0 = no-ROC inject on the current channel). The source MAC is the AP we're
  associated to (a known peer), so the firmware radiates the frame (on-air:
  `txCompleteStatus=1`). It auto-associates to your own AP first (TX needs the STA
  personality; monitor has no SME/TX). `hp_deauth` stages the 27-byte frame to a file and
  pushes it with one `dd` write (a byte-by-byte `printf` is rejected as count<25 EINVAL).

## Handshake capture (SCC)

A WPA 4-way needs capture AND deauth at once. con_mode=4 pure monitor can't TX, so the layer
uses SCC (`hp_scc_enter`): stay associated to your own AP and run a same-channel monitor on
`mon0` (native STA_MONITOR_SCC via `/proc/hp_monstart`). In SCC, capture on mon0 and deauth
via `/proc/hp_shoot` run together on one radio (proven: ~8000 frames captured on mon0 while a
deauth fired, stayed associated, no crash). Auto-selected: a capture tool WITH `--bssid <ap>`
routes to SCC and `wlan0` is swapped to `mon0`; without `--bssid` it's a con_mode=4
channel-hopping scan.

```
airodump-ng --bssid <YOUR-AP> -c <ch> -w cap wlan0    # SCC capture (mon0, associated)
aireplay-ng --deauth 5 -a <YOUR-AP> -c <client> wlan0 # deauth WITHOUT breaking capture
```

A real handshake needs a client to (re)connect during the window — the deauth forces that.
Verify with aircrack-ng/tshark on the `.cap` (NOT the chroot's tcpdump — it can't read this
pcap linktype). Caveats: SCC is locked to the AP's channel (no hopping); mon0 may linger after
(a reload/reboot clears it); only your own AP (association needs its stored conf).

## Fully-automatic handshake (hp_handshake)

`hp_handshake <your-ap> [client]` captures a WPA 4-way with no user action: enters SCC, starts
the mon0 capture, auto-discovers an active client, fires a TARGETED deauth at it (src=AP, a
known peer, so the firmware radiates it), and loops deauth+check until >=4 EAPOL land, then
runs aircrack-ng. Targeted deauth is essential — broadcast deauth is widely ignored. Proven
on-device: auto-found a client, deauthed it, caught TWO complete 4-ways on the first round,
phone stayed associated and alive.

## Not covered

- Other aireplay attack modes (fakeauth, arpreplay, …) — the chip's TX is limited to this
  deauth path. Simultaneous capture+inject on one radio is a firmware either/or, so the layer
  captures in monitor and deauths in associated mode, never both at once.

## Install (on the phone, as root)

Prerequisites: the patched driver installed (kernel + module — see [`../INSTALL.md`](../INSTALL.md)),
and **Kali NetHunter** installed — it provides the Kali arm64 chroot at
`/data/local/nhsystem/kali-arm64` with the real aircrack-ng tools.

From this folder, deploy the operator scripts (the two `hp_to_*` switches are the mode engine):

```sh
cp hp_tool hp_mon_enter hp_mon_exit hp_mon_watch hp_scc_enter hp_deauth hp_handshake hp_to_research hp_to_normal hp /data/adb/ &&
chmod 755 /data/adb/hp_tool /data/adb/hp_mon_enter /data/adb/hp_mon_exit /data/adb/hp_mon_watch /data/adb/hp_scc_enter /data/adb/hp_deauth /data/adb/hp_handshake /data/adb/hp_to_research /data/adb/hp_to_normal /data/adb/hp
```

Then put the shims into Termux under each real tool name (the `shim-*` files are templates):

```sh
cp shim-airodump-ng $PREFIX/bin/airodump-ng &&
cp shim-aireplay-ng $PREFIX/bin/aireplay-ng &&
chmod 755 $PREFIX/bin/airodump-ng $PREFIX/bin/aireplay-ng
```
