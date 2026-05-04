import docker
import os
import random
import time
from pathlib import Path
import threading
import subprocess

DOCKER_CLIENT = None    # Docker client
active_containers = {}  # Note all active containers
UPTIME = 30             # number of s container is up by (TODO: Maybe change this)

# Get docker client
def get_client():
    global DOCKER_CLIENT
    try:
        DOCKER_CLIENT = docker.from_env()
        print("Docker client initialized successfully")
    except Exception as e:
        print(f"Warning: Could not connect to Docker: {e}")

def find_available_port():
    """Find an available port by checking active containers"""
    max_attempts = 100
    for _ in range(max_attempts):
        port = random.randint(10000, 60000)
        if not any(c['port'] == port for c in active_containers.values()):
            return port
    raise Exception("Could not find available port!")

def auto_stop_container(container_id, uptime):
    """Background thread to automatically stop container after uptime expires"""
    time.sleep(uptime)

    if container_id in active_containers:
        # print(f"Auto-stopping container {container_id} after {uptime}s uptime")
        try:
            stop_container(container_id)
            print(f"Container {container_id} auto-stopped successfully")
        except Exception as e:
            # TODO: Force stop container when needed
            print(f"Error auto-stopping container {container_id}: {e}")

def create_newtork(network_name):
    """Create a (hopefully) airgapped network. Make it so only our tool can contact it"""
    global DOCKER_CLIENT
    DOCKER_CLIENT.networks.create(
        network_name,
        driver="bridge",
        internal=True,
        check_duplicate=True,
        # Try to disable icc, see if that works
        options={
            "com.docker.network.bridge.enable_icc": "false",
        },
    )

def create_access_network(network_name):
    """
    Create a networkt that allows us to access it
    """
    global DOCKER_CLIENT
    DOCKER_CLIENT.networks.create(
        network_name,
        driver="bridge",
        internal=False,
        check_duplicate=True,
        options={
            "com.docker.network.bridge.enable_icc": "false",
            "com.docker.network.bridge.enable_ip_masquerade": "false",
        },
    )

def delete_network(network_name):
    """Delete created network"""
    global DOCKER_CLIENT
    try:
        net = DOCKER_CLIENT.networks.get(network_name)
        net.remove()
        print(f"Removed network: {network_name}")
    except docker.errors.NotFound:
        pass
    except Exception as e:
        print(f"Warning: could not remove network {network_name}: {e}")


def start_container(directory):
    """
    Run a container from that filepath
    filepath has the compose/docker file the dev wants to run
    Returns (container_id, port).
    """
    global DOCKER_CLIENT
    if not DOCKER_CLIENT:
        raise Exception("Docker client is not available")

    # Setup things needed
    port = find_available_port()
    network_name = f"dynamic-engine-net-{port}"
    create_newtork(network_name)
    project_name = f"dynamic-tester-{port}"

    # Validate file:
    dir = Path(directory)
    resolved = dir.resolve()
    if not resolved.exists():
        raise ValueError(f"Path does not exist: {dir}")

    # TODO: Do we make devs specify if they want a Dockerfile or docker-compose.yaml?
    # Default to finding one here first.
    compose_file = None
    for name in ("docker-compose.yml", "docker-compose.yaml", "compose.yml", "compose.yaml"):
        path = dir / name
        if path.is_file():
            compose_file = path
            break

    if compose_file:
        # Compose file found, we can run it
        result = subprocess.run(
            [
                "docker", "compose",
                "-f", compose_file.name,
                "--project-name", project_name,
                "up", "-d", "--build",
            ],
            cwd=str(directory),
            # Manually hardcode some environment stuff here
            # TODO: Make sure this works, might consider removing os.environ later.
            env={**os.environ, "TESTER_HOST_PORT": str(port), "TESTER_NETWORK": network_name},
            capture_output=True,
            text=True,
            shell=False,
        )
        if result.returncode != 0:
            delete_network(network_name)
            raise RuntimeError(
                f"docker compose up failed:\nSTDOUT: {result.stdout}\nSTDERR: {result.stderr}"
            )
        
        containers = DOCKER_CLIENT.containers.list(filters={"label": f"com.docker.compose.project={project_name}"})
        if not containers:
            raise RuntimeError(f"No containers found for project {project_name}")
        
        container = containers[0]
        container.reload()

        container_id = project_name
        print(f"Compose project '{project_name}' started on port {port}")
    else:
        try:
            # Dockerfile, build and run normally
            image, build_logs = DOCKER_CLIENT.images.build(path=str(directory), tag=project_name, rm=True)
            container = DOCKER_CLIENT.containers.run(
                project_name,
                detach=True,
                name=project_name,
                network=network_name,
                remove=False,
                # Attempt number 2 to try to airgap, just remove all ip stuff
                dns=["0.0.0.0"],
                sysctls={
                    "net.ipv4.ip_forward": "0",
                    "net.ipv4.conf.all.forwarding": "0",
                },
                # TODO: Figure this out as well, at bk we had a 5000 to web default but that might not be the case
                # with actual tools later
                ports={"5000/tcp": port},
            )
            container_id = container.id

            container.reload()

        except Exception as e:
            # Exception happened, print and exit
            print(f"Warning: Could not connect to Docker: {e}")
            delete_network(network_name)
            return
   
    # print(f"Started container {container_id} on port {port}")

    # Store in active containers
    active_containers[container_id] = {
        'port': port,
        'container_id': container_id,
        'filepath': str(directory),
        'network_name': network_name,
        'compose_file': str(compose_file) if compose_file else None,
        'started_at': time.time(),
        'uptime': UPTIME,
    }

    # Start auto-stop timer if uptime is set
    if UPTIME > 0:
        timer_thread = threading.Thread(
            target=auto_stop_container,
            args=(container_id, UPTIME),
            daemon=True
        )
        timer_thread.start()

    return container_id, port


def stop_container(container_id):
    """Stop and remove a running container"""
    global DOCKER_CLIENT
    if not DOCKER_CLIENT:
        raise Exception("Docker client is not available")
    
    info = active_containers.get(container_id, {})
    network_name = info.get('network_name')
    compose_file = info.get('compose_file')

    if compose_file:
        # Delete compose file
        result = subprocess.run(
            [
                "docker", "compose",
                "-f", Path(compose_file).name,
                "--project-name", container_id,
                "down", "--volumes", "--remove-orphans",
            ],
            cwd=info.get('filepath', '.'),
            capture_output=True,
            text=True,
            shell=False,
        )
        if result.returncode != 0:
            print(f"Warning: compose down had errors:\n{result.stderr}")
        else:
            print(f"Compose project '{container_id}' stopped")
    else:
        # Dockerfiles
        try:
            container = DOCKER_CLIENT.containers.get(container_id)
            container.stop()
            container.remove()
            print(f"Stopped and removed container {container_id}")
        except docker.errors.NotFound:
            print(f"Container {container_id} not found (may have already been removed)")
        except Exception as e:
            print(f"Error stopping container {container_id}: {e}")
            raise
    
    # Remove netwrk
    if network_name:
        delete_network(network_name)

    if container_id in active_containers:
        del active_containers[container_id]
        print(f"Removed {container_id} from active containers")

def start_engine(filepath):
    get_client()
    print(filepath)
    container_id, container_port  = start_container(filepath)
    print(f"Container reachable at localhost:{container_port}")

    time.sleep(2)

    try:
        import urllib.request
        url = f"http://127.0.0.1:{container_port}/test"
        with urllib.request.urlopen(url, timeout=5) as response:
            body = response.read().decode()
            print(body)
    except AssertionError as e:
        print(f"Test failed: {e}")
    except Exception as e:
        print(f"Could not reach /test endpoint: {e}")
    
    time.sleep(UPTIME)