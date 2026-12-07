#!/usr/bin/env python3
"""Wakes the TV from deep standby, where it answers neither ping nor telnet, with a Wake-on-LAN magic packet.
A cold boot follows: start the bench helpers again and give the TV a couple of minutes before measuring.
usage: wol.py <mac> [bind address]   With a VPN up, the broadcast fails with errno 49 unless the socket is bound to
the Mac's LAN address first.
"""
import socket
import sys

mac = sys.argv[1]
packet = b"\xff" * 6 + bytes.fromhex(mac.replace(":", "")) * 16
s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
s.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
if len(sys.argv) > 2:
    s.bind((sys.argv[2], 0))
    s.sendto(packet, (sys.argv[2].rsplit(".", 1)[0] + ".255", 9))   # the LAN's /24 broadcast
for port in (9, 7):
    s.sendto(packet, ("255.255.255.255", port))
print("sent to", mac)
