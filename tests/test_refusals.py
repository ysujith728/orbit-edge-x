"""Every server must deliver its refusal even when the body arrives late."""

import socket
import unittest
from threading import Thread
from time import sleep

try:
    from orbit_edge.cluster.http import create_server as cluster_server
    from orbit_edge.cluster.registry import ClusterRegistry
    from orbit_edge.search.http import create_search_server
    from orbit_edge.search.index import SightingIndex
    from orbit_edge.transport.http import PeerServerState
    from orbit_edge.transport.http import create_server as peer_server
except ModuleNotFoundError as error:  # The starter checks run without packages.
    raise unittest.SkipTest(str(error)) from error

from orbit_edge.head import create_server as starter_server


def refuse(server, path, size=200_000):
    """Send headers first and the body slowly, as a busy network would."""
    Thread(target=server.serve_forever, daemon=True).start()
    try:
        with socket.create_connection(("127.0.0.1", server.server_port), timeout=5) as client:
            client.sendall(
                f"POST {path} HTTP/1.1\r\nHost: x\r\nAuthorization: Bearer wrong\r\n"
                f"Content-Type: application/json\r\nContent-Length: {size}\r\n\r\n".encode()
            )
            for _ in range(4):
                sleep(0.05)
                client.sendall(b" " * (size // 4))
            return client.recv(4_096).split(b"\r\n")[0]
    finally:
        server.shutdown()
        server.server_close()


class RefusalTests(unittest.TestCase):
    def test_wrong_token_is_always_answered_with_401(self):
        servers = {
            "/events": starter_server("127.0.0.1", 0, "right"),
            "/v1/nodes/register": cluster_server("127.0.0.1", 0, ClusterRegistry("right")),
            "/v1/events": peer_server("127.0.0.1", 0, PeerServerState(token="right")),
            "/v1/search": create_search_server("127.0.0.1", 0, "right", SightingIndex()),
        }
        for path, server in servers.items():
            with self.subTest(path=path):
                self.assertIn(b"401", refuse(server, path))


if __name__ == "__main__":
    unittest.main()
