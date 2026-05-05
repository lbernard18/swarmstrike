import urllib.request
import urllib.parse
import urllib.error
from .payloads.python.payload_map import PAYLOAD_MAP
from ..models.ast_model import TaintFlow

class PythonDynamicAnalyzer:
    def __init__(self, port: int):
        self.port = port
    
    def analyze(self, flows: list[TaintFlow]):
        url = f"http://127.0.0.1:{self.port}/test"
        
        for flow in flows:
            if (flow.sanitized):
                print(f"\nSkipping sanitized flow from : {flow.source} to {flow.sink}")
                continue

            if (flow.endpoint == "/"):
                print(f"\nSkipping flow with no endpoint from : {flow.source} to {flow.sink}")
                continue

            target_url = f"{url}{flow.endpoint}"

            sink_type = flow.sink.vuln_class
            payloads = PAYLOAD_MAP.get(sink_type, [])

            print(f"\n Attacking {target_url} (Vulnerability: {sink_type})")

            for payload in payloads:
                try:
                    data = urllib.parse.urlencode({'input' : payload}).encode('utf-8')
                    req = urllib.request.Request(target_url, data=data, method='POST')

                    with urllib.request.urlopen(req, timeout=5) as response:
                        print("App survived")
                
                except urllib.error.HTTPError as e: 
                    if e.code >= 500:
                        print(f"Server crashed/errored (HTTP {e.code}) with payload!")
                    else:
                        print(f"Server rejected payload safely (HTTP {e.code})")
                except Exception as e:
                    print(f"Connection dropped or timed out! {e}")


    if __name__ == "__main__":
        print("Starting dynamic analysis against localhost:5000...")
        #Replace with flows and port
        
        analyze(5000)