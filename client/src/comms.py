import requests
from config import ClientConfig


class BackendClient:
    def __init__(self):
        self.base_url = ClientConfig.BACKEND_URL
        self.token = None

    def authenticate(self):
        url = f"{self.base_url}/token"
        data = {
            "username": ClientConfig.USERNAME,
            "password": ClientConfig.PASSWORD,
        }
        try:
            response = requests.post(url, data=data)
            response.raise_for_status()
            self.token = response.json()["access_token"]
            print("Authenticated successfully.")
            return True
        except requests.RequestException as e:
            print(f"Authentication failed: {e}")
            return False

    def get_command_for_text(self, text):
        """
        Send free-form text to the backend NLU endpoint and receive structured intent/slots.
        """
        url = f"{self.base_url}/process/text"
        headers = {"Authorization": f"Bearer {self.token}"} if self.token else {}
        payload = {"text": text}
        try:
            response = requests.post(url, json=payload, headers=headers)
            response.raise_for_status()
            return response.json()
        except requests.RequestException as e:
            print(f"Error processing text: {e}")
            return None

    def log_execution(self, command_name: str, status: str):
        """
        Send an execution audit log to the backend.
        command_name: human-readable command description (usually the original text).
        status: e.g. 'success' or 'failed'.
        """
        if not self.token:
            # Not authenticated; nothing to log.
            return

        url = f"{self.base_url}/audit"
        headers = {
            "Authorization": f"Bearer {self.token}",
            "Content-Type": "application/json",
        }
        payload = {
            "command_executed": command_name,
            "status": status,
        }

        try:
            response = requests.post(url, json=payload, headers=headers)
            # Logging is best-effort; don't raise if it fails, just print for visibility.
            if not response.ok:
                print(f"Failed to log execution (status {response.status_code}): {response.text}")
        except requests.RequestException as e:
            print(f"Error sending audit log: {e}")
