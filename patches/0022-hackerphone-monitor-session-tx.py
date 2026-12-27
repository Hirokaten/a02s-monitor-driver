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
    "       * If patch 0023 opened an SME session for the monitor adapter itself\n"
    "       * (SME_SESSION_OPENED set => a valid self-STA + per-session lock exist),\n"
    "       * transmit on the monitor adapter's own session. Otherwise DROP gracefully:\n"
    "       * sme_sendAction() on a session-less monitor vdev dereferences a garbage\n"
    "       * per-session lock and panics (confirmed: BUG at vos_lock_acquire). The\n"
    "       * SME_SESSION_OPENED guard keeps standalone-monitor CAPTURE stable even if\n"
    "       * the session failed to open, and lets stray bring-up frames drop safely. */\n"
    "      if (pMonAdapter != NULL &&\n"
    "          test_bit(SME_SESSION_OPENED, &pMonAdapter->event_flags)) {\n"
    "         printk(KERN_ERR \"HACKERPHONE_XMIT: no STA - TX via monitor adapter session=%d\\n\",\n"
    "                (int)pMonAdapter->sessionId);\n"
    "         pStaAdapter = pMonAdapter;\n"
    "      } else {\n"
    "         printk(KERN_ERR \"HACKERPHONE_XMIT: monitor mode, no SME session - dropping\\n\");\n"
    "         goto drop;\n"
    "      }\n"
    "   }"
)

if "HACKERPHONE 0022" not in src:
    n = src.count(OLD)
    if n != 1:
        sys.exit("FATAL 0022: anchor found %d times (want 1)" % n)
    src = src.replace(OLD, NEW, 1)

open(path, "w", encoding="utf-8", errors="surrogateescape").write(src)
print("PATCHED (monitor session TX 0022): %s" % path)
