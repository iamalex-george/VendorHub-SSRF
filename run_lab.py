import os
import sys
import time
import socket
import secrets
import subprocess
from pathlib import Path
from database.db import initialize_database

BASE_DIR = Path(__file__).resolve().parent

SERVICES = [
    ("Initial test service", "modules.test_service", 8001),
    ("Restricted test service", "modules.restricted_test_service", 8002),
    ("VendorHub application", "app.py", 5000),
]

processes = []


def port_available(port):
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        try:
            sock.bind(("127.0.0.1", port))
            return True
        except OSError:
            return False


def wait_for_service(process, port, name):
    deadline = time.monotonic() + 10

    while time.monotonic() < deadline:
        if process.poll() is not None:
            raise RuntimeError(f"{name} stopped during startup.")

        try:
            with socket.create_connection(
                ("127.0.0.1", port), timeout=0.5
            ):
                return
        except OSError:
            time.sleep(0.2)

    raise RuntimeError(f"{name} did not start on port {port}.")


def stop_services():
    print("\nStopping VendorHub services...")

    for process in reversed(processes):
        if process.poll() is None:
            process.terminate()

    for process in reversed(processes):
        if process.poll() is None:
            try:
                process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait()

    print("All VendorHub services stopped.")


def main():
    os.chdir(BASE_DIR)

    env = os.environ.copy()
    env.setdefault("VENDORHUB_SECRET_KEY", secrets.token_hex(32))

    for name, _, port in SERVICES:
        if not port_available(port):
            print(f"ERROR: Port {port} is already occupied.")
            print(f"Cannot start {name}.")
            return 1

    print("\nInitializing VendorHub database...")
    initialize_database()
    print("Database initialized successfully.")

    print("=" * 48)
    print("          VENDORHUB LAB STARTUP")
    print("=" * 48)

    try:
        for name, target, port in SERVICES:
            if target.endswith(".py"):
                command = [sys.executable, target]
            else:
                command = [sys.executable, "-m", target]

            print(f"\nStarting {name} on port {port}...")

            process = subprocess.Popen(command, env=env)
            processes.append(process)

            wait_for_service(process, port, name)
            print(f"READY: {name} - 127.0.0.1:{port}")

        print("\n" + "=" * 48)
        print("VENDORHUB IS READY")
        print("Application: http://127.0.0.1:5000")
        print("Press Ctrl+C to stop all services.")
        print("=" * 48)

        while True:
            for process in processes:
                if process.poll() is not None:
                    raise RuntimeError(
                        "A VendorHub service stopped unexpectedly."
                    )
            time.sleep(1)

    except KeyboardInterrupt:
        print("\nShutdown requested.")

    except Exception as error:
        print(f"\nSTARTUP/RUNTIME ERROR: {error}")
        stop_services()
        return 1

    stop_services()
    return 0


if __name__ == "__main__":
    sys.exit(main())
