# Steal code from CTF instancer I wrote for club and modify it

import docker
import os
import random
import json
import time
from pathlib import Path
import threading

UPTIME = int(os.environ.get("CHALLENGE_UPTIME", 0))
GHCR_S = os.environ.get("GHCR_SECRET", "none")
URL    = os.environ.get("URL", "http://127.0.0.1")
INSTANCE = int(os.environ.get("ENABLE_INSTANCING", 0)) == 1

docker_client = None
if INSTANCE:
    try:
        docker_client = docker.from_env()
        print("Docker client initialized successfully")
    except Exception as e:
        print(f"Warning: Could not connect to Docker: {e}")

    if docker_client and GHCR_S != "none":
        try:
            docker_client.login(
                username="oauth2accesstoken",
                password=GHCR_S,
                registry="ghcr.io"
            )
            print("Logged in to ghcr.io successfully")
        except Exception as e:
            print(f"Warning: Could not log in to ghcr.io: {e}")

active_containers = {}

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
        print(f"Auto-stopping container {container_id} after {uptime}s uptime")
        try:
            stop_container(container_id)
            print(f"Container {container_id} auto-stopped successfully")
        except Exception as e:
            print(f"Error auto-stopping container {container_id}: {e}")


def start_container(docker_url):
    """
    Pull (if needed) and run a container from docker_url.
    Returns (port, container_id).
    """
    if not docker_client:
        raise Exception("Docker client is not available")

    port = find_available_port()

    print(f"Pulling image {docker_url}...", flush=True)
    docker_client.images.pull(docker_url)
    print(f"Successfully pulled {docker_url}")

    container = docker_client.containers.run(
        docker_url,
        detach=True,
        ports={"80/tcp": port},
        name=f"challenge-{port}",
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
    if not docker_client:
        raise Exception("Docker client is not available")
    try:
        container = docker_client.containers.get(container_id)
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

def start_challenge(challenge_data):
    docker_url = challenge_data["docker"]
    if docker_url:
        port, id = start_container(docker_url)

        success = {
            'success': True,
            'port': port,
            'container_id': id,
            'uptime': UPTIME
        }

        if challenge_data["tcp"]:
            success["tcp"] = challenge_data["tcp"]
        else:
            success["url"] = f"{URL}:{port}"

        return success
    else:
        return {'success': False, 'error': 'Challenge Not Found'}
    
def stop_challenge(container_id):
    if container_id in active_containers:
        stop_container(container_id)
        return {'success': True}
    return {'success': False, 'error': 'Challenge Not Found'}