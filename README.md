# Bomb Party

A terminal-based, multiplayer word game played over a local network. Each turn the server hands a player a short letter sequence, and they have a few seconds to type a real word that contains it. Miss, and you lose a life. The last player standing wins.

Written in Python 3 using only the standard library. There is nothing to install.

## How it works

- **`server.py`** hosts the game. It loads the dictionary, accepts player connections over TCP, runs the turns, and checks each answer.
- **`client.py`** is what each player runs. It connects to the server, prints whatever the server sends, and sends back what the player types.
- **`words.txt`** is the dictionary (~466k English words, one per line). The server uses it both to pick letter sequences and to check answers.

## Requirements

- Python 3.7 or newer
- All players on the same network as the server (or able to reach its IP on port `65432`)

## Getting started

### 1. Start the server

On the machine hosting the game:

```bash
python3 server.py
```

The server prints its local IP address and waits for players. Keep `words.txt` in the same directory as `server.py`.

### 2. Point the clients at the server

In `client.py`, set `HOST` to the IP address the server printed:

```python
HOST = '192.168.3.9'  # Change this to your server's IP address
```

### 3. Connect each player

Each player runs:

```bash
python3 client.py
```

and enters a name when asked.

### 4. Start the game

Once all players have joined, **every** player types `start`. The game begins when all of them are ready.

## Rules

1. Players take turns in the order they joined.
2. On your turn you get a random 2–3 letter sequence, such as `'ing'`.
3. You have **15 seconds** to type a word that:
   - contains the sequence,
   - is at least 3 letters long and contains only letters, and
   - is in `words.txt`.
4. If you give a wrong answer or run out of time, you lose a life. Everyone starts with **3 lives**.
5. At 0 lives you're out. The last player left wins.

When a game ends, any player can type `restart` within 10 seconds to play again, or `quit` to end the session.

## Emoticons

Players can send emoticons to everyone at any time, even during someone else's turn:

| Command | | Command | | Command | | Command | |
|---|---|---|---|---|---|---|---|
| `:smile` | 😊 | `:cool` | 😎 | `:wave` | 👋 | `:rocket` | 🚀 |
| `:laugh` | 😂 | `:heart` | ❤️ | `:fire` | 🔥 | `:pizza` | 🍕 |
| `:cry` | 😢 | `:thumbsup` | 👍 | `:bomb` | 💣 | `:coffee` | ☕ |
| `:angry` | 😠 | `:thumbsdown` | 👎 | `:trophy` | 🏆 | `:rainbow` | 🌈 |
| `:surprised` | 😲 | `:clap` | 👏 | `:star` | ⭐ | `:moon` | 🌙 |

Short custom emoticons such as `:D`, `:P` and `:O` are sent as typed.

## Configuration

You can change these constants at the top of `server.py`:

| Setting | Default | Description |
|---|---|---|
| `HOST` | `0.0.0.0` | Interface to listen on (all interfaces) |
| `PORT` | `65432` | TCP port (must match `PORT` in `client.py`) |
| `MIN_PLAYERS` | `4` | Number of players the server waits for before the game can start |
| `MAX_PLAYERS` | `4` | Connection backlog size |
| `ROUND_TIME` | `15` | Seconds allowed per turn |
| `LIVES_PER_PLAYER` | `3` | Starting lives |

> **Note:** The server waits for exactly `MIN_PLAYERS` connections before the game can start. To play with fewer people, for example two, set `MIN_PLAYERS = 2`.

## Known limitations

- Words can be reused. The server does not track words that have already been played.
- Answers are checked by scanning the whole word list each turn, so checking can be slow on low-powered machines.
- `restart` and `quit` at the end of a game may not always register, because each player's input listener thread is still reading from the same socket.
- The server prints `[DEBUG]` logging to its console.

## Project structure

```
.
├── server.py   # Game server: connections, turns, scoring
├── client.py   # Player client: connects and relays input/output
└── words.txt   # Dictionary used for sequences and validation
```
