import docker
import os
import random
import time
from pathlib import Path
import threading
import socket
import subprocess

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


def start_container(directory, port, compose_file=None, target_file=None):
    """
    Run a container from that filepath
    filepath has the compose/docker file the dev wants to run
    Returns (container_id, port).
    """
    global DOCKER_CLIENT
    if not DOCKER_CLIENT:
        raise Exception("Docker client is not available")

    # Setup things needed and add a random number to name to avoid conflicts 
    project_name = f"dynamic-tester-{port}-{random.randint(1000, 9999)}"

    # Validate file:
    resolved = Path(directory).resolve()

    if not resolved.exists():
        raise ValueError(f"Path does not exist: {directory}")
    
    #If the user passed a file path insteal of a directory, take parent directory instead
    if resolved.is_file():
        resolved = resolved.parent
    
    #We start the container for one file at a time
    if target_file:
        try:
            #module_name = Path(target_file).stem
            
            container = DOCKER_CLIENT.containers.run(
                "python:3.11-slim",
                command=f"sh -c 'pip install flask flask-cors && python -m flask --app {target_file} run --host=0.0.0.0 --port=5000'",
                detach=True,
                name=project_name,
                ports={f"5000/tcp": ("127.0.0.1", port)},
                environment={"FLASK_RUN_HOST": "0.0.0.0"},
                volumes={str(resolved): {'bind': '/app', 'mode': 'ro'}},
                working_dir="/app",
                remove=True
            )
            container_id = project_name
            print(f"Session started for {target_file} on port {port}")
        except Exception as e:
            print(f"Error starting container: {e}")
            return None
    
    elif compose_file:
        resolved = Path(compose_file).resolve()
        if not resolved.exists():
            raise ValueError(f"Path does not exist: {compose_file}")

        # Compose file provided, we can run it
        result = subprocess.run(
            [
                "docker", "compose",
                "-f", compose_file,
                "--project-name", project_name,
                "up", "-d", "--build",
            ],
            cwd=str(resolved),
            env=os.environ,
            capture_output=True,
            text=True,
            shell=False,
        )
        if result.returncode != 0:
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
                network="bridge",
                remove=False,
                dns=["0.0.0.0"],
                dns_search=[],
                # Bind only to localhost so the port is not reachable
                # on any external network interface.
                ports={f"{port}/tcp": ("127.0.0.1", port)},
            )
            container_id = project_name
            container.reload()
            print(f"Container '{project_name}' started on port {port}")

        except Exception as e:
            # Exception happened, print and exit
            print(f"Warning: Could not connect to Docker: {e}")
            return
   
    # print(f"Started container {container_id} on port {port}")

    # Store in active containers
    active_containers[container_id] = {
        'port': port,
        'container_id': container_id,
        'filepath': str(directory),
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

    return container_id


def stop_container(container_id):
    """Stop and remove a running container"""
    if not container_id:
        return
    
    global DOCKER_CLIENT
    if not DOCKER_CLIENT:
        raise Exception("Docker client is not available")
    
    info = active_containers.get(container_id, {})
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

    if container_id in active_containers:
        del active_containers[container_id]
        print(f"Removed {container_id} from active containers")

def wait_for_port(port, timeout=30, interval=0.5):
    """
    poll until tcp opens up lmao
    """
    deadline = time.time() + timeout
    while time.time() < deadline:
        try:
            with socket.create_connection(("127.0.0.1", port), timeout=1):
                return True
        except (ConnectionRefusedError, OSError):
            time.sleep(interval)
    return False

def start_engine(filepath, port=5000, target_file=None):
    get_client()
<<<<<<< HEAD
    print(filepath)
    container_id = start_container(filepath, port=port, compose_file=compose_file)
    print(f"Container reachable at localhost:{port}")
=======
>>>>>>> 8a81f38 (First version of multiple docker containters per file working.)

    if target_file:
        container_id = start_container(filepath, port=port, target_file=target_file)
    else:
        compose_path = Path(filepath) / "compose.yaml"
        if not compose_path.exists():
            compose_path = Path(filepath) / "docker-compose.yml"

        if compose_path.exists():
            container_id = start_container(filepath, port=port, compose_file=str(compose_path))
        else:
            container_id = start_container(filepath, port=port)

    if not container_id:
        return None
    
    print(f"Container reachable at localhost:{port}")
    print(f"Waiting for port {port} to be ready...")

    if not wait_for_port(port, timeout=60):
        print(f"Timed out waiting for container on port {port} — stopping")
        stop_container(container_id)
        return

<<<<<<< HEAD
    print(f"Port {port} is up, running /test...")
    try:
        import urllib.request
        url = f"http://127.0.0.1:{port}/test"
        with urllib.request.urlopen(url, timeout=5) as response:
            body = response.read().decode()
            print(body)
    except AssertionError as e:
        print(f"Test failed: {e}")
    except Exception as e:
        print(f"Could not reach /test endpoint: {e}")
=======
    print("Giving Flask a second to boot...")
    time.sleep(3)
    print(f"Port {port} is up, running")
    # try:
    #     import urllib.request
    #     url = f"http://127.0.0.1:{port}/test"
    #     with urllib.request.urlopen(url, timeout=5) as response:
    #         body = response.read().decode()
    #         print(body)
    # except AssertionError as e:
    #     print(f"Test failed: {e}")
    # except Exception as e:
    #     print(f"Could not reach {url} : {e}")

    return container_id
>>>>>>> 8a81f38 (First version of multiple docker containters per file working.)
