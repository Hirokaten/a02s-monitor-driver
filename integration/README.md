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

## Not covered
- Other aireplay attack modes (fakeauth, arpreplay, etc.) - the chip's TX is limited to this
  deauth path. Simultaneous capture+inject on one radio is a firmware either/or (two
  personalities), so the layer does capture in monitor and deauth in associated mode, never both at once.

## Install (on the phone, as root)
Copy hp_tool/hp_mon_enter/hp_mon_exit/hp_mon_watch to /data/adb/ (chmod 755), and the
shim (shim-airodump-ng as a template) to the Termux bin for each tool name.
