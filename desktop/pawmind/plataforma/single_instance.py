from __future__ import annotations

import ctypes
import sys

from PySide6.QtNetwork import QLocalServer, QLocalSocket


DEFAULT_INSTANCE_KEY = "PawMindDesktopSingleInstance_v1"
_ERROR_ALREADY_EXISTS = 183


class SingleInstanceGuard:
    def __init__(self, key: str = DEFAULT_INSTANCE_KEY):
        self.key = str(key or DEFAULT_INSTANCE_KEY)
        self._server: QLocalServer | None = None
        self._mutex_handle = None
        self._acquired = False
        self._callback = None

    def set_activate_callback(self, callback):
        self._callback = callback

    def _acquire_os_mutex(self) -> bool:
        if sys.platform != "win32":
            return True
        try:
            k32 = ctypes.WinDLL("kernel32", use_last_error=True)
            k32.CreateMutexW.argtypes = [ctypes.c_void_p, ctypes.c_int, ctypes.c_wchar_p]
            k32.CreateMutexW.restype = ctypes.c_void_p
            k32.CloseHandle.argtypes = [ctypes.c_void_p]
            k32.CloseHandle.restype = ctypes.c_int
            handle = k32.CreateMutexW(None, 0, f"Local\\{self.key}")
            err = ctypes.get_last_error()
            if not handle:
                return True
            if err == _ERROR_ALREADY_EXISTS:
                k32.CloseHandle(handle)
                return False
            self._mutex_handle = handle
            return True
        except Exception:
            return True

    def _release_os_mutex(self):
        handle = self._mutex_handle
        self._mutex_handle = None
        if handle and sys.platform == "win32":
            try:
                k32 = ctypes.WinDLL("kernel32", use_last_error=True)
                k32.CloseHandle.argtypes = [ctypes.c_void_p]
                k32.CloseHandle.restype = ctypes.c_int
                k32.CloseHandle(handle)
            except Exception:
                pass

    def _signal_existing(self, timeout_ms: int) -> bool:
        probe = QLocalSocket()
        probe.connectToServer(self.key)
        try:
            if probe.waitForConnected(max(40, int(timeout_ms))):
                try:
                    probe.write(b"SHOW\n")
                    probe.flush()
                    probe.waitForBytesWritten(120)
                finally:
                    probe.disconnectFromServer()
                return True
            return False
        finally:
            probe.close()

    def try_acquire(self, timeout_ms: int = 180) -> bool:
        if not self._acquire_os_mutex():
            self._signal_existing(timeout_ms)
            return False

        if self._signal_existing(timeout_ms):
            self._release_os_mutex()
            return False

        QLocalServer.removeServer(self.key)
        srv = QLocalServer()
        if not srv.listen(self.key):
            self._release_os_mutex()
            return False
        srv.newConnection.connect(self._on_new_connection)
        self._server = srv
        self._acquired = True
        return True

    def _on_new_connection(self):
        srv = self._server
        if srv is None:
            return
        while srv.hasPendingConnections():
            sock = srv.nextPendingConnection()
            if sock is None:
                continue
            done = [False]

            def _finish(s=sock, flag=done):
                if flag[0]:
                    return
                flag[0] = True
                try:
                    _ = bytes(s.readAll())
                except Exception:
                    pass
                try:
                    s.disconnectFromServer()
                    s.close()
                    s.deleteLater()
                except Exception:
                    pass
                if callable(self._callback):
                    try:
                        self._callback()
                    except Exception:
                        pass

            if sock.bytesAvailable() > 0 or sock.state() == QLocalSocket.UnconnectedState:
                _finish()
            else:
                sock.readyRead.connect(_finish)
                sock.disconnected.connect(_finish)

    def release(self):
        was_acquired = bool(self._acquired or self._server is not None)
        self._acquired = False
        if self._server is not None:
            try:
                self._server.close()
            except Exception:
                pass
            self._server = None
        if was_acquired:
            try:
                QLocalServer.removeServer(self.key)
            except Exception:
                pass
        self._release_os_mutex()
