import sys
import os
import time
import requests
import subprocess

# Add client/src to sys.path
sys.path.append(os.path.join(os.path.dirname(__file__), "src"))

from comms import BackendClient
from executor import CommandExecutor
from config import ClientConfig

def test_integration():
    print("Starting Integration Test...")
    
    # Wait for backend to be ready
    for _ in range(10):
        try:
            requests.get("http://localhost:8000/")
            break
        except requests.ConnectionError:
            print("Waiting for backend...")
            time.sleep(1)
    else:
        print("Backend failed to start.")
        return

    client = BackendClient()
    executor = CommandExecutor()

    # Authenticate
    if client.authenticate():
        print("Authentication Success!")
    else:
        print("Authentication Failed!")
        return

    # Test Commands
    test_inputs = [
        "open calculator",
        "search for python",
        "shutdown computer" # Should just print simulation
    ]

    for text in test_inputs:
        print(f"\nTesting: {text}")
        command_data = client.get_command_for_text(text)
        if command_data:
            print(f"Server Response: {command_data}")
            executor.execute(command_data)
        else:
            print("Failed to get response.")

if __name__ == "__main__":
    test_integration()
