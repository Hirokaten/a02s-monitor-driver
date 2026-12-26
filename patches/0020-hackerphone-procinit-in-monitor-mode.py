#!/usr/bin/env python3
# HACKERPHONE patch 0020 - create the /proc control hooks in native monitor mode.
#
# In con_mode=4 (VOS_MONITOR_MODE) the driver starts a real standalone monitor:
# wlan_hdd_mon_open() runs vos_mon_start(), registers hdd_rx_packet_monitor_cbk and
# opens a WLAN_HDD_MONITOR adapter (wlan0). But hp_inject_init() - which creates
# /proc/hp_monstart, hp_shoot, etc. (patches 0007/0009/0013) - is only called on the
# STA path, so in monitor mode there is no way to set the channel / start the MON. The
# earlier con_mode=4 test captured 0 frames for exactly this reason (monitor left on
# the default channel, no hp_monstart hook).
#
# Fix: call hp_inject_init(pHddCtx) at the end of wlan_hdd_mon_open() so the /proc
# hooks exist in monitor mode too. Then `echo <chan> > /proc/hp_monstart` posts
# MON_START on the standalone monitor adapter. Unlike SCC (associated) mode, here
# there is NO STA vdev consuming management frames - so this is the path to test
# whether beacons/mgmt finally reach the monitor.
#
# hp_inject_init() is a static function defined earlier in wlan_hdd_main.c (patch
# 0007), so it is already in scope here; no declaration needed.
#
# Usage: python3 0020-hackerphone-procinit-in-monitor-mode.py <wlan_hdd_main.c>
import sys

path = sys.argv[1]
src = open(path, "r", encoding="utf-8", errors="surrogateescape").read()

ANCHOR = "   return VOS_STATUS_SUCCESS;\n\nerr_close_adapter:"
NEW = (
    "   /* HACKERPHONE 0020: create the /proc hooks in native monitor mode too, so\n"
    "    * `echo <chan> > /proc/hp_monstart` can start the standalone VOS_MONITOR_MODE\n"
    "    * capture. Unlike SCC, this mode has no STA vdev eating management frames. */\n"
    "   hp_inject_init(pHddCtx);\n"
    "   printk(KERN_ERR \"HACKERPHONE_0020: monitor-mode /proc hooks created\\n\");\n"
    "\n"
    "   return VOS_STATUS_SUCCESS;\n\nerr_close_adapter:"
)

if "HACKERPHONE_0020" not in src:
    n = src.count(ANCHOR)
    if n != 1:
        sys.exit("FATAL 0020: anchor found %d times (want 1)" % n)
    src = src.replace(ANCHOR, NEW, 1)

open(path, "w", encoding="utf-8", errors="surrogateescape").write(src)
print("PATCHED (procinit in monitor mode 0020): %s" % path)
