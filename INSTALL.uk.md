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

## 3. Встановити дослідницький модуль (без підміни на boot)

Просто поклади патчений модуль туди, звідки його вантажить шар інструментів:

```sh
cp pronto_wlan.ko /data/adb/stamon_pronto_wlan.ko
chmod 644 /data/adb/stamon_pronto_wlan.ko
```

Без ребуту, і **не** монтуй його поверх вендорного модуля на boot. Телефон і далі вантажить
**заводський** модуль при завантаженні, тому звичайний Wi-Fi працює як на будь-якому телефоні;
шар інструментів (крок 4) підставляє патчений модуль на вимогу і прибирає назад, коли закінчиш.

> Примусове вантаження патченого модуля на boot (старий overlay у `post-fs-data.d`) ламає старт
> Android Wi-Fi HAL — і кнопка Wi-Fi лишається мертвою. Саме тому модуль вантажиться на вимогу.

## 4. Інструменти — airodump-ng, aireplay-ng, aircrack-ng

Справжні Kali-тули роблять роботу; `hp_*` — склейка, що дає їм справжні імена і перемикає режим чипа. Постав **Kali NetHunter** (він дає chroot), тоді з теки [`integration/`](integration/) цього репо:

```sh
cp hp_tool hp_mon_enter hp_mon_exit hp_mon_watch hp_scc_enter hp_deauth hp_handshake hp_to_research hp_to_normal hp /data/adb/ &&
chmod 755 /data/adb/hp_tool /data/adb/hp_mon_enter /data/adb/hp_mon_exit /data/adb/hp_mon_watch /data/adb/hp_scc_enter /data/adb/hp_deauth /data/adb/hp_handshake /data/adb/hp_to_research /data/adb/hp_to_normal /data/adb/hp
```

```sh
cp shim-airodump-ng $PREFIX/bin/airodump-ng &&
cp shim-aireplay-ng $PREFIX/bin/aireplay-ng &&
chmod 755 $PREFIX/bin/airodump-ng $PREFIX/bin/aireplay-ng
```

Тепер `airodump-ng` / `aireplay-ng` / `aircrack-ng` працюють під своїми іменами (використання — у [README](README.uk.md)). `hp_handshake <ТВОЯ_ТОЧКА>` ловить повне WPA-рукостискання сам.

## Як поводиться перемикання режимів

- **Завантаження = звичайний Wi-Fi.** Ніщо не підміняє заводський драйвер, тож до запуску
  інструмента телефон — звичайний телефон.
- **Запустив інструмент → хак-режим, автоматично.** `airodump-ng` / `aireplay-ng` /
  `hp_handshake` самі вантажать патчений модуль у потрібному режимі (`hp_to_research`),
  спершу забравши радіо в Android.
- **Закінчив → назад у нормальний, само.** Коли жоден інструмент захоплення не працював
  якийсь час, watcher повертає звичайний Wi-Fi (`hp_to_normal`: заводський модуль + цикл
  Wi-Fi off/on). Команда не потрібна.
- **Ручний важіль (рідко треба):** `hp research`, `hp normal`, `hp mode`.
