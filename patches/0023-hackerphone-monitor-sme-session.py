#!/usr/bin/env python3
# HACKERPHONE patch 0023 - open an SME session (=> self-STA) for the monitor adapter
# in native VOS_MONITOR_MODE (con_mode=4), so injection TX has a valid session.
#
# Root cause found on-device: the WLAN_HDD_MONITOR adapter opened by wlan_hdd_mon_open()
# in con_mode=4 does hdd_init_mon_mode/hdd_init_tx_rx but NEVER calls sme_OpenSession
# (unlike hdd_init_station_mode, main.c ~9470). So the monitor vdev has no SME session
# and no self-STA. Routing injection through sme_sendAction() then indexes a garbage
# per-session lock -> Kernel BUG at vos_lock_acquire (crash).
#
# Fix: replicate the STA-mode session-open for the monitor adapter right after
# hdd_open_adapter() in wlan_hdd_mon_open(). On success hdd_smeRoamCallback sets
# SME_SESSION_OPENED on the adapter's event_flags and assigns a valid sessionId +
# self-STA; patch 0022 only TXes when that bit is set, so capture stays stable if the
# open fails. This is the clean path to test whether injection works in standalone
# monitor (vs hand-rolling a low-level WDA_TxPacket), reusing the proven sme_sendAction
# worker. hdd_smeRoamCallback / WLAN_WAIT_TIME_SESSIONOPENCLOSE / sme_OpenSession are
# already referenced in this file (hdd_init_station_mode), so all symbols are in scope.
#
# Usage: python3 0023-hackerphone-monitor-sme-session.py <wlan_hdd_main.c>
import sys

path = sys.argv[1]
src = open(path, "r", encoding="utf-8", errors="surrogateescape").read()

ANCHOR = (
    "      hddLog(VOS_TRACE_LEVEL_ERROR, \"%s: hdd_open_adapter failed\", __func__);\n"
    "      goto err_close_adapter;\n"
    "   }\n"
    "\n"
    "   //Initialize the nlink service\n"
)
NEW = (
    "      hddLog(VOS_TRACE_LEVEL_ERROR, \"%s: hdd_open_adapter failed\", __func__);\n"
    "      goto err_close_adapter;\n"
    "   }\n"
    "\n"
    "   /* HACKERPHONE 0023: open an SME session (=> self-STA) for the monitor adapter so\n"
    "    * injection TX (0022 -> sme_sendAction) has a valid session instead of crashing\n"
    "    * on a session-less monitor vdev. Capture is unaffected either way. */\n"
    "   {\n"
    "      eHalStatus hp_hs;\n"
    "      long hp_rc;\n"
    "      /* pHddCtx->hHal is assigned only in the normal startup path (main.c ~14160),\n"
    "       * AFTER the VOS_MONITOR_MODE early-return that calls us - so it is still NULL\n"
    "       * here. Fetch the SME handle straight from the vos context, and also store it\n"
    "       * into pHddCtx->hHal so 0022's TX (WLAN_HDD_GET_HAL_CTX) gets a valid handle. */\n"
    "      tHalHandle hp_hal = (tHalHandle)vos_get_context(VOS_MODULE_ID_SME, pVosContext);\n"
    "      if (hp_hal == NULL) {\n"
    "         printk(KERN_ERR \"HACKERPHONE_0023: no SME hHal in monitor mode - no session\\n\");\n"
    "      } else {\n"
    "         pHddCtx->hHal = hp_hal;\n"
    "         INIT_COMPLETION(pAdapter->session_open_comp_var);\n"
    "         sme_SetCurrDeviceMode(hp_hal, pAdapter->device_mode);\n"
    "         hp_hs = sme_OpenSession(hp_hal, hdd_smeRoamCallback, pAdapter,\n"
    "               (tANI_U8 *)&pAdapter->macAddressCurrent, &pAdapter->sessionId);\n"
    "         if (!HAL_STATUS_SUCCESS(hp_hs)) {\n"
    "            printk(KERN_ERR \"HACKERPHONE_0023: monitor sme_OpenSession FAILED 0x%x\\n\", hp_hs);\n"
    "         } else {\n"
    "            hp_rc = wait_for_completion_timeout(&pAdapter->session_open_comp_var,\n"
    "                        msecs_to_jiffies(WLAN_WAIT_TIME_SESSIONOPENCLOSE));\n"
    "            printk(KERN_ERR \"HACKERPHONE_0023: monitor SME session id=%d rc=%ld opened=%d\\n\",\n"
    "                   (int)pAdapter->sessionId, hp_rc,\n"
    "                   (int)test_bit(SME_SESSION_OPENED, &pAdapter->event_flags));\n"
    "         }\n"
    "      }\n"
    "   }\n"
    "\n"
    "   //Initialize the nlink service\n"
)

if "HACKERPHONE_0023" not in src:
    n = src.count(ANCHOR)
    if n != 1:
        sys.exit("FATAL 0023: anchor found %d times (want 1)" % n)
    src = src.replace(ANCHOR, NEW, 1)

open(path, "w", encoding="utf-8", errors="surrogateescape").write(src)
print("PATCHED (monitor SME session 0023): %s" % path)
