#!/usr/bin/env python3
"""Receive a file pushed by the guest over a raw TCP connection.

Usage: recvfile.py <path> <port>
Guest side: nc 10.0.2.2 <port> < file
"""
import socket
import sys

path, port = sys.argv[1], int(sys.argv[2])
server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
server.bind(("0.0.0.0", port))
server.listen(1)
print("listening", port, flush=True)
conn, addr = server.accept()
print("client", addr, flush=True)
with open(path, "wb") as out:
    while True:
        data = conn.recv(1 << 20)
        if not data:
            break
        out.write(data)
conn.close()
server.close()
print("received", flush=True)
