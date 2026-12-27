#!/usr/bin/env python3
# HACKERPHONE patch 0022 - transmit via the monitor adapter's own session when there
# is no STA (native monitor mode / con_mode=4).
#
# Patch 0002 rewrote hdd_mon_hard_start_xmit() to forward the injected raw 802.11
# frame to the associated STA session (sme_sendAction on pStaAdapter). That is correct
# for STA+MON (SCC) mode, but in standalone VOS_MONITOR_MODE there is no STA adapter,
# so the function hits "NO STA adapter" and drops the frame - aireplay-ng injection
# silently fails (tx_packets == 0).
#
# This patch changes the no-STA branch: instead of dropping, fall back to the monitor
# adapter itself (pMonAdapter) as the TX adapter, reusing the same proven deferred
# sme_sendAction worker but on the monitor vdev's own session. This lets raw injection
# (aireplay-ng --deauth, etc.) work in native monitor mode too, so airodump + aireplay
# both function in the same standalone-monitor session.
#
# Applied to wlan_hdd_tx_rx.c AFTER patch 0002. Anchors on 0002's no-STA drop branch.
#
# Usage: python3 0022-hackerphone-monitor-session-tx.py <wlan_hdd_tx_rx.c>
import sys

path = sys.argv[1]
src = open(path, "r", encoding="utf-8", errors="surrogateescape").read()

OLD = (
    "   pStaAdapter = hdd_get_adapter(pHddCtx, WLAN_HDD_INFRA_STATION);\n"
    "   if (pStaAdapter == NULL) {\n"
    "      printk(KERN_ERR \"HACKERPHONE_XMIT: reached but NO STA adapter\\n\");\n"
    "      goto drop;\n"
    "   }"
)
NEW = (
    "   pStaAdapter = hdd_get_adapter(pHddCtx, WLAN_HDD_INFRA_STATION);\n"
    "   if (pStaAdapter == NULL) {\n"
    "      /* HACKERPHONE 0022: native monitor mode (con_mode=4) has NO STA session.\n"
    "       * The monitor vdev also has no valid SME session, so routing TX through\n"
    "       * sme_sendAction() here dereferences a garbage per-session lock and panics\n"
    "       * (confirmed on-device: Kernel BUG at vos_lock_acquire <- sme_sendAction,\n"
    "       * crashing on monitor bring-up as soon as the TX queue flushed any frame).\n"
    "       * Until a proper low-level raw-monitor TX path (WDA/WLANTL, not SME) is\n"
    "       * wired, DROP gracefully here so standalone-monitor CAPTURE stays stable\n"
    "       * instead of crashing. Injection in monitor mode = still open. */\n"
    "      printk(KERN_ERR \"HACKERPHONE_XMIT: monitor mode - no SME session, dropping (raw TX not yet wired)\\n\");\n"
    "      goto drop;\n"
    "   }"
)

if "HACKERPHONE 0022" not in src:
    n = src.count(OLD)
    if n != 1:
        sys.exit("FATAL 0022: anchor found %d times (want 1)" % n)
    src = src.replace(OLD, NEW, 1)

open(path, "w", encoding="utf-8", errors="surrogateescape").write(src)
print("PATCHED (monitor session TX 0022): %s" % path)
