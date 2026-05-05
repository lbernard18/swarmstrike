# For now consider the version of docker_engine in branch docker integration :
from ..models.findings import Report, Finding
from pathlib import Path
import urllib.request
import docker_engine

class DynamicTestor():
    def __init__(self, path: Path, report: Report):
        self.path = path
        self.report = report
        self.containerId: str | None = None
        self.baseURL: str | None = None

    def start_container(self):
        docker_engine.get_client()
        result = docker_engine.start_container(self.path)
        if result is None:
            raise RuntimeError("Failed to start docker container")
        container_id, port = result
        self.containerId = container_id
        self.baseURL = f"http://127.0.0.1:{port}"


    def run_tests(self):
        try:
            for finding in self.report.findings :
                tf = finding.flow
                endpoint = tf.endpoint
                #Dummy
                try:
                    url = self.baseURL + endpoint
                    req = urllib.request.Request(url, method="GET")
                    with urllib.request.urlopen(req, timeout=5) as resp:
                        print(f"GET {endpoint} -> {resp.status}: {resp.read().decode()[:200]}")
                except urllib.error.HTTPError as e:
                    print(f"GET {endpoint} -> HTTP {e.code}")
                except Exception as e:
                    print(f"GET {endpoint} -> ERROR: {e}")
        finally:
            self.clean_up()

    def clean_up(self):
        docker_engine.stop_container(self.containerId)
