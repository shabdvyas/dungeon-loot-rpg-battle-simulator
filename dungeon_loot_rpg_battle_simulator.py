"""Dungeon Loot RPG Battle Simulator - turn-based battles, loot, levelling.

A hero descends dungeon floors, fights monsters with attacks/spells/potions,
collects procedurally generated loot, equips upgrades and levels up.
Seeded non-interactive demo. Standard library only.
"""
import random
from dataclasses import dataclass, field

RARITIES = [("Common", 1.0, 0.55), ("Uncommon", 1.3, 0.25), ("Rare", 1.7, 0.12),
            ("Epic", 2.3, 0.06), ("Legendary", 3.2, 0.02)]
WEAPON_BASES = ["Sword", "Axe", "Dagger", "Mace", "Bow", "Staff", "Spear", "Katana"]
ARMOR_BASES = ["Shield", "Helm", "Chestplate", "Boots", "Gauntlets", "Cloak"]
PREFIXES = ["Flaming", "Frozen", "Shadow", "Golden", "Storm", "Ancient", "Venom", "Crystal"]
MONSTERS = [("Goblin", 30, 6, 20), ("Skeleton", 38, 8, 26), ("Orc", 55, 11, 38),
            ("Dark Mage", 45, 15, 50), ("Troll", 85, 14, 65), ("Vampire", 70, 17, 85),
            ("Stone Golem", 120, 16, 110), ("Dragon Whelp", 110, 22, 150)]


@dataclass
class Item:
    name: str
    kind: str  # weapon / armor / potion
    power: int
    rarity: str
    value: int

    def __str__(self):
        return f"[{self.rarity}] {self.name} (+{self.power} {self.kind}, {self.value}g)"


@dataclass
class Monster:
    name: str
    hp: int
    max_hp: int
    attack: int
    xp: int
    level: int


@dataclass
class Hero:
    name: str = "Shabd the Brave"
    level: int = 1
    xp: int = 0
    hp: int = 100
    max_hp: int = 100
    mana: int = 40
    max_mana: int = 40
    base_attack: int = 12
    base_defense: int = 3
    gold: int = 50
    weapon: Item = None
    armor: Item = None
    potions: int = 3
    kills: int = 0
    inventory: list = field(default_factory=list)

    @property
    def attack(self):
        return self.base_attack + (self.weapon.power if self.weapon else 0)

    @property
    def defense(self):
        return self.base_defense + (self.armor.power if self.armor else 0)

    @property
    def xp_needed(self):
        return 80 + (self.level - 1) * 60

    def gain_xp(self, amount, log):
        self.xp += amount
        while self.xp >= self.xp_needed:
            self.xp -= self.xp_needed
            self.level += 1
            self.max_hp += 18
            self.max_mana += 8
            self.base_attack += 3
            self.base_defense += 1
            self.hp, self.mana = self.max_hp, self.max_mana
            log.append(f"LEVEL UP! Now level {self.level} (HP {self.max_hp}, ATK {self.attack})")

    def equip(self, item, log):
        slot = "weapon" if item.kind == "weapon" else "armor"
        current = getattr(self, slot)
        if current is None or item.power > current.power:
            if current:
                self.inventory.append(current)
            setattr(self, slot, item)
            log.append(f"Equipped {item}")
        else:
            self.inventory.append(item)
            log.append(f"Stashed {item} (current gear is better)")


class Dungeon:
    def __init__(self, seed=13):
        self.rng = random.Random(seed)
        self.hero = Hero()
        self.floor = 0
        self.log = []

    def roll_rarity(self):
        roll, acc = self.rng.random(), 0.0
        for name, mult, chance in RARITIES:
            acc += chance
            if roll <= acc:
                return name, mult
        return RARITIES[0][0], RARITIES[0][1]

    def generate_loot(self, floor):
        rarity, mult = self.roll_rarity()
        kind = self.rng.choice(["weapon", "armor", "weapon", "armor", "potion"])
        if kind == "potion":
            return Item("Health Potion", "potion", 40, rarity, 25)
        base = self.rng.choice(WEAPON_BASES if kind == "weapon" else ARMOR_BASES)
        name = f"{self.rng.choice(PREFIXES)} {base}" if rarity != "Common" else base
        power = max(1, int((4 + floor * 2 + self.rng.randint(0, 5)) * mult))
        return Item(name, kind, power, rarity, int(power * 12 * mult))

    def spawn_monster(self, floor):
        pool = MONSTERS[:min(len(MONSTERS), 3 + floor)]
        name, hp, atk, xp = self.rng.choice(pool)
        scale = 1 + (floor - 1) * 0.22
        return Monster(name, int(hp * scale), int(hp * scale), int(atk * scale),
                       int(xp * scale), floor)

    def hero_turn(self, monster):
        hero, rng = self.hero, self.rng
        if hero.hp < hero.max_hp * 0.3 and hero.potions > 0:
            hero.potions -= 1
            healed = min(45, hero.max_hp - hero.hp)
            hero.hp += healed
            return f"{hero.name} drinks a potion (+{healed} HP -> {hero.hp})"
        if hero.mana >= 15 and rng.random() < 0.35:
            hero.mana -= 15
            dmg = int(hero.attack * rng.uniform(1.5, 2.1))
            monster.hp -= dmg
            return f"{hero.name} casts Fireball for {dmg} damage! {monster.name} HP {max(monster.hp,0)}"
        crit = rng.random() < 0.15
        dmg = max(1, int(hero.attack * rng.uniform(0.8, 1.25)) * (2 if crit else 1))
        monster.hp -= dmg
        return (f"{hero.name} {'CRITS' if crit else 'hits'} {monster.name} for {dmg}. "
                f"{monster.name} HP {max(monster.hp,0)}")

    def monster_turn(self, monster):
        hero, rng = self.hero, self.rng
        if rng.random() < 0.12:
            return f"{monster.name} swings and misses!"
        dmg = max(1, int(monster.attack * rng.uniform(0.7, 1.2)) - hero.defense)
        hero.hp -= dmg
        return f"{monster.name} hits {hero.name} for {dmg}. Hero HP {max(hero.hp,0)}/{hero.max_hp}"

    def battle(self, monster):
        print(f"\n  A level {monster.level} {monster.name} appears! "
              f"(HP {monster.hp}, ATK {monster.attack})")
        turn = 0
        while monster.hp > 0 and self.hero.hp > 0:
            turn += 1
            print(f"   Turn {turn}: {self.hero_turn(monster)}")
            if monster.hp > 0:
                print(f"           {self.monster_turn(monster)}")
            self.hero.mana = min(self.hero.max_mana, self.hero.mana + 4)
        if self.hero.hp <= 0:
            return False
        self.hero.kills += 1
        gold = self.rng.randint(8, 30) + self.floor * 5
        self.hero.gold += gold
        print(f"  Victory in {turn} turns! +{monster.xp} XP, +{gold} gold")
        self.hero.gain_xp(monster.xp, self.log)
        for line in self.log:
            print("  " + line)
        self.log.clear()
        if self.rng.random() < 0.75:
            loot = self.generate_loot(self.floor)
            print(f"  Loot drop: {loot}")
            if loot.kind == "potion":
                self.hero.potions += 1
            else:
                self.hero.equip(loot, self.log)
                for line in self.log:
                    print("  " + line)
                self.log.clear()
        return True

    def descend(self, floors=6):
        print("=== DUNGEON LOOT RPG BATTLE SIMULATOR ===")
        print(f"{self.hero.name} enters the dungeon (HP {self.hero.hp}, ATK {self.hero.attack})")
        for floor in range(1, floors + 1):
            self.floor = floor
            print(f"\n=== Floor {floor} ===")
            for _ in range(2):
                if not self.battle(self.spawn_monster(floor)):
                    print("\nThe hero has fallen...")
                    return self.summary()
            # rest between floors, sell junk
            sold = sum(i.value for i in self.hero.inventory)
            self.hero.gold += sold
            self.hero.inventory.clear()
            self.hero.hp = min(self.hero.max_hp, self.hero.hp + 35)
            print(f"  Rest: +HP -> {self.hero.hp}/{self.hero.max_hp}, sold loot for {sold}g")
        print("\nThe hero conquers the dungeon!")
        return self.summary()

    def summary(self):
        h = self.hero
        return (f"Level {h.level} | kills {h.kills} | gold {h.gold} | HP {max(h.hp,0)}/{h.max_hp} | "
                f"ATK {h.attack} DEF {h.defense} | potions {h.potions} | "
                f"weapon={h.weapon.name if h.weapon else 'fists'} | "
                f"armor={h.armor.name if h.armor else 'none'}")


def main():
    dungeon = Dungeon(seed=2026)
    print("\nFinal:", dungeon.descend(floors=6))


if __name__ == "__main__":
    main()
