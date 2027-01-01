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

## 3. Load the module at boot

```sh
cp pronto_wlan.ko /data/adb/stamon_pronto_wlan.ko
cat > /data/adb/post-fs-data.d/hp_wlan_overlay.sh <<'EOF'
#!/system/bin/sh
MOD=/data/adb/stamon_pronto_wlan.ko
TGT=/vendor/lib/modules/pronto_wlan.ko
[ -f "$MOD" ] && [ -f "$TGT" ] && mount -o bind "$MOD" "$TGT"
EOF
chmod 755 /data/adb/post-fs-data.d/hp_wlan_overlay.sh
reboot
```

Check after reboot: `ls /proc/hp_shoot /proc/hp_monstart`. Undo: delete `hp_wlan_overlay.sh`, reboot.

## 4. The tools — airodump-ng, aireplay-ng, aircrack-ng

The real Kali tools do the work; `hp_*` is glue that gives them their real names and switches the chip's mode. Install **Kali NetHunter** (it provides the chroot), then from this repo's [`integration/`](integration/):

```sh
cp hp_tool hp_mon_enter hp_mon_exit hp_mon_watch hp_scc_enter hp_deauth hp_handshake /data/adb/ &&
chmod 755 /data/adb/hp_tool /data/adb/hp_mon_enter /data/adb/hp_mon_exit /data/adb/hp_mon_watch /data/adb/hp_scc_enter /data/adb/hp_deauth /data/adb/hp_handshake
```

```sh
cp shim-airodump-ng $PREFIX/bin/airodump-ng &&
cp shim-aireplay-ng $PREFIX/bin/aireplay-ng &&
chmod 755 $PREFIX/bin/airodump-ng $PREFIX/bin/aireplay-ng
```

Now `airodump-ng` / `aireplay-ng` / `aircrack-ng` work by their real names (usage in the [README](README.md)). `hp_handshake <YOUR_AP>` captures a full WPA handshake on its own.
