#!/usr/bin/env python3
"""Serve a file to the guest in fixed-size chunks, one connection per chunk.

Usage: sendchunks.py <path> <port> <chunk_bytes>
Each accepted connection receives the next chunk in order; the server exits
after the last byte has been written.
"""
import os
import socket
import sys

path, port, chunk = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
size = os.path.getsize(path)
chunks = (size + chunk - 1) // chunk
server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
server.bind(("0.0.0.0", port))
server.listen(1)
print(f"listening {port} size={size} chunks={chunks}", flush=True)
with open(path, "rb") as source:
    for index in range(chunks):
        conn, addr = server.accept()
        print(f"chunk {index + 1}/{chunks} from {addr}", flush=True)
        remaining = chunk
        while remaining > 0:
            data = source.read(min(1 << 20, remaining))
            if not data:
                break
            conn.sendall(data)
            remaining -= len(data)
        conn.shutdown(socket.SHUT_WR)
        conn.close()
server.close()
print("done", flush=True)
