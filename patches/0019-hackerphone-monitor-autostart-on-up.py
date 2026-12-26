#!/usr/bin/env python3
# HACKERPHONE patch 0019 - auto-start the SCC monitor when mon0 is brought up.
#
# Background: cfg80211 core only routes an monitor channel-set to the driver when
# the device is "monitors-only" (no running STA). On this chip the SCC monitor
# needs an associated STA on the channel to actually receive, so the standard
# `iw set channel` path is a dead end for live capture (STA up -> EBUSY; STA down
# -> 0 frames). Instead, hook the natural trigger: when mon0 comes UP in STA+MON
# mode, read the associated STA's channel and fire the proven MON_START
# (hp_mon_autostart, added in patch 0017). Then standard tools - airodump-ng,
# tcpdump - capture live on mon0 with NO /proc poke and NO channel-set.
#
# Usage: python3 0019-hackerphone-monitor-autostart-on-up.py <wlan_hdd_main.c>
import sys

path = sys.argv[1]
src = open(path, "r", encoding="utf-8", errors="surrogateescape").read()

# 1) forward declaration of hp_mon_autostart (defined later in the file)
DECL_ANCHOR = "int __hdd_mon_open (struct net_device *dev)\n{"
DECL_NEW = ("/* HACKERPHONE 0019 fwd decl */\n"
            "int hp_mon_autostart(hdd_context_t *pHddCtx, v_U8_t chan);\n\n"
            + DECL_ANCHOR)
if "HACKERPHONE 0019 fwd decl" not in src:
    assert src.count(DECL_ANCHOR) == 1, "decl anchor not unique: %d" % src.count(DECL_ANCHOR)
    src = src.replace(DECL_ANCHOR, DECL_NEW, 1)

# 2) auto-start block just before the final `return 0;` of __hdd_mon_open.
#    NB: patch 0003 already inserts netif_carrier_on/netif_tx_start_all_queues
#    between register_frames and `return 0;`, so anchor on 0003's output (which
#    runs before 0019 in the CI pipeline), not on the raw register_frames line.
BODY_ANCHOR = ("   netif_carrier_on(dev);\n"
               "   netif_tx_start_all_queues(dev);\n"
               "\n"
               "   return 0;")
BODY_NEW = ("   netif_carrier_on(dev);\n"
            "   netif_tx_start_all_queues(dev);\n"
            "\n"
            "   /* HACKERPHONE 0019: mon0 just came up in STA+MON. Auto-start the SCC\n"
            "    * monitor on the associated STA's channel so standard tools capture\n"
            "    * live with no /proc and no channel-set. */\n"
            "   {\n"
            "      hdd_station_ctx_t *hp_sta_ctx = WLAN_HDD_GET_STATION_CTX_PTR(sta_adapter);\n"
            "      if (eConnectionState_Associated == hp_sta_ctx->conn_info.connState) {\n"
            "         v_U8_t hp_chan = hp_sta_ctx->conn_info.operationChannel;\n"
            "         printk(KERN_ERR \"HACKERPHONE_0019: mon0 up, STA assoc chan=%d -> PS off + MON autostart\\n\", hp_chan);\n"
            "         /* Force power-save OFF: while associated the STA sleeps between\n"
            "          * our own traffic and the monitor then only trickles a few control\n"
            "          * frames. Exiting BMPS (as `iw set power_save off` does) lets the\n"
            "          * monitor hear the whole channel's control+data, neighbours too. */\n"
            "         hdd_disable_bmps_imps(hdd_ctx, WLAN_HDD_INFRA_STATION);\n"
            "         if (hp_chan)\n"
            "            hp_mon_autostart(hdd_ctx, hp_chan);\n"
            "      } else {\n"
            "         printk(KERN_ERR \"HACKERPHONE_0019: mon0 up but STA not associated yet\\n\");\n"
            "      }\n"
            "   }\n"
            "\n"
            "   return 0;")
if "HACKERPHONE_0019: mon0 up, STA assoc" not in src:
    assert src.count(BODY_ANCHOR) == 1, "body anchor not unique: %d" % src.count(BODY_ANCHOR)
    src = src.replace(BODY_ANCHOR, BODY_NEW, 1)

open(path, "w", encoding="utf-8", errors="surrogateescape").write(src)
print("PATCHED (monitor autostart on mon0-up 0019): %s" % path)
