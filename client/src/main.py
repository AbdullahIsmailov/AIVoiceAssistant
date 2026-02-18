import time
from comms import BackendClient
from executor import CommandExecutor
from config import ClientConfig
from voice import VoiceListener


def main():
    print("Starting Personal Voice Assistant Client...")

    client = BackendClient()
    # Pass the backend client into the executor so it can send audit logs.
    executor = CommandExecutor(backend_client=client)

    # 1. Authenticate
    if not client.authenticate():
        print("Backend not available or authentication failed. Retrying in 5 seconds...")
        time.sleep(5)
        if not client.authenticate():
            print("Failed to authenticate. Exiting.")
            return
    
    print(f"Connected to Backend as {ClientConfig.USERNAME}")

    mode = input("Select mode (text/voice) [default: voice]: ").strip().lower()
    if mode == "text":
        print("Type a command (or 'exit'):")
        while True:
            try:
                user_input = input(">> ")
                if user_input.lower() in ["exit", "quit"]:
                    break
                    
                if not user_input.strip():
                    continue
                    
                # Process text via backend
                print("Processing...")
                command_data = client.get_command_for_text(user_input)
                
                if command_data:
                    print(f"Received logic: {command_data}")
                    executor.execute(command_data)
                else:
                    print("Failed to get response from backend.")
                    
            except KeyboardInterrupt:
                break
            except Exception as e:
                print(f"An error occurred: {e}")
    else:
        # Voice Mode
        voice = VoiceListener()
        print("Voice mode active. Press Ctrl+C to exit.")
        
        while True:
            try:
                text = voice.listen()
                if text:
                    print(f"Recognized: {text}")
                    if text.lower() in ["exit", "quit", "stop listening"]:
                        print("Exiting voice mode.")
                        break

                    # Process text via backend
                    command_data = client.get_command_for_text(text)
                    
                    if command_data:
                        print(f"Received logic: {command_data}")
                        executor.execute(command_data)
                    else:
                        print("Failed to get response from backend.")
                        
            except KeyboardInterrupt:
                print("\nStopping...")
                break
            except Exception as e:
                print(f"An error occurred: {e}")

if __name__ == "__main__":
    main()
