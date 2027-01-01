# Installing a02s-monitor-driver

[English](INSTALL.md) · [Українська](INSTALL.uk.md)

> ⚠️ Replaces your boot kernel. Keep `boot-orig.img` to undo; a wrong image can bootloop.

## Before you start

- **SM-A025F only** — other A02s variants have different firmware.
- Bootloader **unlocked** (this wipes the phone) and **rooted with Magisk**.
- `adb` on a PC (USB debugging on), or Termux on the phone.
- Release files: `Image`, `pronto_wlan.ko`.
- For step 4 (the tools): **Kali NetHunter** installed.

## 1. Files onto the phone

```sh
adb push Image pronto_wlan.ko /data/local/tmp/
```

Root shell there (`adb shell` or Termux):

```sh
su
cd /data/local/tmp
```

## 2. Flash the kernel

```sh
dd if=/dev/block/bootdevice/by-name/boot of=boot-orig.img &&
/data/adb/magisk/magiskboot unpack boot-orig.img &&
cp Image kernel &&
/data/adb/magisk/magiskboot repack boot-orig.img new-boot.img &&
dd if=new-boot.img of=/dev/block/bootdevice/by-name/boot &&
reboot
```

Undo: `dd if=boot-orig.img of=/dev/block/bootdevice/by-name/boot`

## 3. Install the research module (no boot override)

Just place the patched module where the tool layer loads it from:

```sh
cp pronto_wlan.ko /data/adb/stamon_pronto_wlan.ko
chmod 644 /data/adb/stamon_pronto_wlan.ko
```

No reboot, and **do not** bind-mount it over the vendor module at boot. The phone keeps loading
the **stock** module on boot, so normal Wi-Fi works like on any phone; the tool layer (step 4)
swaps the patched module in on demand and swaps it back out when you're done.

> Forcing the patched module at boot (an old-style `post-fs-data.d` overlay) makes Android's
> Wi-Fi HAL fail to start — the normal Wi-Fi toggle stays dead. That's why the module is loaded
> on demand instead.

## 4. The tools — airodump-ng, aireplay-ng, aircrack-ng

The real Kali tools do the work; `hp_*` is glue that gives them their real names and switches the chip's mode. Install **Kali NetHunter** (it provides the chroot), then from this repo's [`integration/`](integration/):

```sh
cp hp_tool hp_mon_enter hp_mon_exit hp_mon_watch hp_scc_enter hp_deauth hp_handshake hp_to_research hp_to_normal hp /data/adb/ &&
chmod 755 /data/adb/hp_tool /data/adb/hp_mon_enter /data/adb/hp_mon_exit /data/adb/hp_mon_watch /data/adb/hp_scc_enter /data/adb/hp_deauth /data/adb/hp_handshake /data/adb/hp_to_research /data/adb/hp_to_normal /data/adb/hp
```

```sh
cp shim-airodump-ng $PREFIX/bin/airodump-ng &&
cp shim-aireplay-ng $PREFIX/bin/aireplay-ng &&
chmod 755 $PREFIX/bin/airodump-ng $PREFIX/bin/aireplay-ng
```

Now `airodump-ng` / `aireplay-ng` / `aircrack-ng` work by their real names (usage in the [README](README.md)). `hp_handshake <YOUR_AP>` captures a full WPA handshake on its own.

## How the mode switching behaves

- **Boot = normal Wi-Fi.** Nothing overrides the stock driver, so the phone is an ordinary
  phone until you ask for a tool.
- **Run a tool → research mode, automatically.** `airodump-ng` / `aireplay-ng` / `hp_handshake`
  reload the patched module for the mode they need (`hp_to_research`), taking the radio back
  from Android first.
- **Finish → back to normal, on its own.** When no capture tool has run for a short grace
  period, the watcher restores normal Wi-Fi (`hp_to_normal`: stock module + a Wi-Fi off/on
  cycle). No command needed.
- **Manual override (rarely needed):** `hp research`, `hp normal`, `hp mode`.
