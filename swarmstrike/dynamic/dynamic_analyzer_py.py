import urllib.request
import urllib.parse
import urllib.error
from .payloads.python.payload_map import PAYLOAD_MAP
from ..models.ast_model import TaintFlow
from ..static.globalctx import GlobalTaintContext

class PythonDynamicAnalyzer:
    def __init__(self, port: int, ctx: GlobalTaintContext, default_values: dict[str, str]):
        self.port = port
        self.ctx = ctx
        self.default_values = default_values
    
    def analyze(self, flows: list[TaintFlow]):
        url = f"http://127.0.0.1:{self.port}"
        
        for flow in flows:
            target_param = getattr(flow.source, 'param_name', None)

            #We test the specific parameter linked to the flow
            query_data = self.default_values.copy()

            if not target_param:
                print(f"Skipping flow: No parameter name found for {flow.source.name}")
                continue

            if (flow.sanitized):
                print(f"\nSkipping sanitized flow from : {flow.source} to {flow.sink}")
                continue

            if (flow.endpoint == "/" or flow.endpoint == None):
                print(f"\nSkipping flow with no endpoint from : \n {flow.source} \n  | \n \|/ \n {flow.sink} \n")
                continue

            target_url = f"{url}{flow.endpoint}"

            sink_type = flow.sink.vuln_class
            payloads = PAYLOAD_MAP.get(sink_type, [])

            print(f"\n[*] Attacking {target_url} (Vulnerability: {sink_type})")
            if not payloads:
                print(f"No payloads found for sink type {sink_type}, skipping...")
                continue

            for payload in payloads:
                parameters = query_data.copy()
                parameters[target_param] = payload
                print(f"\n-> Payload: '{payload}'")
                print(f"-> Params: '{parameters}'")

                for method in flow.http_methods:
                    print(f"    Testing HTTP method: {method}")

                    try:
                        match method:
                            case "GET":                                
                                params = urllib.parse.urlencode(parameters)
                                
                                full_url = f"{target_url}?{params}"
                                req = urllib.request.Request(full_url, method='GET')

                                with urllib.request.urlopen(req, timeout=5) as response:
                                    body = response.read().decode('utf-8')
                                    print("App survived")
                                    print(f"Got response : {body}")

                            case "POST":
                                data = urllib.parse.urlencode(parameters).encode('utf-8')
                                req = urllib.request.Request(target_url, data=data, method='POST')
                                with urllib.request.urlopen(req, timeout=5) as response:
                                    body = response.read().decode('utf-8')
                                    print("App survived")
                                    print(f"Got response : {body}")

                            case _:
                                print(f"HTTP method {method} cannot be tsted yet")

                    except urllib.error.HTTPError as e: 
                        if e.code >= 500:
                            print(f" * Server crashed/errored (HTTP {e.code}) with payload!")
                        else:
                            print(f" * Server rejected payload safely (HTTP {e.code})")
                    except Exception as e:
                        print(f"/!\ Connection dropped or timed out! {e}")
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