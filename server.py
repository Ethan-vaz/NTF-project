import socket
import threading
import time
import os
import random
import select
import queue

# Game configuration
HOST = '0.0.0.0'
PORT = 65432
MAX_PLAYERS = 4
MIN_PLAYERS = 4
ROUND_TIME = 15
LIVES_PER_PLAYER = 3

# Emoticon dictionary
EMOTICONS = {
    ':smile': '😊',
    ':laugh': '😂',
    ':cry': '😢',
    ':angry': '😠',
    ':surprised': '😲',
    ':cool': '😎',
    ':heart': '❤️',
    ':thumbsup': '👍',
    ':thumbsdown': '👎',
    ':clap': '👏',
    ':wave': '👋',
    ':fire': '🔥',
    ':bomb': '💣',
    ':trophy': '🏆',
    ':star': '⭐',
    ':rocket': '🚀',
    ':pizza': '🍕',
    ':coffee': '☕',
    ':rainbow': '🌈',
    ':moon': '🌙'
}

def load_words():
    """Load words from words.txt file"""
    try:
        # Get the directory where this script is located
        script_dir = os.path.dirname(os.path.abspath(__file__))
        words_file = os.path.join(script_dir, 'words.txt')
        
        with open(words_file, 'r') as f:
            words = [word.strip().lower() for word in f.readlines() if word.strip()]
        print(f"Loaded {len(words)} words from {words_file}")
        return words
    except FileNotFoundError:
        print(f"Error: words.txt not found in {script_dir}")
        print("Please ensure words.txt is in the same directory as server.py")
        return []
    except Exception as e:
        print(f"Error loading words: {e}")
        return []

def get_random_sequence(words):
    """Generate a random 2-3 letter sequence using only letters"""
    if not words:
        return "abc"  # Fallback
    
    # Filter words that are at least 3 characters long and contain only letters
    valid_words = []
    for w in words:
        if len(w) >= 3 and w.isalpha():  # Only letters, no special characters
            valid_words.append(w)
    
    if not valid_words:
        return "abc"  # Fallback
    
    word = random.choice(valid_words)
    if len(word) < 3:
        return word
    
    # Generate sequence from middle of word (only letters)
    start = random.randint(0, len(word) - 3)
    sequence_length = random.randint(2, 3)
    sequence = word[start:start + sequence_length]
    
    # Ensure sequence contains only letters
    if not sequence.isalpha():
        # If somehow we got special characters, generate a simple fallback
        sequence = "abc"[:sequence_length]
    
    return sequence

class Player:
    def __init__(self, conn, addr):
        self.conn = conn
        self.addr = addr
        self.name = ""
        self.active = True
        self.lives = LIVES_PER_PLAYER
        self.disconnected = False
        self.ready = False  # Track if player is ready to start
        self.input_queue = queue.Queue()  # Queue for game input
        self.emoticon_queue = queue.Queue()  # Queue for emoticon input

def broadcast(players, msg):
    """Send message to all active players"""
    for player in players:
        if player.active and not player.disconnected:
            try:
                player.conn.sendall(msg.encode())
            except:
                player.disconnected = True

def send_to_player(player, msg):
    """Send message to a specific player"""
    if not player.disconnected:
        try:
            player.conn.sendall(msg.encode())
        except:
            player.disconnected = True

def handle_emoticon_command(command, sender_name):
    """Handle emoticon commands and return formatted message"""
    if command in EMOTICONS:
        return f"{sender_name} {EMOTICONS[command]}"
    else:
        # Check if it's a custom emoticon (e.g., :D, :P, etc.)
        if command.startswith(':') and len(command) <= 3:
            return f"{sender_name} {command}"
        return None

def input_listener(player, players, lock):
    """Dedicated thread for listening to all input from a specific player"""
    while not player.disconnected:
        try:
            # Use select to check for input without blocking
            ready_to_read, _, _ = select.select([player.conn], [], [], 0.1)
            if ready_to_read:
                data = player.conn.recv(1024)
                if data:
                    msg = data.decode().strip()
                    print(f"[DEBUG] {player.name} sent: '{msg}'")
                    
                    # Categorize input
                    if msg.startswith(':'):
                        # Emoticon - put in emoticon queue
                        emoticon_msg = handle_emoticon_command(msg, player.name)
                        if emoticon_msg:
                            print(f"[DEBUG] {player.name} sent emoticon: {emoticon_msg}")
                            broadcast(players, emoticon_msg)
                    elif msg.lower() == "start":
                        # Start command - put in input queue for main thread
                        player.input_queue.put(msg)
                    else:
                        # Game input (word) - put in input queue for main thread
                        player.input_queue.put(msg)
                        
        except Exception as e:
            print(f"[DEBUG] Input listener error for {player.name}: {e}")
            break
    print(f"[DEBUG] Input listener stopped for {player.name}")

def handle_player(player, players, lock, game_started, start_event):
    """Handle individual player connection"""
    try:
        # Get player name
        send_to_player(player, "Enter your name: ")
        data = player.conn.recv(1024)
        if data:
            player.name = data.decode().strip()
            print(f"Player {player.name} connected from {player.addr}")
            
            # Start input listener thread for this player
            input_thread = threading.Thread(target=input_listener, args=(player, players, lock))
            input_thread.daemon = True
            input_thread.start()
            
            # Wait for game to start
            while not game_started[0]:
                try:
                    # Check input queue for start command
                    try:
                        msg = player.input_queue.get_nowait()
                        if msg.lower() == "start":
                            with lock:
                                player.ready = True
                                ready_count = sum(1 for p in players if p.ready)
                                print(f"[DEBUG] {player.name} is ready! ({ready_count}/{len(players)} ready)")
                                print(f"[DEBUG] Players ready: {[p.name for p in players if p.ready]}")
                                if ready_count >= len(players):
                                    print(f"[DEBUG] All players ready! Setting start event...")
                                    start_event.set()  # Signal all players to start
                                    break
                                else:
                                    print(f"[DEBUG] Waiting for {len(players) - ready_count} more players...")
                                    broadcast(players, f"🎯 {player.name} is ready! ({ready_count}/{len(players)} ready)")
                                    break
                    except queue.Empty:
                        pass
                    
                    time.sleep(0.1)
                except Exception as e:
                    print(f"[DEBUG] Error in handle_player for {player.name}: {e}")
                    player.disconnected = True
                    break
            
            # Wait for game to end (input listener continues in separate thread)
            while game_started[0] and not player.disconnected:
                time.sleep(0.1)
                    
    except Exception as e:
        print(f"Error handling player {player.addr}: {e}")
        player.disconnected = True

def main():
    """Main game function"""
    # Load words
    words = load_words()
    if not words:
        print("Failed to load words. Exiting.")
        return
    
    # Create server socket
    server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    server.bind((HOST, PORT))
    server.listen(MAX_PLAYERS)
    
    local_ip = socket.gethostbyname(socket.gethostname())
    print(f"Server started on {HOST}:{PORT}")
    print(f"Local IP: {local_ip}")
    print(f"Waiting for {MIN_PLAYERS} players to join...")
    print("Players can use emoticons like :smile, :laugh, :cry, :heart, :fire, :bomb")
    
    players = []
    game_started = [False]
    lock = threading.Lock()
    start_event = threading.Event()  # Event to coordinate game start
    
    try:
        # Accept players
        for i in range(MIN_PLAYERS):
            conn, addr = server.accept()
            player = Player(conn, addr)
            players.append(player)
            
            # Start player handler thread
            thread = threading.Thread(target=handle_player, args=(player, players, lock, game_started, start_event))
            thread.daemon = True
            thread.start()
            
            print(f"Player {i+1} connected from {addr}")
            broadcast(players, f"Player {i+1} joined! ({len(players)}/{MIN_PLAYERS})")
        
        # Wait for all players to be ready
        print("All players connected! Waiting for all players to type 'start'...")
        broadcast(players, f"All players connected! Type 'start' to begin the game!")
        broadcast(players, "You can also use emoticons between turns: :smile, :laugh, :cry, :heart, :fire, :bomb")
        
        # Wait for start event (all players ready)
        print("[DEBUG] Waiting for start event...")
        start_event.wait()
        print("[DEBUG] Start event received! Starting game...")
        game_started[0] = True
        print("Game started!")
        broadcast(players, "\n" + "="*50)
        broadcast(players, "🎮 GAME STARTED! 🎮")
        broadcast(players, "="*50)
        broadcast(players, "💡 Tip: You can use emoticons anytime during the game! Try :smile, :heart, :fire, etc.")
        
        # Main game loop
        round_num = 1
        while True:
            active_players = [p for p in players if p.active and not p.disconnected]
            if len(active_players) <= 1:
                break
            
            print(f"\n--- Round {round_num} ---")
            broadcast(players, f"\n--- Round {round_num} ---")
            
            for player in active_players:
                if not player.active or player.disconnected:
                    continue
                
                if len([p for p in players if p.active and not p.disconnected]) <= 1:
                    break
                
                # Generate sequence
                sequence = get_random_sequence(words)
                print(f"Sequence for {player.name}: {sequence}")
                
                # Send turn message
                turn_msg = f"\n🎯 {player.name}'s turn! 🎯"
                turn_msg += f"\nCreate a word containing: '{sequence}'"
                turn_msg += f"\nTime limit: {ROUND_TIME} seconds"
                turn_msg += f"\nLives: {player.lives}"
                turn_msg += f"\nType your word now: "
                
                broadcast(players, turn_msg)
                
                # Wait for player input
                start_time = time.time()
                word = ""
                
                # Wait for input from the current player
                timeout_reached = False
                while time.time() - start_time < ROUND_TIME and not timeout_reached:
                    try:
                        # Check input queue for this player
                        try:
                            word = player.input_queue.get_nowait()
                            print(f"[SERVER DEBUG] Received from {player.name}: '{word}'")
                            break
                        except queue.Empty:
                            # No input yet, check if time is up
                            if time.time() - start_time >= ROUND_TIME:
                                timeout_reached = True
                                word = ""
                                break
                            time.sleep(0.1)
                    except Exception as e:
                        print(f"[SERVER DEBUG] Error receiving from {player.name}: {e}")
                        word = ""
                        break
                
                if timeout_reached:
                    print(f"[SERVER DEBUG] {player.name} timed out")
                    word = ""
                
                # Process the word
                if word and sequence.lower() in word.lower():
                    # Check if word is valid (only letters, at least 3 chars)
                    if word.isalpha() and len(word) >= 3:
                        if word.lower() in [w.lower() for w in words]:
                            broadcast(players, f"✅ {player.name} used '{word}' - Correct!")
                            print(f"[SERVER DEBUG] {player.name} used correct word: {word}")
                        else:
                            broadcast(players, f"❌ {player.name} used '{word}' - Not in dictionary!")
                            player.lives -= 1
                            print(f"[SERVER DEBUG] {player.name} used invalid word: {word}, lives: {player.lives}")
                    else:
                        broadcast(players, f"❌ {player.name} used '{word}' - Word must be at least 3 letters and contain only letters!")
                        player.lives -= 1
                        print(f"[SERVER DEBUG] {player.name} used invalid word format: {word}, lives: {player.lives}")
                else:
                    if not word:
                        broadcast(players, f"⏰ {player.name} ran out of time!")
                        print(f"[SERVER DEBUG] {player.name} timed out")
                    else:
                        broadcast(players, f"❌ {player.name} used '{word}' - Doesn't contain '{sequence}'!")
                        print(f"[SERVER DEBUG] {player.name} used word without sequence: {word}")
                    player.lives -= 1
                
                # Check if player is eliminated
                if player.lives <= 0:
                    player.active = False
                    broadcast(players, f"💀 {player.name} is eliminated!")
                    print(f"[SERVER DEBUG] {player.name} eliminated")
                else:
                    broadcast(players, f"💚 {player.name} has {player.lives} lives remaining")
                
                # Small delay between turns
                time.sleep(1)
            
            round_num += 1
        
        # Game over
        winner = None
        for player in players:
            if player.active and not player.disconnected:
                winner = player
                break
        
        if winner:
            broadcast(players, f"\n🏆 {winner.name} wins! 🏆")
            print(f"Game over! {winner.name} wins!")
        else:
            broadcast(players, "\n😵 All players eliminated!")
            print("Game over! All players eliminated!")
        
        # Ask for restart
        broadcast(players, "\nType 'quit' to exit or 'restart' to play again")
        
        # Wait for restart command
        restart_wait = 10  # Wait 10 seconds for restart command
        start_time = time.time()
        while time.time() - start_time < restart_wait:
            for player in players:
                if not player.disconnected:
                    try:
                        ready_to_read, _, _ = select.select([player.conn], [], [], 0.1)
                        if ready_to_read:
                            data = player.conn.recv(1024)
                            if data:
                                msg = data.decode().strip().lower()
                                if msg == "restart":
                                    broadcast(players, "🔄 Restarting game...")
                                    print("Restart requested")
                                    return main()  # Restart the game
                                elif msg == "quit":
                                    broadcast(players, "👋 Thanks for playing!")
                                    print("Quit requested")
                                    return
                    except:
                        pass
            time.sleep(0.1)
        
        broadcast(players, "👋 Game session ended. Thanks for playing!")
        print("Game session ended")
        
    except KeyboardInterrupt:
        print("\nServer interrupted by user")
        broadcast(players, "🛑 Server shutting down...")
    except Exception as e:
        print(f"Server error: {e}")
        import traceback
        traceback.print_exc()
        broadcast(players, "💥 Server error occurred!")
    finally:
        # Clean up
        for player in players:
            try:
                player.conn.close()
            except:
                pass
        server.close()
        print("Server stopped")

if __name__ == "__main__":
    main()