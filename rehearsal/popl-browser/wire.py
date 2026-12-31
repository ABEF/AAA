"""One ephemeral browser session. Carry only the lab's TLS stream over the reviewed SSH pipe."""
import base64
import socket
import threading

SITE = ('127.0.0.1',18443)


class Pipe:
    def __init__(self, stream):
        self.stream = stream
        self.lock = threading.Lock()
        self.sockets = {}
        self.threads = []
        self.remaining = 32 * 1024**2
        self.last = 0

    def send(self, tag, body=b''):
        frame = tag.encode() + b' ' + base64.b64encode(body) + b'\n'
        with self.lock:
            self.remaining -= len(frame)
            if self.remaining < 0 or len(frame) > 65536:
                raise ValueError('Lab output bound')
            while frame:
                written = self.stream.write(frame)
                if not written:
                    raise OSError('Closed control channel')
                frame = frame[written:]
            self.stream.flush()

    def attach(self, number, conn):
        if not self.last < number <= 64 or len(self.sockets) >= 12:
            conn.close()
            raise ValueError('Lab connection bound')
        self.last = number
        self.sockets[number] = conn
        conn.settimeout(45)
        def receive():
            try:
                while data := conn.recv(16384):
                    self.send(str(number),data)
            except OSError:
                pass
            finally:
                self.detach(number)
                try:
                    self.send(str(number))
                except OSError:
                    pass
        th = threading.Thread(target=receive,daemon=True)
        self.threads.append(th)
        th.start()

    def detach(self, number):
        sock = self.sockets.pop(number,None)
        if sock:
            try:
                sock.shutdown(socket.SHUT_RDWR)
            except OSError:
                pass
            sock.close()

    def deliver(self, number, body):
        if not body:
            self.detach(number)
        elif (conn := self.sockets.get(number)) is not None:
            try:
                conn.sendall(body)
            except OSError:
                self.detach(number)

    def close(self):
        for number in list(self.sockets):
            self.detach(number)
        for th in self.threads:
            th.join(1)
            if th.is_alive():
                raise RuntimeError('TLS stream did not stop')


def frames(stream):
    remaining = 32 * 1024**2
    while line := stream.readline(65537):
        remaining -= len(line)
        if remaining < 0 or len(line)>65536 or not line.endswith(b'\n'):
            raise ValueError('Lab input bound')
        tag, body = line[:-1].split(b' ',1)
        yield tag.decode('ascii'),base64.b64decode(body,validate=True)
