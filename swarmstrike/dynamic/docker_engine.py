# Steal code from CTF instancer I wrote for club and modify it
import docker
import os
import random
import json
import time
from pathlib import Path
import threading

DOCKER_CLIENT = None    # Docker client
active_containers = {}  # Note all active containers
UPTIME = 60             # number of s container is up by (TODO: Maybe change this)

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


def start_container(filepath):
    """
    Run a container from that filepath
    Returns (port, container_id).
    """
    global DOCKER_CLIENT
    if not DOCKER_CLIENT:
        raise Exception("Docker client is not available")

    # Setup things needed
    port = find_available_port()
    network_name = f"dynamic-engine-net-{port}"
    create_newtork(network_name)

    container = DOCKER_CLIENT.containers.run(
        docker_url,
        detach=True,
        ports={"80/tcp": port},
        name=f"fuzzer-{port}",
        remove=False
    )

    container_id = container.id
    print(f"Started container {container_id} on port {port}")

    # Store in active containers
    active_containers[container_id] = {
        'port': port,
        'container_id': container_id,
        'docker_url': docker_url,
        'started_at': time.time(),
        'uptime': UPTIME
    }

    # Start auto-stop timer if uptime is set
    if UPTIME > 0:
        timer_thread = threading.Thread(
            target=auto_stop_container,
            args=(container_id, UPTIME),
            daemon=True
        )
        timer_thread.start()

    return port, container_id


def stop_container(container_id):
    """Stop and remove a running container"""
    global DOCKER_CLIENT
    if not DOCKER_CLIENT:
        raise Exception("Docker client is not available")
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

    if container_id in active_containers:
        del active_containers[container_id]
        print(f"Removed {container_id} from active containers")
