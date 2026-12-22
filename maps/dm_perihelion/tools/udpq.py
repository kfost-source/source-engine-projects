#!/usr/bin/env python3
"""Is a Source server answering A2S_INFO?  udpq.py ip port"""
import socket, sys
s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM); s.settimeout(1.5)
Q = b'\xff\xff\xff\xffTSource Engine Query\0'
try:
    s.sendto(Q, (sys.argv[1], int(sys.argv[2]))); d = s.recv(4096)
    if d[4:5] == b'A': s.sendto(Q + d[5:9], (sys.argv[1], int(sys.argv[2]))); d = s.recv(4096)
    print('OK', d[6:60].split(b'\0')[:3])
except OSError as e: print('no answer:', e)
