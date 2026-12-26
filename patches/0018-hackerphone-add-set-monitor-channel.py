#!/usr/bin/env python3
"""
HACKERPHONE patch 0018 - add the .set_monitor_channel cfg80211 op (missing in this
driver) and route it to the SCC auto-start, so standard tools set a monitor channel
AND start capture with no /proc and no wrapper.

WHY (proven on device): `iw dev mon0 set channel 3` returns "Operation not supported"
(-95 / EOPNOTSUPP). Reason: cfg80211 sends a monitor interface's channel through
rdev->ops->set_monitor_channel, and this driver's wlan_hdd_cfg80211_ops has NO
.set_monitor_channel entry -> cfg80211 core rejects with EOPNOTSUPP BEFORE ever reaching
.set_channel (that is why patch 0017's set_channel branch never fired for monitor).
airodump-ng/airmon-ng set the channel the same way, so capture never started natively.

FIX (cfg80211.c only; depends on patch 0017 which added hp_mon_autostart + its extern):
  1) define wlan_hdd_cfg80211_set_monitor_channel(wiphy, chandef): get hdd_ctx via
     wiphy_priv(), convert chandef->chan->center_freq to a channel number, and call
     hp_mon_autostart() (the proven MON_START: full bitmap, numOfMacFilters=0, radiotap).
  2) add `.set_monitor_channel = wlan_hdd_cfg80211_set_monitor_channel,` to the ops table.

Result: `iw dev monX set channel N` and airodump-ng's nl80211 channel-set both succeed
and start SCC capture transparently. Idempotent; fails loudly if an anchor is missing or
duplicated, or if patch 0017 (hp_mon_autostart extern) is not present.

Usage: python3 0018-hackerphone-add-set-monitor-channel.py <wlan_hdd_cfg80211.c>
"""
import sys

MARKER = "HACKERPHONE 0018"

FUNC_ANCHOR = "static struct cfg80211_ops wlan_hdd_cfg80211_ops ="
FUNC_CODE = r"""/* HACKERPHONE 0018: this driver has no .set_monitor_channel, so a standard monitor
 * channel-set (iw / airodump-ng) returned EOPNOTSUPP. Implement it and route to the
 * SCC auto-start (hp_mon_autostart, patch 0017) so capture starts natively. */
static int wlan_hdd_cfg80211_set_monitor_channel(struct wiphy *wiphy,
                                                 struct cfg80211_chan_def *chandef)
{
   hdd_context_t *pHddCtx = wiphy_priv(wiphy);
   int channel;

   if (chandef == NULL || chandef->chan == NULL)
      return -EINVAL;
   channel = ieee80211_frequency_to_channel(chandef->chan->center_freq);
   printk(KERN_ERR "HACKERPHONE_0018: set_monitor_channel chan=%d -> SCC autostart\n",
          channel);
   return hp_mon_autostart(pHddCtx, (v_U8_t)channel);
}

"""

# NB: .set_channel above is wrapped in `#if LINUX_VERSION_CODE < KERNEL_VERSION(3,6,0)`
# and is COMPILED OUT on this 4.9 kernel - so set_monitor_channel must be placed OUTSIDE
# that block. Anchor on .scan (always compiled, right after the #endif) and insert before.
OPS_ANCHOR = "    .scan = wlan_hdd_cfg80211_scan,"
OPS_NEW = ("    .set_monitor_channel = wlan_hdd_cfg80211_set_monitor_channel, "
           "/* HACKERPHONE 0018 */\n" + OPS_ANCHOR)


def count_or_die(src, needle, label):
    n = src.count(needle)
    if n != 1:
        sys.exit("FATAL: anchor %s found %d times (expected 1)" % (label, n))


def main():
    if len(sys.argv) != 2:
        sys.exit("usage: 0018-hackerphone-add-set-monitor-channel.py <wlan_hdd_cfg80211.c>")
    path = sys.argv[1]
    with open(path, "r", encoding="utf-8", errors="surrogateescape") as f:
        src = f.read()

    if MARKER in src:
        print("ALREADY PATCHED: %s" % path)
        return
    if "hp_mon_autostart" not in src:
        sys.exit("FATAL: patch 0017 must be applied first (hp_mon_autostart extern missing)")

    count_or_die(src, FUNC_ANCHOR, "ops-struct-def")
    count_or_die(src, OPS_ANCHOR, "set_channel-ops-entry")

    src = src.replace(FUNC_ANCHOR, FUNC_CODE + FUNC_ANCHOR, 1)
    src = src.replace(OPS_ANCHOR, OPS_NEW, 1)

    if MARKER not in src:
        sys.exit("FATAL: marker missing after apply")

    with open(path, "w", encoding="utf-8", errors="surrogateescape") as f:
        f.write(src)
    print("PATCHED (add set_monitor_channel 0018): %s" % path)


if __name__ == "__main__":
    main()
