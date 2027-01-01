// SPDX-License-Identifier: GPL-2.0
/*
 * hci_smd.c - Bluetooth HCI transport over Qualcomm legacy SMD, ported to kernel 4.9
 * for the Samsung A02s (SM-A025F, msm8953 / WCNSS "pronto"). Bridges the two WCNSS
 * BT SMD channels (APPS_RIVA_BT_CMD = HCI cmd/event, APPS_RIVA_BT_ACL = ACL) to a
 * standard hci device, so BlueZ (hcitool/btmgmt/bluetoothctl) can drive the internal
 * BT controller directly - no vendor HAL.
 *
 * Design based on the classic QCOM hci_smd.c (Copyright 2011-2012 The Linux Foundation),
 * adapted to the 4.9 Bluetooth core API (two-arg hci_recv_frame / hdev->send,
 * hci_skb_pkt_type, hci_set_drvdata; wake_lock/destruct/SSR machinery dropped).
 *
 * Usage: insmod hci_smd.ko ; then `echo 1 > /sys/module/hci_smd/parameters/hcismd_set`
 * to open the channels and register hci0 (echo 0 to tear down). The BT controller must
 * be powered first (WCNSS BT enabled); see the project notes.
 */

#include <linux/module.h>
#include <linux/kernel.h>
#include <linux/init.h>
#include <linux/slab.h>
#include <linux/interrupt.h>
#include <linux/workqueue.h>
#include <linux/skbuff.h>

#include <net/bluetooth/bluetooth.h>
#include <net/bluetooth/hci_core.h>

#include <soc/qcom/smd.h>

#define EVENT_CHANNEL	"APPS_RIVA_BT_CMD"
#define DATA_CHANNEL	"APPS_RIVA_BT_ACL"

struct hci_smd_data {
	struct hci_dev *hdev;
	smd_channel_t *event_channel;
	smd_channel_t *data_channel;
	struct tasklet_struct rx_task;
	struct work_struct register_work;
	bool event_open;
	bool data_open;
	bool registered;
};

static struct hci_smd_data hs;

/* ---- RX: read whatever is available on a channel and push it up to HCI ---- */
static int hci_smd_recv(smd_channel_t *ch, int pkt_type)
{
	int len, rc;
	struct sk_buff *skb;

	if (!ch)
		return 0;

	while ((len = smd_read_avail(ch)) > 0) {
		skb = bt_skb_alloc(len, GFP_ATOMIC);
		if (!skb)
			return -ENOMEM;

		rc = smd_read(ch, skb_put(skb, len), len);
		if (rc < len) {
			BT_ERR("hci_smd: short read %d/%d", rc, len);
			kfree_skb(skb);
			return -EIO;
		}

		hci_skb_pkt_type(skb) = pkt_type;
		skb_orphan(skb);

		rc = hci_recv_frame(hs.hdev, skb); /* frees skb on error */
		if (rc < 0)
			return rc;
	}
	return 0;
}

static void hci_smd_rx(unsigned long arg)
{
	hci_smd_recv(hs.event_channel, HCI_EVENT_PKT);
	hci_smd_recv(hs.data_channel, HCI_ACLDATA_PKT);
}

static void hci_smd_notify_event(void *data, unsigned int event)
{
	switch (event) {
	case SMD_EVENT_DATA:
		if (smd_read_avail(hs.event_channel) > 0)
			tasklet_hi_schedule(&hs.rx_task);
		break;
	case SMD_EVENT_OPEN:
		hs.event_open = true;
		if (hs.data_open && !hs.registered)
			schedule_work(&hs.register_work);
		break;
	case SMD_EVENT_CLOSE:
		hs.event_open = false;
		break;
	}
}

static void hci_smd_notify_data(void *data, unsigned int event)
{
	switch (event) {
	case SMD_EVENT_DATA:
		if (smd_read_avail(hs.data_channel) > 0)
			tasklet_hi_schedule(&hs.rx_task);
		break;
	case SMD_EVENT_OPEN:
		hs.data_open = true;
		if (hs.event_open && !hs.registered)
			schedule_work(&hs.register_work);
		break;
	case SMD_EVENT_CLOSE:
		hs.data_open = false;
		break;
	}
}

/* ---- HCI dev ops ---- */
static int hci_smd_open(struct hci_dev *hdev)
{
	return 0;
}

static int hci_smd_close(struct hci_dev *hdev)
{
	return 0;
}

static int hci_smd_flush(struct hci_dev *hdev)
{
	return 0;
}

static int hci_smd_send_frame(struct hci_dev *hdev, struct sk_buff *skb)
{
	smd_channel_t *ch;
	int written;

	switch (hci_skb_pkt_type(skb)) {
	case HCI_COMMAND_PKT:
		ch = hs.event_channel;
		break;
	case HCI_ACLDATA_PKT:
	case HCI_SCODATA_PKT:
		ch = hs.data_channel;
		break;
	default:
		BT_ERR("hci_smd: unknown pkt type %d", hci_skb_pkt_type(skb));
		kfree_skb(skb);
		return -EILSEQ;
	}

	if (!ch) {
		kfree_skb(skb);
		return -ENODEV;
	}

	written = smd_write(ch, skb->data, skb->len);
	if (written != skb->len) {
		BT_ERR("hci_smd: short write %d/%d", written, skb->len);
		kfree_skb(skb);
		return -EINVAL;
	}

	switch (hci_skb_pkt_type(skb)) {
	case HCI_COMMAND_PKT:
		hdev->stat.cmd_tx++;
		break;
	case HCI_ACLDATA_PKT:
		hdev->stat.acl_tx++;
		break;
	case HCI_SCODATA_PKT:
		hdev->stat.sco_tx++;
		break;
	}

	kfree_skb(skb);
	return 0;
}

/* ---- register/deregister ---- */
static void hci_smd_register_work(struct work_struct *work)
{
	struct hci_dev *hdev;
	int rc;

	if (hs.registered)
		return;

	hdev = hci_alloc_dev();
	if (!hdev) {
		BT_ERR("hci_smd: hci_alloc_dev failed");
		return;
	}

	hs.hdev = hdev;
	hdev->bus = HCI_SMD;
	hdev->open = hci_smd_open;
	hdev->close = hci_smd_close;
	hdev->flush = hci_smd_flush;
	hdev->send = hci_smd_send_frame;
	hci_set_drvdata(hdev, &hs);

	rc = hci_register_dev(hdev);
	if (rc < 0) {
		BT_ERR("hci_smd: hci_register_dev failed %d", rc);
		hci_free_dev(hdev);
		hs.hdev = NULL;
		return;
	}

	hs.registered = true;
	BT_INFO("hci_smd: registered %s", hdev->name);
}

static int hci_smd_open_channels(void)
{
	int rc;

	tasklet_init(&hs.rx_task, hci_smd_rx, 0);
	INIT_WORK(&hs.register_work, hci_smd_register_work);
	hs.event_open = false;
	hs.data_open = false;
	hs.registered = false;

	rc = smd_named_open_on_edge(EVENT_CHANNEL, SMD_APPS_WCNSS,
				    &hs.event_channel, hs.hdev,
				    hci_smd_notify_event);
	if (rc < 0) {
		BT_ERR("hci_smd: open %s failed %d", EVENT_CHANNEL, rc);
		return rc;
	}

	rc = smd_named_open_on_edge(DATA_CHANNEL, SMD_APPS_WCNSS,
				    &hs.data_channel, hs.hdev,
				    hci_smd_notify_data);
	if (rc < 0) {
		BT_ERR("hci_smd: open %s failed %d", DATA_CHANNEL, rc);
		smd_close(hs.event_channel);
		hs.event_channel = NULL;
		return rc;
	}

	smd_disable_read_intr(hs.event_channel);
	smd_disable_read_intr(hs.data_channel);

	BT_INFO("hci_smd: channels opening (waiting for SMD_EVENT_OPEN)");
	return 0;
}

static void hci_smd_close_channels(void)
{
	if (hs.registered && hs.hdev) {
		hci_unregister_dev(hs.hdev);
		hci_free_dev(hs.hdev);
		hs.hdev = NULL;
		hs.registered = false;
	}

	if (hs.event_channel) {
		smd_close(hs.event_channel);
		hs.event_channel = NULL;
	}
	if (hs.data_channel) {
		smd_close(hs.data_channel);
		hs.data_channel = NULL;
	}

	cancel_work_sync(&hs.register_work);
	tasklet_kill(&hs.rx_task);
	hs.event_open = false;
	hs.data_open = false;
}

/* ---- control via module parameter: echo 1/0 > .../parameters/hcismd_set ---- */
static int hcismd_set;

static int hcismd_set_enable(const char *val, const struct kernel_param *kp)
{
	int rc;

	rc = param_set_int(val, kp);
	if (rc)
		return rc;

	if (hcismd_set == 1)
		return hci_smd_open_channels();
	else if (hcismd_set == 0)
		hci_smd_close_channels();
	else
		return -EINVAL;

	return 0;
}

static const struct kernel_param_ops hcismd_ops = {
	.set = hcismd_set_enable,
	.get = param_get_int,
};
module_param_cb(hcismd_set, &hcismd_ops, &hcismd_set, 0644);

static int __init hci_smd_init(void)
{
	BT_INFO("hci_smd: loaded (set hcismd_set=1 to register hci0)");
	return 0;
}

static void __exit hci_smd_exit(void)
{
	hci_smd_close_channels();
}

module_init(hci_smd_init);
module_exit(hci_smd_exit);

MODULE_LICENSE("GPL v2");
MODULE_DESCRIPTION("Bluetooth HCI over Qualcomm SMD (A02s/WCNSS, 4.9 port)");
