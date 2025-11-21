import socket
import threading
import time

# Client configuration
HOST = '192.168.3.9'  # Change this to your server's IP address
PORT = 65432

# Emoticon help
EMOTICON_HELP = """
🎭 Available Emoticons:
:smile 😊 :laugh 😂 :cry 😢 :angry 😠 :surprised 😲
:cool 😎 :heart ❤️ :thumbsup 👍 :thumbsdown 👎 :clap 👏
:wave 👋 :fire 🔥 :bomb 💣 :trophy 🏆 :star ⭐
:rocket 🚀 :pizza 🍕 :coffee ☕ :rainbow 🌈 :moon 🌙

You can also use custom emoticons like :D, :P, :O
"""

def listen(sock):
    """Listen for messages from server in a separate thread"""
    while True:
        try:
            data = sock.recv(1024)
            if not data:
                break
            message = data.decode()
            print(message)
        except:
            break

def main():
    """Main client function"""
    try:
        # Connect to server
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.connect((HOST, PORT))
        print("Connected to server!")
        print(EMOTICON_HELP)
        print("Type emoticons like :smile, :laugh, :heart anytime!")
        print("-" * 50)
        
        # Start listening thread
        listen_thread = threading.Thread(target=listen, args=(sock,), daemon=True)
        listen_thread.start()
        
        # Handle user input
        while True:
            try:
                user_input = input()
                if user_input.lower() == 'quit':
                    break
                sock.sendall(user_input.encode())
            except EOFError:
                # Handle terminal switching
                time.sleep(0.5)
                try:
                    sock.sendall(b"ping")
                except:
                    break
            except KeyboardInterrupt:
                break
                
    except Exception as e:
        print(f"Error: {e}")
    finally:
        try:
            sock.close()
        except:
            pass

if __name__ == "__main__":
    main()