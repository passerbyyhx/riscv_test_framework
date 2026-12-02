"""In-process ASGI requests: no HTTP service, sockets, or lifespan worker.

Windows' default asyncio self-pipe uses a loopback TCP socket pair. The
restricted offline test runner instead polls the selector briefly for callbacks
from TestClient's portal thread. This loop is only for in-memory ASGI tests.
"""
import asyncio
import time
from fastapi.testclient import TestClient


class SocketFreeSelectorEventLoop(asyncio.SelectorEventLoop):
    def _make_self_pipe(self):
        self._ssock = self._csock = None

    def _close_self_pipe(self):
        pass

    def _write_to_self(self):
        pass

    def __init__(self):
        super().__init__()
        original_select = self._selector.select
        def poll(timeout=None):
            delay = 0.01 if timeout is None else min(0.01, max(0, timeout))
            if self._selector.get_map():
                return original_select(delay)
            time.sleep(delay)
            return []
        self._selector.select = poll


def configure_socket_free_loop():
    """Opt-in policy for the parent offline pytest process, never production."""
    class Policy(asyncio.DefaultEventLoopPolicy):
        def new_event_loop(self):
            return SocketFreeSelectorEventLoop()
    asyncio.set_event_loop_policy(Policy())


def request(app, target, *, method="GET", headers=None, body=b""):
    client = TestClient(app, base_url="http://127.0.0.1",
                        backend_options={"loop_factory": SocketFreeSelectorEventLoop})
    try:
        response = client.request(method, target, headers=headers, content=body)
        return response.status_code, response.json() if response.content else None
    finally:
        client.close()
