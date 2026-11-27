import socket
import json

from hero import Hero


LOBBY_HOST = "127.0.0.1"
LOBBY_PORT = 5555

SOCKET_TIMEOUT = 120


def create_hero():
    print("=== WELCOME ===")

    name = input("Enter your Hero name: ").strip()

    while not name:
        print("Name cannot be empty!")
        name = input("Enter your Hero name: ").strip()

    while True:
        try:
            attack = int(input("Enter attack value (1-100): "))

            if not 1 <= attack <= 100:
                print("Attack must be between 1 and 100!")
                continue

            return Hero(name=name, attack=attack)

        except ValueError as error:
            print(f"Invalid attack: {error}")


def send_message(connection, message):
    clean_message = message.replace("\r", "").replace("\n", "")
    connection.write(clean_message + "\n")
    connection.flush()


def receive_message(connection):
    message = connection.readline()

    if not message:
        raise ConnectionError("Server disconnected")

    return message.rstrip("\r\n")


def run_client():
    client_sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    connection = None

    try:
        my_hero = create_hero()
        hero_json = my_hero.to_json()

        print("\nConnecting to Lobby...")
        client_sock.connect((LOBBY_HOST, LOBBY_PORT))
        client_sock.settimeout(SOCKET_TIMEOUT)

        connection = client_sock.makefile("rw", encoding="utf-8")

        send_message(connection, hero_json)
        print("\nCharacter sent!")
        print("Waiting for an opponent...")

        match_data = None
        while True:
            response = receive_message(connection)

            if not response.strip():
                continue

            try:
                parsed = json.loads(response)
                if isinstance(parsed, dict):
                    match_data = parsed
                    break
                else:
                    print(f"[LOBBY] {response}")
            except json.JSONDecodeError:
                print(f"[LOBBY] {response}")

        if match_data.get("type") == "ERROR":
            print(
                "[CLIENT] Matchmaking error:",
                match_data.get("error", "Unknown error")
            )
            return

        if match_data.get("type") != "MATCH_FOUND":
            print("[CLIENT] Unexpected response:", match_data)
            return

        print("\n[MATCHMAKER] Opponent found!")
        print("[BATTLE] Waiting for the match to start...")

        while True:
            server_msg = receive_message(connection)

            if server_msg == "CHOOSE_MOVE":
                print("\n=== YOUR TURN ===")

                while True:
                    move = input("Your move (attack / dodge): ").strip().lower()

                    if move in ("attack", "dodge"):
                        break

                    print("Invalid move! Choose attack or dodge.")

                send_message(connection, move)
                print(f"[CLIENT] Move submitted: {move}")
                print("[CLIENT] Waiting for opponent...")

            elif server_msg == "=== GAME OVER ===":
                print("\n=== GAME OVER ===")
                winner = receive_message(connection)
                print(winner)
                break

            else:
                print(server_msg)

        print("\nThank you for playing!")

    except socket.timeout:
        print("\n[CLIENT] Connection timeout. Server did not respond in time.")

    except KeyboardInterrupt:
        print("\n[CLIENT] Game interrupted by user.")

    except (ConnectionError, OSError) as error:
        print(f"\n[CLIENT] Connection error: {error}")

    except (ValueError, TypeError) as error:
        print(f"\n[CLIENT] Data error: {error}")

    finally:
        if connection is not None:
            try:
                connection.close()
            except OSError:
                pass

        try:
            client_sock.close()
        except OSError:
            pass

        print("[CLIENT] Connection closed.")


if __name__ == "__main__":
    run_client()
