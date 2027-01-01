#!/usr/bin/env python3
# restore_hci_sock.py <path-to-net/bluetooth/hci_sock.c>
#
# Samsung deliberately neutered the HCI socket layer on the A025F kernel: the bodies
# of hci_sock_create/release/ioctl/bind/getname and several helper functions are wrapped
# in /* ... */ and replaced by a bare `return 0;`, and the sock_cookie_ida declaration is
# commented out. That makes socket(AF_BLUETOOTH, SOCK_RAW, BTPROTO_HCI) return success with
# sock->sk == NULL -> BUG_ON(!sk) in bt_sock_reclassify_lock -> kernel panic, and no BlueZ.
#
# This un-comments the original (correct) code by deleting exactly the gutting markers.
# Line numbers are for physwizz/A025f-S-s8 @ be25330b (pinned in the workflow). Every deleted
# line is asserted to be a bare `/*`, `*/`, or `return 0;`, so if the upstream file ever
# differs the build fails loudly instead of silently producing wrong code.
import sys

path = sys.argv[1]
lines = open(path, encoding='utf-8').read().split('\n')

# 1-indexed lines to delete: comment markers wrapping restored code + the stub `return 0;`
# of ioctl/bind/getname (whose real bodies already end in `return err;`).
DELETE = {86, 113, 477, 573, 600, 694, 820, 881, 884, 962, 966, 1056, 1057,
          1063, 1343, 1344, 1350, 1377, 1378, 2006, 2030}

out = []
for i, line in enumerate(lines, 1):
    if i == 42:
        assert 'DEFINE_IDA(sock_cookie_ida)' in line, 'line 42 changed: %r' % line
        out.append('static DEFINE_IDA(sock_cookie_ida);')
        continue
    if i in DELETE:
        s = line.strip()
        assert s in ('/*', '*/', 'return 0;'), 'line %d not a gutting marker: %r' % (i, line)
        continue
    out.append(line)

open(path, 'w', encoding='utf-8', newline='\n').write('\n'.join(out))
print('restore_hci_sock: removed %d gutting lines, enabled sock_cookie_ida' % len(DELETE))
