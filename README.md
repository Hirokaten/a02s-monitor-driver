# a02s-monitor-driver

**WiFi monitor mode and 802.11 frame injection on the *internal* chip of a Samsung Galaxy A02s — no external adapter.**

English · [Українська](README.uk.md)

![device](https://img.shields.io/badge/device-SM--A025F%20(a02q)-informational?style=flat-square)
![driver](https://img.shields.io/badge/driver-prima%20%C2%B7%20pronto__wlan-blue?style=flat-square)
![band](https://img.shields.io/badge/band-2.4%20GHz-success?style=flat-square)
![monitor](https://img.shields.io/badge/monitor-working-brightgreen?style=flat-square)
![injection](https://img.shields.io/badge/injection-on--air-brightgreen?style=flat-square)
![scope](https://img.shields.io/badge/scope-lab%20%2F%20own%20gear%20only-critical?style=flat-square)

<p align="center">
  <img src="docs/matrix/title.svg" alt="hackerphone" width="780">
</p>

I took a half-dead **Samsung Galaxy A02s (SM-A025F, codename `a02q`)** and turned it into a
little WiFi research box. Monitor-mode capture and management-frame injection run on the
phone's **own** built-in Qualcomm WCN36xx chip, through a patched `prima` (`pronto_wlan.ko`)
driver. No USB dongle, no second radio — just the phone.

**Installing a release on a phone? → [INSTALL.md](INSTALL.md).**

---

> ⚠️ **Own gear only** — a learning project; use it only on your own network and devices.

---

## What works (proven on the phone)

| Capability | Status | How |
|---|---|---|
| Full-air monitor capture (incl. beacons/mgmt) | ✅ | native `con_mode=4` monitor personality |
| Management-frame injection (deauth) | ✅ on-air (`txCompleteStatus=1`) | `/proc/hp_shoot`, one write |
| Arbitrary source MAC on injected frames | ✅ | self-STA via a second vif |
| Capture **and** deauth on one radio, at the same time | ✅ | SCC: associated STA + `mon0` on same channel |
| Full WPA 4-way handshake capture | ✅ (two complete handshakes in one run) | SCC + targeted deauth |
| Independent attacker (deauth without joining the AP) | ✅ | register target BSSID as a self-STA + ROC |
| Standard Linux tools work by their real names | ✅ | transparent integration layer (below) |
| Everyday Wi-Fi untouched until you run a tool | ✅ | boots stock; auto-switches in, auto-restores out |

<p align="center">
  <img src="docs/ascii/deauth.svg" alt="deauth then handshake capture" width="780">
</p>

The one hard wall I hit is in the firmware, not the driver: **capture + inject with an
*arbitrary* source while *not* joined to an AP can't run at the same time.** The firmware
gives you these as either/or "personalities." So grabbing a handshake off a foreign network
is still a laptop-with-a-real-adapter job; on this phone I capture handshakes through the
*associated* (SCC) path, on my own AP.

---

## The phone

- **Phone:** SM-A025F / `a02q`, Snapdragon 450 (msm8953), WCN36xx combo chip
- **Driver:** `prima` / `pronto_wlan.ko` (not `qcacld`, not `wcn36xx`)
- **Band:** 2.4 GHz only (the chip has no 5 GHz radio)
- **OS:** Android 12, rooted (Magisk), SELinux permissive for research

---

## How it works

The patch set in [`patches/`](patches/) gives the driver a tiny control surface over `/proc`:

- **`/proc/hp_shoot`** takes one raw 802.11 management frame with a channel byte in front.
  Byte `0` injects on the current channel with no channel reservation (safe to repeat while
  associated); `1..14` park on that channel first (ROC), then transmit.
  *(Write it with a single `write()`, e.g. `dd`, not a byte-by-byte `printf`.)*
- **`/proc/hp_monstart`** starts the native SCC monitor (`STA_MONITOR_SCC`) **while the STA
  stays associated**, so one radio captures the whole channel on `mon0` and injects at the
  same time.

### The three firmware "personalities"

<p align="center">
  <img src="docs/ascii/modes.svg" alt="con_mode=4 / SCC / independent vif" width="780">
</p>

1. **Pure monitor (`con_mode=4`).** Reload the module in this mode and `wlan0` becomes a
   monitor netdev that hears the whole channel, beacons included. Great for scanning, but it
   **can't transmit**.
2. **Capture and deauth together (SCC, associated + `mon0`).** Stay joined to your own AP, add
   a same-channel monitor on `mon0`, and you get capture **and** deauth on one radio. This is
   the handshake-capture mode.
3. **Independent / no-join deauth.** Add a second vif, set its MAC to the target BSSID, and
   transmit via `/proc/hp_shoot`. No association at all.

The full write-up, with the exact frame format and every gotcha I hit the hard way, is in
[`integration/README.md`](integration/README.md).

---

## Standard tools, no custom commands

The whole point of the [`integration/`](integration/) layer: you use the **real** tool
names and the **real** syntax from any aircrack-ng tutorial. The mode-switching the phone
needs happens automatically underneath.

The phone **boots into normal, everyday Wi-Fi** — it's an ordinary phone until you run a tool.
Run one and it switches the chip into the mode that tool needs; when you're done, it restores
normal Wi-Fi on its own after a short idle. You never flip a mode by hand — though there's an
optional `hp normal` / `hp research` / `hp mode` override if you want it.

<p align="center">
  <img src="docs/ascii/scan.svg" alt="airodump-ng live scan" width="780">
</p>

```sh
airodump-ng wlan0                                  # scan (auto monitor personality)
airodump-ng --bssid <YOUR_AP> -c <ch> -w cap wlan0 # capture a handshake (auto SCC)
aireplay-ng --deauth 5 -a <YOUR_AP> -c <client> wlan0  # deauth (auto associate + inject)
aircrack-ng -w wordlist.txt cap-01.cap             # crack (standard)
```

There's also `hp_handshake <YOUR_AP>` — a one-shot that enters SCC, finds an active client,
deauths it, and loops until it's got a complete 4-way handshake, fully automatic.

<p align="center">
  <img src="docs/ascii/term.svg" alt="full run in the terminal" width="780">
</p>

**Honest limits of the tool layer:** 2.4 GHz only; `aireplay-ng` does `--deauth` only (that's
all the chip's TX path gives me); the other aireplay attack modes aren't available. The shims
print a clear message instead of pretending to work.

---

## Build

The patches in [`patches/`](patches/) go on top of the `prima` driver and build into a
loadable `pronto_wlan.ko`. The GitHub Actions workflows under
[`.github/workflows/`](.github/workflows/) drive the cross-compile (clang,
`a02q_cis_open_defconfig`). To load an out-of-tree module you need a kernel that doesn't
enforce `MODULE_SIG_FORCE`.

---

## Repo layout

```
patches/            numbered patches that add the /proc control surface to prima
integration/        the "standard tools just work" layer + its own detailed README
.github/workflows/  CI that builds the patched driver
abi/                module-version (vermagic/modversions) reference + compare script
docs/               the animated ASCII visuals you see above
```

---

## Status

Work in progress, but the core is real: monitor, injection, SCC capture+deauth and the
fully-automatic handshake grab all work on the actual phone, against my own network. The one
firmware wall left (simultaneous arbitrary-source capture+inject without joining) is written
down here, not hidden.
