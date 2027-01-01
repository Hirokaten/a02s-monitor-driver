# Встановлення a02s-monitor-driver

[English](INSTALL.md) · [Українська](INSTALL.uk.md)

> ⚠️ Замінює ядро в boot. Збережи `boot-orig.img` для відкату; кривий образ може загнати в бутлуп.

## Перед початком

- **Лише SM-A025F** — інші варіанти A02s мають іншу прошивку.
- Завантажувач **розблокований** (це стирає телефон) і **root через Magisk**.
- `adb` на ПК (USB debugging увімкнено), або Termux на телефоні.
- Файли з релізу: `Image`, `pronto_wlan.ko`.
- Для кроку 4 (інструменти): встановлений **Kali NetHunter**.

## 1. Файли на телефон

```sh
adb push Image pronto_wlan.ko /data/local/tmp/
```

Root-шелл там (`adb shell` або Termux):

```sh
su
cd /data/local/tmp
```

## 2. Прошити ядро

```sh
dd if=/dev/block/bootdevice/by-name/boot of=boot-orig.img &&
/data/adb/magisk/magiskboot unpack boot-orig.img &&
cp Image kernel &&
/data/adb/magisk/magiskboot repack boot-orig.img new-boot.img &&
dd if=new-boot.img of=/dev/block/bootdevice/by-name/boot &&
reboot
```

Відкат: `dd if=boot-orig.img of=/dev/block/bootdevice/by-name/boot`

## 3. Завантажити модуль на boot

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

Перевірка після ребуту: `ls /proc/hp_shoot /proc/hp_monstart`. Відкат: видали `hp_wlan_overlay.sh`, перезавантажся.

## 4. Інструменти — airodump-ng, aireplay-ng, aircrack-ng

Справжні Kali-тули роблять роботу; `hp_*` — склейка, що дає їм справжні імена і перемикає режим чипа. Постав **Kali NetHunter** (він дає chroot), тоді з теки [`integration/`](integration/) цього репо:

```sh
cp hp_tool hp_mon_enter hp_mon_exit hp_mon_watch hp_scc_enter hp_deauth hp_handshake /data/adb/ &&
chmod 755 /data/adb/hp_tool /data/adb/hp_mon_enter /data/adb/hp_mon_exit /data/adb/hp_mon_watch /data/adb/hp_scc_enter /data/adb/hp_deauth /data/adb/hp_handshake
```

```sh
cp shim-airodump-ng $PREFIX/bin/airodump-ng &&
cp shim-aireplay-ng $PREFIX/bin/aireplay-ng &&
chmod 755 $PREFIX/bin/airodump-ng $PREFIX/bin/aireplay-ng
```

Тепер `airodump-ng` / `aireplay-ng` / `aircrack-ng` працюють під своїми іменами (використання — у [README](README.uk.md)). `hp_handshake <ТВОЯ_ТОЧКА>` ловить повне WPA-рукостискання сам.
