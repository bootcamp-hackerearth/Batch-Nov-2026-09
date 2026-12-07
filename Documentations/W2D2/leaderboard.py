"""Leaderboard using collections.namedtuple and sorted()."""

from collections import namedtuple

Player = namedtuple("Player", ["name", "score", "level"])


def build_leaderboard(players: list[Player]) -> list[Player]:
    """Return players sorted by score (descending), then level (descending), then name."""
    return sorted(players, key=lambda p: (-p.score, -p.level, p.name))


def main() -> None:
    """Create sample players and display the ranked leaderboard."""
    players = [
        Player("Alice", 1250, 12),
        Player("Bob", 1500, 14),
        Player("Charlie", 1500, 15),
        Player("Diana", 980, 10),
        Player("Eve", 1250, 12),
    ]

    ranked = build_leaderboard(players)
    print("=== Leaderboard ===")
    for rank, player in enumerate(ranked, start=1):
        print(f"  #{rank} {player.name:<10} Score: {player.score:<5} Level: {player.level}")


if __name__ == "__main__":
    main()
