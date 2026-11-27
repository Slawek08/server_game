import random
import socket
import select
import time


class ServerBattle:

    MOVE_TIMEOUT = 60

    def __init__(self, match_point, player1, player2):

        if not isinstance(match_point, int) or match_point <= 0:
            raise ValueError("Invalid match point")

        self.__validate_player(player1, "player1")
        self.__validate_player(player2, "player2")

        if player1["connection"] is player2["connection"]:
            raise ValueError("Players cannot share one connection")

        self.match_point = match_point

        self.player1 = player1
        self.player2 = player2

        self.hero1 = player1["hero"]
        self.hero2 = player2["hero"]

        print(
            f"[BATTLE {self.match_point}] "
            f"{self.hero1.name} vs {self.hero2.name}"
        )

    @staticmethod
    def __validate_player(player, argument_name):

        if not isinstance(player, dict):
            raise TypeError(f"{argument_name} must be a dictionary")

        required_keys = ("connection", "hero", "buffer")

        for key in required_keys:
            if key not in player:
                raise ValueError(
                    f"{argument_name} is missing: {key}"
                )

        if not isinstance(player["connection"], socket.socket):
            raise TypeError(
                f"{argument_name} connection must be a socket"
            )

        if not isinstance(player["buffer"], bytearray):
            raise TypeError(
                f"{argument_name} buffer must be a bytearray"
            )

        hero = player["hero"]

        for attribute in ("name", "attack", "health", "dodge"):
            if not hasattr(hero, attribute):
                raise ValueError(
                    f"{argument_name} hero is missing: {attribute}"
                )

    def send_message(self, player, message):

        data = (message + "\n").encode("utf-8")

        player["connection"].sendall(data)

    @staticmethod
    def extract_line(player):

        buffer = player["buffer"]

        if b"\n" not in buffer:
            return None

        line, _, remaining = buffer.partition(b"\n")

        player["buffer"] = bytearray(remaining)

        return line.decode("utf-8").strip()

    def receive_moves_simultaneously(self):

        players = {
            self.player1["connection"]: self.player1,
            self.player2["connection"]: self.player2
        }

        moves = {}

        names = {
            self.player1["connection"]: "move1",
            self.player2["connection"]: "move2"
        }

        for player in (self.player1, self.player2):
            self.send_message(player, "CHOOSE_MOVE")

        deadline = time.monotonic() + self.MOVE_TIMEOUT

        while len(moves) < 2:

            remaining = deadline - time.monotonic()

            if remaining <= 0:
                raise TimeoutError(
                    "Player move timeout"
                )

            active_sockets = [
                sock for sock in players
                if names[sock] not in moves
            ]

            readable, _, exceptional = select.select(
                active_sockets,
                [],
                active_sockets,
                remaining
            )

            if exceptional:
                raise ConnectionError("Socket error")

            if not readable:
                raise TimeoutError("Player move timeout")

            for sock in readable:

                player = players[sock]

                data = sock.recv(4096)

                if not data:
                    raise ConnectionError(
                        f"{player['hero'].name} disconnected"
                    )

                player["buffer"].extend(data)

                while True:

                    line = self.extract_line(player)

                    if line is None:
                        break

                    move = line.lower()

                    if move not in ("attack", "dodge"):

                        self.send_message(
                            player,
                            "Invalid move! Choose attack or dodge."
                        )

                        self.send_message(
                            player,
                            "CHOOSE_MOVE"
                        )

                        continue

                    key = names[sock]

                    if key not in moves:

                        moves[key] = move

                        print(
                            f"[BATTLE {self.match_point}] "
                            f"{player['hero'].name}: {move}"
                        )

                    break

        return moves["move1"], moves["move2"]

    def execute_round_logic(self, move1, move2):

        h1 = self.hero1
        h2 = self.hero2

        report = "\n--- ROUND RESULTS ---\n"

        report += f"{h1.name}: {move1.upper()} | "
        report += f"{h2.name}: {move2.upper()}\n"

        if move1 == "attack" and move2 == "attack":

            if h1.attack > h2.attack:

                damage = h1.attack - h2.attack
                h2.health -= damage

                report += (
                    f"{h1.name} broke through! "
                    f"{h2.name} takes {damage} DMG.\n"
                )

            elif h2.attack > h1.attack:

                damage = h2.attack - h1.attack
                h1.health -= damage

                report += (
                    f"{h2.name} broke through! "
                    f"{h1.name} takes {damage} DMG.\n"
                )

            else:

                report += "Both attacks clashed! 0 DMG.\n"

        elif move1 == "dodge" and move2 == "dodge":

            h1.health -= 5
            h2.health -= 5

            report += "Both players dodged! -5 HP each.\n"

        elif move1 == "attack" and move2 == "dodge":

            if random.randint(1, 100) <= h2.dodge:

                report += (
                    f"{h2.name} dodged "
                    f"{h1.name}'s attack.\n"
                )

            else:

                h2.health -= h1.attack

                report += (
                    f"{h2.name} failed to dodge! "
                    f"Takes {h1.attack} DMG.\n"
                )

        elif move1 == "dodge" and move2 == "attack":

            if random.randint(1, 100) <= h1.dodge:

                report += (
                    f"{h1.name} dodged "
                    f"{h2.name}'s attack.\n"
                )

            else:

                h1.health -= h2.attack

                report += (
                    f"{h1.name} failed to dodge! "
                    f"Takes {h2.attack} DMG.\n"
                )

        report += (
            f"\n{h1.name} HP: {max(0, h1.health)}"
            f"\n{h2.name} HP: {max(0, h2.health)}\n"
        )

        return report

    def check_game_over(self):

        return (
            self.hero1.health <= 0
            or self.hero2.health <= 0
        )

    def get_winner(self):

        if self.hero1.health <= 0 and self.hero2.health <= 0:
            return "DRAW! Both players lost."

        if self.hero1.health <= 0:
            return f"WINNER: {self.hero2.name}!"

        if self.hero2.health <= 0:
            return f"WINNER: {self.hero1.name}!"

        return "DRAW!"

    def close_connections(self):

        for player in (self.player1, self.player2):

            conn = player["connection"]

            try:
                conn.shutdown(socket.SHUT_RDWR)
            except OSError:
                pass

            try:
                conn.close()
            except OSError:
                pass

    def run(self):

        print(
            f"[BATTLE {self.match_point}] Starting battle."
        )

        try:

            self.send_message(
                self.player1,
                f"=== BATTLE START ===\n"
                f"Opponent: {self.hero2.name}"
            )

            self.send_message(
                self.player2,
                f"=== BATTLE START ===\n"
                f"Opponent: {self.hero1.name}"
            )

            while not self.check_game_over():

                print(
                    f"[BATTLE {self.match_point}] "
                    "Waiting for moves..."
                )

                move1, move2 = (
                    self.receive_moves_simultaneously()
                )

                print(
                    f"[BATTLE {self.match_point}] "
                    f"{move1} vs {move2}"
                )

                report = self.execute_round_logic(
                    move1,
                    move2
                )

                self.send_message(self.player1, report)
                self.send_message(self.player2, report)

            winner = self.get_winner()

            for player in (self.player1, self.player2):

                self.send_message(
                    player,
                    "=== GAME OVER ==="
                )

                self.send_message(player, winner)

            print(
                f"[BATTLE {self.match_point}] "
                f"Finished: {winner}"
            )

        except TimeoutError as error:

            print(
                f"[BATTLE {self.match_point}] "
                f"Timeout: {error}"
            )

            for player in (self.player1, self.player2):

                try:
                    self.send_message(
                        player,
                        "=== GAME OVER ==="
                    )
                    self.send_message(
                        player,
                        "GAME OVER: TIMEOUT"
                    )
                except OSError:
                    pass

        except (ConnectionError, OSError, ValueError) as error:

            print(
                f"[BATTLE {self.match_point}] "
                f"Connection error: {error}"
            )

        except Exception as error:

            print(
                f"[BATTLE {self.match_point}] "
                f"Unexpected error: {error}"
            )

            raise

        finally:

            self.close_connections()

            print(
                f"[BATTLE {self.match_point}] "
                "Connections closed."
            )
