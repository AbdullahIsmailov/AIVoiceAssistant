import os
import subprocess
import platform
import shutil
from typing import Optional, Dict, Any

from comms import BackendClient


class CommandExecutor:
    def __init__(self, backend_client: Optional[BackendClient] = None):
        self.backend_client = backend_client

    def execute(self, command_data: Dict[str, Any]):
        if not command_data:
            print("No command data received.")
            return

        intent = command_data.get("intent")
        slots = command_data.get("slots", {}) or {}
        raw_text = command_data.get("raw_text")

        # Use the original text if available, otherwise fall back to a structured description.
        command_description = raw_text or f"{intent} {slots}"

        print(f"Executing intent: {intent} with slots: {slots}")

        status = "failed"
        try:
            if intent == "OPEN_APP":
                app_name = slots.get("app_name")
                if app_name:
                    self._open_app(app_name)
                    status = "success"
            elif intent == "WEB_SEARCH":
                query = slots.get("query")
                if query:
                    self._web_search(query)
                    status = "success"
            elif intent == "OPEN_WEBSITE":
                url = slots.get("url")
                if url:
                    self._open_website(url)
                    status = "success"
            elif intent == "CLOSE_APP":
                app_name = slots.get("app_name")
                if app_name:
                    self._close_app(app_name)
                    status = "success"
            elif intent == "SYSTEM_CONTROL":
                action = slots.get("action")
                if action:
                    self._system_control(action)
                    status = "success"
            else:
                print(f"Unknown intent: {intent}")
                status = "failed"
        except Exception as e:
            print(f"Error while executing command: {e}")
            status = "failed"
        finally:
            if self.backend_client:
                self.backend_client.log_execution(command_description, status)

    def _open_app(self, app_name):
        print(f"Opening {app_name}...")
        
        # 0. Handle chained commands (e.g., "open terminal and type ls")
        extra_action = None
        if " and " in app_name:
            parts = app_name.split(" and ", 1)
            app_name = parts[0].strip()
            extra_action = parts[1].strip()
            print(f"Detected chained command: App='{app_name}', Action='{extra_action}'")
            
            # Special case for "create file" -> convert to "type" commands if needed, 
            # or handle it in _execute_extra_action.
            # "create file named [filename]"
            if "create file" in extra_action:
                 # Clean up the action for simpler processing
                 pass

        # 1. Known mapping for common apps (expand this list!)
        app_mapping = {
            "calculator": "gnome-calculator",
            "camera": "cheese",
            "terminal": "gnome-terminal",
            "console": "gnome-terminal",
            "settings": "gnome-control-center",
            "calendar": "gnome-calendar",
            "file": "nautilus",
            "files": "nautilus",
            "explorer": "nautilus",
            "browser": "firefox",
            "web": "firefox",
            "chrome": "google-chrome",
            "text editor": "gedit",
            "notepad": "gedit",
            "cursor": "cursor",
            "telegram": "telegram-desktop"
        }
        
        target_app = app_mapping.get(app_name.lower(), app_name.lower())
        
        launched = False
        try:
            # 2. Try launching directly
            if shutil.which(target_app):
                subprocess.Popen([target_app])
                launched = True

            # 3. Try to find in .desktop files if it's not a direct command
            if not launched:
                desktop_file = self._find_app_in_desktop_files(app_name)
                if desktop_file:
                    print(f"Found desktop file for {app_name}: {desktop_file}")
                    # Try launching using gtk-launch with the desktop file ID (filename without path)
                    desktop_id = os.path.basename(desktop_file)
                    if desktop_id.endswith(".desktop"):
                        desktop_id = desktop_id[:-8] # Strip .desktop extension
                        
                    try:
                        subprocess.Popen(["gtk-launch", desktop_id])
                        launched = True
                    except Exception as e:
                        print(f"gtk-launch failed: {e}. Trying fallback...")
                    
                    # Fallback: Parse Exec= line content if gtk-launch fails
                    if not launched:
                        exec_cmd = self._parse_exec_from_desktop_file(desktop_file)
                        if exec_cmd:
                            print(f"Executing raw command: {exec_cmd}")
                            subprocess.Popen(exec_cmd, shell=True)
                            launched = True

            # 4. Fallback to gtk-launch with original name
            if not launched and shutil.which("gtk-launch"):
                 subprocess.Popen(["gtk-launch", app_name])
                 launched = True # Optimistic

            if not launched:
                print(f"Could not find executable for {app_name}")
            
            # 5. Execute extra action if launched
            if launched and extra_action:
                self._execute_extra_action(extra_action)

        except Exception as e:
            print(f"Failed to open app: {e}")

    def _find_app_in_desktop_files(self, app_name):
        """Search structured .desktop files for a matching Name entry."""
        import glob
        search_dirs = [
            "/usr/share/applications",
            os.path.expanduser("~/.local/share/applications"),
            "/var/lib/flatpak/exports/share/applications",
            "/var/lib/snapd/desktop/applications"
        ]
        
        app_name_clean = app_name.lower().replace(" ", "")
        
        for directory in search_dirs:
            if not os.path.exists(directory):
                continue
                
            for filepath in glob.glob(os.path.join(directory, "*.desktop")):
                try:
                    with open(filepath, "r", errors='ignore') as f:
                        content = f.read()
                        content_lower = content.lower()
                        # Simple check if Name= matches
                        if f"name={app_name.lower()}" in content_lower:
                            return filepath
                        # Check name without spaces
                        if f"name={app_name_clean}" in content_lower:
                            return filepath
                        # Check "GenericName"
                        if f"genericname={app_name.lower()}" in content_lower:
                            return filepath
                except:
                    continue
        return None

    def _parse_exec_from_desktop_file(self, filepath):
        """Parse the Exec= line from a .desktop file."""
        try:
            with open(filepath, "r", errors='ignore') as f:
                for line in f:
                    if line.startswith("Exec="):
                        cmd = line.strip()[5:]
                        # Remove % codes (e.g., %u, %F)
                        cmd = ' '.join([part for part in cmd.split() if not part.startswith('%')])
                        return cmd
        except:
            pass
        return None

    def _execute_extra_action(self, action):
        """Simulate keyboard input for extra actions."""
        import time
        import pyautogui
        
        print(f"Waiting for app to open before executing: {action}...")
        time.sleep(2) # Wait for app to open
        
        if action.startswith("type "):
            text_to_type = action[5:]
            print(f"Typing: {text_to_type}")
            pyautogui.write(text_to_type, interval=0.1)
        elif action.startswith("write "):
            text_to_type = action[6:]
            print(f"Typing: {text_to_type}")
            pyautogui.write(text_to_type, interval=0.1)
        elif action.startswith("create file"):
            # format: "create file named [filename]" or "create file [filename]"
            filename = "untitled.txt"
            if "named " in action:
                filename = action.split("named ")[1].strip()
            elif " " in action:
                 # "create file test.txt" -> "test.txt"
                 parts = action.split("create file")
                 if len(parts) > 1 and parts[1].strip():
                     filename = parts[1].strip()
            
            print(f"Creating file: {filename}")
            # Simulate Ctrl+N or similar if in an app, or just type the filename if a dialog is expected?
            # Usually "create file" implies:
            # 1. User is in File Explorer or Text Editor
            # 2. We trigger "New File" shortcut (Ctrl+N or Ctrl+Shift+N)
            # 3. Type filename
            # 4. Press Enter
            
            pyautogui.hotkey('ctrl', 'n') # Try generic "New" shortcut
            time.sleep(1)
            pyautogui.write(filename)
            pyautogui.press('enter')
            
        elif action == "press enter":
            pyautogui.press('enter')
        else:
            print(f"Unknown extra action: {action}")


    def _web_search(self, query):
        print(f"Searching for {query}...")
        try:
            subprocess.Popen(["xdg-open", f"https://www.google.com/search?q={query}"])
        except Exception as e:
            print(f"Failed to search: {e}")

    def _open_website(self, url):
        if not url.startswith("http"):
            url = "https://" + url
        print(f"Opening website: {url}...")
        try:
            subprocess.Popen(["xdg-open", url])
        except Exception as e:
            print(f"Failed to open website: {e}")

    def _close_app(self, app_name):
        print(f"Closing {app_name}...")
        # 1. Try to kill by name (pkill)
        try:
            # Simple pkill. Dangerous if app_name is generic, but ok for prototype.
            subprocess.run(["pkill", "-f", app_name])
            print(f"Sent kill signal to {app_name}")
        except Exception as e:
            print(f"Failed to close app: {e}")

    def _system_control(self, action):
        print(f"System control: {action}")
        if action == "shutdown":
            print("SIMULATING SHUTDOWN")
        elif action == "restart":
             print("SIMULATING RESTART")
