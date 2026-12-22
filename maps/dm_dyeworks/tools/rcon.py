#!/usr/bin/env python3
"""Minimal Source RCON client for driving a local test session of the game."""
import os, socket, struct, sys, time
HERE = os.path.dirname(os.path.abspath(__file__))
PORT = int(os.environ.get('PORT', 27065))   # own port: 27015/27025 belong to another project

def password():
    p = os.path.join(HERE, '.rcon_pw')
    if not os.path.exists(p):
        import secrets
        with open(p, 'w') as f:
            f.write(secrets.token_hex(12))
        os.chmod(p, 0o600)
    return open(p).read().strip()

class Rcon:
    def __init__(self, port=PORT, timeout=10):
        for h in ('127.0.0.1', '127.0.1.1'):      # a game client only listens on the hostname's address
            try: self.s = socket.create_connection((h, port), timeout=timeout); break
            except ConnectionRefusedError: self.s = None
        if self.s is None: raise ConnectionRefusedError(port)
        self.id = 0
        self._send(3, password())
        ok = False
        for _ in range(3):
            rid, typ, body = self._recv()
            if typ == 2:
                ok = rid != -1
                break
        if not ok:
            raise RuntimeError('rcon auth failed')
    def _send(self, typ, body):
        self.id += 1
        b = struct.pack('<ii', self.id, typ) + body.encode() + b'\0\0'
        self.s.sendall(struct.pack('<i', len(b)) + b)
        return self.id
    def _recvn(self, n):
        d = b''
        while len(d) < n:
            c = self.s.recv(n - len(d))
            if not c:
                raise EOFError
            d += c
        return d
    def _recv(self):
        n, = struct.unpack('<i', self._recvn(4))
        d = self._recvn(n)
        rid, typ = struct.unpack('<ii', d[:8])
        return rid, typ, d[8:-2].decode('latin1')
    def cmd(self, c, wait=0.3):
        self._send(2, c)
        self.s.settimeout(wait)
        out = ''
        try:
            while True:
                rid, typ, body = self._recv()
                out += body
        except (socket.timeout, TimeoutError):
            pass
        return out

if __name__ == '__main__':
    if sys.argv[1] == '--pw':
        password(); sys.exit(0)
    r = Rcon()
    for c in sys.argv[1:]:
        if c.startswith('sleep '):
            time.sleep(float(c.split()[1])); continue
        o = r.cmd(c)
        if o.strip():
            print(o.rstrip())
