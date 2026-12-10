from __future__ import annotations

from PySide6.QtNetwork import QLocalServer, QLocalSocket


DEFAULT_INSTANCE_KEY = "PawMindDesktopSingleInstance_v1"


class SingleInstanceGuard:
    def __init__(self, key: str = DEFAULT_INSTANCE_KEY):
        self.key = str(key or DEFAULT_INSTANCE_KEY)
        self._server: QLocalServer | None = None
        self._callback = None

    def set_activate_callback(self, callback):
        self._callback = callback

    def try_acquire(self, timeout_ms: int = 180) -> bool:
        probe = QLocalSocket()
        probe.connectToServer(self.key)
        if probe.waitForConnected(max(40, int(timeout_ms))):
            try:
                probe.write(b"SHOW\n")
                probe.flush()
                probe.waitForBytesWritten(120)
            finally:
                probe.disconnectFromServer()
                probe.close()
            return False
        probe.close()

        QLocalServer.removeServer(self.key)
        srv = QLocalServer()
        if not srv.listen(self.key):
            return False
        srv.newConnection.connect(self._on_new_connection)
        self._server = srv
        return True

    def _on_new_connection(self):
        srv = self._server
        if srv is None:
            return
        while srv.hasPendingConnections():
            sock = srv.nextPendingConnection()
            if sock is None:
                continue
            try:
                sock.waitForReadyRead(80)
                _ = bytes(sock.readAll())
            except Exception:
                pass
            finally:
                sock.disconnectFromServer()
                sock.close()
            if callable(self._callback):
                try:
                    self._callback()
                except Exception:
                    pass

    def release(self):
        if self._server is not None:
            try:
                self._server.close()
            except Exception:
                pass
            self._server = None
        try:
            QLocalServer.removeServer(self.key)
        except Exception:
            pass
