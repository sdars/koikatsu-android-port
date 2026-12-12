#!/usr/bin/env python3
# Serial console bridge: logs all guest output, accepts commands on 127.0.0.1:(port+1000).
import socket, select, sys, time
serial_port = int(sys.argv[1]); log = sys.argv[2]
cmd_port = serial_port + 1000
s = socket.create_connection(('127.0.0.1', serial_port))
s.setblocking(False)
ls = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
ls.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
ls.bind(('127.0.0.1', cmd_port)); ls.listen(4); ls.setblocking(False)
lf = open(log, 'ab', buffering=0)
clients = []
while True:
    r, _, _ = select.select([s, ls] + clients, [], [], 1.0)
    if s in r:
        try: d = s.recv(65536)
        except BlockingIOError: d = b''
        if not d:
            break
        lf.write(d)
    if ls in r:
        try: c, _ = ls.accept(); c.setblocking(False); clients.append(c)
        except BlockingIOError: pass
    for c in list(clients):
        if c in r:
            try: d = c.recv(65536)
            except BlockingIOError: d = b''
            if not d:
                clients.remove(c); c.close()
            else:
                try: s.sendall(d)
                except Exception: pass
