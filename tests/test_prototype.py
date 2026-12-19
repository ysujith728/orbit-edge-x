import unittest
from urllib.error import HTTPError
from threading import Thread

from orbit_edge.contracts import DetectionEvent
from orbit_edge.frames import count_bright_pixels, synthetic_frame
from orbit_edge.head import create_server
from orbit_edge.worker import request_json, run_worker


class PrototypeTests(unittest.TestCase):
    def test_detector(self):
        for sequence in (0, 15, 55, 100):
            self.assertEqual(count_bright_pixels(synthetic_frame(sequence)), 64)

    def test_version_validation(self):
        event = DetectionEvent.create("node", 1, 64, 1000).to_dict()
        event["schema_version"] = 2
        with self.assertRaises(ValueError):
            DetectionEvent.parse(event)

    def test_http_and_duplicates(self):
        server = create_server("127.0.0.1", 0, "test-token")
        thread = Thread(target=server.serve_forever, daemon=True)
        thread.start()
        self.addCleanup(thread.join)
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        url = f"http://127.0.0.1:{server.server_port}"
        with self.assertRaises(HTTPError) as error:
            request_json(url, "/snapshot", "wrong")
        self.assertEqual(error.exception.code, 401)
        report = run_worker(url, "worker-a", "test-token", 3)
        self.assertEqual(report["raw_pixel_bytes"], 3 * 64 * 48)
        event = DetectionEvent.create("worker-b", 1, 64, 1000).to_dict()
        self.assertFalse(request_json(url, "/events", "test-token", event)["duplicate"])
        self.assertTrue(request_json(url, "/events", "test-token", event)["duplicate"])
        event["bright_pixels"] = 65
        with self.assertRaises(HTTPError) as error:
            request_json(url, "/events", "test-token", event)
        self.assertEqual(error.exception.code, 400)
        snapshot = request_json(url, "/snapshot", "test-token")
        self.assertEqual(snapshot["retained_event_count"], 4)
        self.assertEqual(snapshot["nodes"], ["worker-a", "worker-b"])

