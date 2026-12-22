#!/usr/bin/env python3
"""Source RCON client for the local test server or test client.

  rcon.py "command" ["command" ...]      (PORT env var selects the port, default 27015)
"""
import os, socket, struct, sys, time

HERE = os.path.dirname(os.path.abspath(__file__))


def password():
    """Random per-checkout password kept out of git; created on first use."""
    p = os.path.join(HERE, '.rcon_pw')
    if not os.path.exists(p):
        import secrets
        fd = os.open(p, os.O_CREAT | os.O_WRONLY | os.O_EXCL, 0o600)
        with os.fdopen(fd, 'w') as f:
            f.write(secrets.token_hex(12))
    return open(p).read().strip()


class Rcon:
    def __init__(self, port=None, host=None, timeout=10):
        port = int(port or os.environ.get('PORT', 27015))
        self.timeout = timeout
        # a server listens on every address, a game client only on the hostname's (127.0.1.1 on Debian/Ubuntu)
        for h in [host] if host else ['127.0.0.1', '127.0.1.1']:
            self.addr = (h, port)
            try:
                self.connect()
                return
            except ConnectionRefusedError:
                err = sys.exc_info()[1]
        raise err

    def connect(self):
        self.s = socket.create_connection(self.addr, self.timeout)
        self.s.settimeout(self.timeout)
        self.i = 10
        self._send(3, password())
        while True:
            i, t, _ = self._recv()
            if t == 2:
                if i == -1:
                    raise PermissionError('rcon password rejected')
                return

    def _send(self, t, body):
        self.i += 1
        b = struct.pack('<ii', self.i, t) + body.encode() + b'\0\0'
        self.s.sendall(struct.pack('<i', len(b)) + b)
        return self.i

    def _read(self, n):
        b = b''
        while len(b) < n:
            c = self.s.recv(n - len(b))
            if not c:
                raise ConnectionError('rcon closed')
            b += c
        return b

    def _recv(self):
        n = struct.unpack('<i', self._read(4))[0]
        d = self._read(n)
        i, t = struct.unpack_from('<ii', d)
        return i, t, d[8:-2].decode('utf-8', 'replace')

    def cmd(self, c):
        """Run a command and return its full (possibly multi-packet) output."""
        i = self._send(2, c)
        end = self._send(0, '')          # the server echoes this after the real reply
        out = []
        while True:
            j, t, body = self._recv()
            if j == end:
                # the echo is followed by one extra packet on some builds; drain without blocking
                self.s.settimeout(0.03)
                try:
                    self._recv()
                except (socket.timeout, TimeoutError):
                    pass
                self.s.settimeout(self.timeout)
                return ''.join(out)
            if j == i:
                out.append(body)


def wait(port=None, limit=120):
    t = time.time()
    while time.time() - t < limit:
        try:
            return Rcon(port)
        except (OSError, ConnectionError):
            time.sleep(1)
    raise SystemExit('server did not answer rcon in time')


if __name__ == '__main__':
    r = Rcon()
    for c in sys.argv[1:]:
        print(r.cmd(c), end='')
