import json

class Hero:

    def __init__(self, name: str, attack: int):

        if not isinstance(name, str) or not name.strip():
            raise ValueError("Hero name cannot be empty")

        if not isinstance(attack, int) or isinstance(attack, bool):
            raise ValueError("Attack must be an integer")

        if not 1 <= attack <= 100:
            raise ValueError("Attack must be between 1 and 100")

        self.name = name.strip()
        self.attack = attack
        self.health = 150
        self.dodge = 100 - self.attack

    def to_json(self):

        hero_dict = self.__dict__

        return json.dumps(hero_dict)

    @staticmethod
    def from_json(text_json):

        data_dict = json.loads(text_json)

        if not isinstance(data_dict, dict):
            raise ValueError("Hero data must be a JSON object")

        required_fields = [
            "name",
            "attack",
            "health",
            "dodge"
        ]

        for field in required_fields:

            if field not in data_dict:
                raise ValueError(f"Missing field: {field}")

        name = data_dict["name"]
        attack = data_dict["attack"]
        health = data_dict["health"]
        dodge = data_dict["dodge"]

        if not isinstance(name, str) or not name.strip():
            raise ValueError("Invalid hero name")

        if not isinstance(attack, int) or isinstance(attack, bool):
            raise ValueError("Attack must be an integer")

        if not 1 <= attack <= 100:
            raise ValueError("Attack must be between 1 and 100")

        if not isinstance(health, int) or isinstance(health, bool):
            raise ValueError("Health must be an integer")

        if health <= 0:
            raise ValueError("Health must be positive")

        if not isinstance(dodge, int) or isinstance(dodge, bool):
            raise ValueError("Dodge must be an integer")

        if not 0 <= dodge <= 100:
            raise ValueError("Dodge must be between 0 and 100")

        new_hero = Hero(
            name=name,
            attack=attack
        )

        new_hero.health = health
        new_hero.dodge = dodge

        return new_hero
