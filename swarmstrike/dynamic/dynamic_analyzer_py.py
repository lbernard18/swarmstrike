import urllib.request
import urllib.parse
import urllib.error
from .payloads.python.payload_map import PAYLOAD_MAP
from ..models.ast_model import TaintFlow

class PythonDynamicAnalyzer:
    def __init__(self, port: int):
        self.port = port
    
    def analyze(self, flows: list[TaintFlow]):
        url = f"http://127.0.0.1:{self.port}"
        
        for flow in flows:
            target_param = getattr(flow.source, 'param_name', None)

            if not target_param:
                print(f"Skipping flow: No parameter name found for {flow.source.name}")
                continue

            if (flow.sanitized):
                print(f"\nSkipping sanitized flow from : {flow.source} to {flow.sink}")
                continue

            if (flow.endpoint == "/" or flow.endpoint == None):
                print(f"\nSkipping flow with no endpoint from : {flow.source} to {flow.sink}")
                continue

            target_url = f"{url}{flow.endpoint}"

            sink_type = flow.sink.vuln_class
            payloads = PAYLOAD_MAP.get(sink_type, [])

            print(f"\n[*] Attacking {target_url} (Vulnerability: {sink_type})")
            if not payloads:
                print(f"No payloads found for sink type {sink_type}, skipping...")
                continue

            for payload in payloads:
                for method in flow.http_methods:
                    print(f"Testing HTTP method: {method}")

                    #We test the specific parameter linked to the flow
                    query_data = {target_param: payload}
                    print(f"Query data : {query_data}")

                    try:
                        match method:
                            case "GET":
                                print(f"[   ] Testing payload: '{payload}'")
                                
                                params = urllib.parse.urlencode(query_data)
                                
                                full_url = f"{target_url}?{params}"
                                req = urllib.request.Request(full_url, method='GET')

                                with urllib.request.urlopen(req, timeout=5) as response:
                                    print("App survived")
                            case "POST":
                                print(f"\n[   ] Testing payload: {payload}")
                                data = urllib.parse.urlencode(query_data).encode('utf-8')
                                req = urllib.request.Request(target_url, data=data, method='POST')
                                with urllib.request.urlopen(req, timeout=5) as response:
                                    print("App survived")

                            case _:
                                print(f"HTTP method {method} cannot be tsted yet")

                    except urllib.error.HTTPError as e: 
                        if e.code >= 500:
                            print(f"Server crashed/errored (HTTP {e.code}) with payload!")
                        else:
                            print(f"Server rejected payload safely (HTTP {e.code})")
                    except Exception as e:
                        print(f"Connection dropped or timed out! {e}")
#                try:
#                    print(f"\n[   ] Testing payload: {payload}")
#                    
#                    # Use GET parameters that Flask actually expects
#                    params = urllib.parse.urlencode({
#                        'id': payload,
#                        'cmd': payload,
#                        'path': payload
#                    })
                    
#                    full_url = f"{target_url}?{params}"
#                    req = urllib.request.Request(full_url, method='GET')
                    # try:
                    #     print(f"\n[   ] Testing payload: {payload}")
                    #     data = urllib.parse.urlencode({'input' : payload}).encode('utf-8')
                    #     req = urllib.request.Request(target_url, data=data, method='POST')

                    #     with urllib.request.urlopen(req, timeout=5) as response:
                    #         print("App survived")
                    
                    # except urllib.error.HTTPError as e: 
                    #     if e.code >= 500:
                    #         print(f"Server crashed/errored (HTTP {e.code}) with payload!")
                    #     else:
                    #         print(f"Server rejected payload safely (HTTP {e.code})")
                    # except Exception as e:
                    #     print(f"Connection dropped or timed out! {e}")


    if __name__ == "__main__":
        print("Starting dynamic analysis against localhost:5000...")
        #Replace with flows and port
        
        analyze(5000)