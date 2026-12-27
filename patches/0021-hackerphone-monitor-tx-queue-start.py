#!/usr/bin/env python3
# HACKERPHONE patch 0021 - start wlan0's TX queue in native monitor mode (con_mode=4).
#
# In con_mode=4 (VOS_MONITOR_MODE) wlan0 IS the monitor netdev and its ndo_open is
# __hdd_mon_open(). That function returns early for anything that is not VOS_STA_MON:
#
#     if (vos_get_concurrency_mode() != VOS_STA_MON)
#         return 0;
#
# so the carrier / TX-queue start (added by patch 0003 for the SCC path, which lives
# AFTER this early return) never runs in native monitor mode. With the TX queue
# stopped, frames injected by aireplay-ng through a raw AF_PACKET socket are dropped
# by the qdisc BEFORE they ever reach hdd_mon_hard_start_xmit (confirmed on-device:
# tx_packets stayed 0 and the "HACKERPHONE_XMIT: ENTERED" log never fired).
#
# Fix: when con_mode=4, bring the monitor netdev's carrier up and start all TX queues
# before returning, so raw injection actually reaches the xmit path. Capture is
# unaffected (RX works regardless of the TX queue state).
#
# Usage: python3 0021-hackerphone-monitor-tx-queue-start.py <wlan_hdd_main.c>
import sys

path = sys.argv[1]
src = open(path, "r", encoding="utf-8", errors="surrogateescape").read()

OLD = (
    "   if (vos_get_concurrency_mode() != VOS_STA_MON)\n"
    "       return 0;"
)
NEW = (
    "   if (vos_get_concurrency_mode() != VOS_STA_MON) {\n"
    "      /* HACKERPHONE 0021: in native VOS_MONITOR_MODE (con_mode=4) wlan0 is the\n"
    "       * monitor netdev itself; start its carrier + TX queues so raw injection\n"
    "       * (aireplay-ng) reaches hdd_mon_hard_start_xmit instead of being dropped by\n"
    "       * a stopped queue. RX/capture is independent of this. */\n"
    "      if (VOS_MONITOR_MODE == hdd_get_conparam()) {\n"
    "         netif_carrier_on(dev);\n"
    "         netif_tx_start_all_queues(dev);\n"
    "         printk(KERN_ERR \"HACKERPHONE_0021: native monitor wlan0 TX queue started\\n\");\n"
    "      }\n"
    "      return 0;\n"
    "   }"
)

if "HACKERPHONE_0021" not in src:
    n = src.count(OLD)
    if n != 1:
        sys.exit("FATAL 0021: anchor found %d times (want 1)" % n)
    src = src.replace(OLD, NEW, 1)

open(path, "w", encoding="utf-8", errors="surrogateescape").write(src)
print("PATCHED (monitor TX queue start 0021): %s" % path)
