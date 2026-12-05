import threading
import unittest
import urllib.request

from server import make_server


class HealthTest(unittest.TestCase):
    def test_health_returns_ok(self):
        server = make_server(port=0)
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            url = f"http://127.0.0.1:{server.server_port}/health"
            with urllib.request.urlopen(url) as response:
                self.assertEqual(response.status, 200)
                self.assertIn(b'"status": "ok"', response.read())
        finally:
            server.shutdown()
            server.server_close()


class TasksTest(unittest.TestCase):
    def test_tasks_list(self):
        server = make_server(port=0)
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            url = f"http://127.0.0.1:{server.server_port}/tasks"
            with urllib.request.urlopen(url) as response:
                self.assertEqual(response.status, 200)
                self.assertIn(b'"tasks"', response.read())
        finally:
            server.shutdown()
            server.server_close()


if __name__ == "__main__":
    unittest.main()
