
import socket
import json
import threading

from hero import Hero
from server_battle import ServerBattle


HOST = "0.0.0.0"
PORT = 5555


class GameService:

    __current_match_point = 1

    def __init__(self):

        self.queue = []
        self.queue_lock = threading.Lock()

        self.running = True

    @classmethod
    def __get_next_match_point(cls):

        point = cls.__current_match_point
        cls.__current_match_point += 1

        return point

    @staticmethod
    def __validate_hero(hero):

        if hero is None:
            raise ValueError("Hero is missing")

        if not isinstance(hero.name, str) or not hero.name.strip():
            raise ValueError("Invalid hero name")

        if not isinstance(hero.attack, (int, float)):
            raise ValueError("Invalid hero attack")

        if hero.attack <= 0:
            raise ValueError("Attack must be positive")

        if not isinstance(hero.health, (int, float)):
            raise ValueError("Invalid hero health")

        if hero.health <= 0:
            raise ValueError("Health must be positive")

        if not isinstance(hero.dodge, (int, float)):
            raise ValueError("Invalid hero dodge")

        if not 0 <= hero.dodge <= 100:
            raise ValueError("Dodge must be between 0 and 100")

    @staticmethod
    def __receive_line(conn):

        data = bytearray()

        while True:

            chunk = conn.recv(1)

            if not chunk:
                raise ConnectionError("Client disconnected")

            if chunk == b"\n":
                break

            data.extend(chunk)

            if len(data) > 100:
                raise ValueError("Message too large")

        return data.decode("utf-8").strip()

    @staticmethod
    def __send_error(conn, message):

        response = {
            "type": "ERROR",
            "error": message
        }

        try:
            conn.sendall(
                (json.dumps(response) + "\n").encode("utf-8")
            )
        except OSError:
            pass

    def __remove_from_queue(self, conn):

        with self.queue_lock:

            self.queue = [
                player for player in self.queue
                if player["connection"] is not conn
            ]

    @staticmethod
    def __close_connection(conn):

        try:
            conn.shutdown(socket.SHUT_RDWR)
        except OSError:
            pass

        try:
            conn.close()
        except OSError:
            pass

    def gamer_service(self, conn, addr):

        print(f"[LOBBY] New connection: {addr}")

        player = None
        player1 = None
        player2 = None

        try:

            conn.settimeout(120)

            received_data = self.__receive_line(conn)

            try:
                hero_data = json.loads(received_data)
            except json.JSONDecodeError as error:
                raise ValueError("Invalid JSON") from error

            if not isinstance(hero_data, dict):
                raise ValueError("Hero data must be a JSON object")

            hero = Hero.from_json(received_data)

            self.__validate_hero(hero)

            print(
                f"[LOBBY] Registered player: {hero.name}, "
                f"attack: {hero.attack}"
            )

            player = {
                "connection": conn,
                "hero": hero,
                "buffer": bytearray()
            }

            with self.queue_lock:

                self.queue.append(player)

                print(
                    f"[LOBBY] Players in queue: "
                    f"{len(self.queue)}"
                )

                if len(self.queue) >= 2:

                    player1 = self.queue.pop(0)
                    player2 = self.queue.pop(0)

                    match_point = self.__get_next_match_point()

            if player1 is not None and player2 is not None:

                print(
                    f"[LOBBY] Match {match_point}: "
                    f"{player1['hero'].name} vs "
                    f"{player2['hero'].name}"
                )

                try:

                    match_message = (
                        json.dumps({
                            "type": "MATCH_FOUND"
                        }) + "\n"
                    ).encode("utf-8")

                    player1["connection"].sendall(match_message)
                    player2["connection"].sendall(match_message)

                    battle = ServerBattle(
                        match_point,
                        player1,
                        player2
                    )

                    battle_thread = threading.Thread(
                        target=battle.run,
                        daemon=True,
                        name=f"Battle-{match_point}"
                    )

                    battle_thread.start()

                    print(
                        f"[LOBBY] Battle {match_point} started"
                    )

                except Exception:

                    self.__close_connection(
                        player1["connection"]
                    )

                    self.__close_connection(
                        player2["connection"]
                    )

                    raise

        except (ValueError, TypeError, KeyError) as error:

            print(
                f"[LOBBY] Invalid player data from "
                f"{addr}: {error}"
            )

            self.__send_error(conn, str(error))

            self.__remove_from_queue(conn)
            self.__close_connection(conn)

        except (ConnectionError, OSError, socket.timeout) as error:

            print(
                f"[LOBBY] Connection error from "
                f"{addr}: {error}"
            )

            self.__remove_from_queue(conn)
            self.__close_connection(conn)

        except Exception as error:

            print(
                f"[LOBBY] Unexpected error from "
                f"{addr}: {error}"
            )

            self.__remove_from_queue(conn)
            self.__close_connection(conn)

    def start_server(self):

        server = socket.socket(
            socket.AF_INET,
            socket.SOCK_STREAM
        )

        server.setsockopt(
            socket.SOL_SOCKET,
            socket.SO_REUSEADDR,
            1
        )

        server.bind((HOST, PORT))
        server.listen()

        print(
            f"[LOBBY] Server running on "
            f"{HOST}:{PORT}"
        )

        try:

            while self.running:

                conn, addr = server.accept()

                client_thread = threading.Thread(
                    target=self.gamer_service,
                    args=(conn, addr),
                    daemon=True,
                    name=f"Client-{addr}"
                )

                client_thread.start()

        except KeyboardInterrupt:

            print("\n[LOBBY] Server shutting down.")

        finally:

            self.running = False
            server.close()


if __name__ == "__main__":

    game_service = GameService()
    game_service.start_server()
