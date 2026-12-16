#!/usr/bin/env python3
"""
McChess Elo rating
Usage:
  python elo.py                          leaderboard
  python elo.py add White Black 1-0      log a game white black result
  python elo.py undo                     remove the last logged game
  python elo.py history                  every game with rating changes
  python elo.py history NAME            one player's games
  python elo.py plot                     plot showing ratings over time


"""

import argparse
import csv
import sys
from datetime import date
from pathlib import Path

# Set up
Start_Elo = 1000
Preseason = 10     # games needed before you appear on the ranked board
K_Preseason = 40        # bigger K while provisional so new ratings settle fast
K_Established = 30        # smaller K once ranked so ratings are steadier
Inactivity = None        # can add a value to make someone becomed unranked if they don't play in X days




HERE = Path(__file__).resolve().parent
PLAYERS_FILE = HERE / "players.csv"
GAMES_FILE = HERE / "games.csv"


# The rating system. Use normal Chess.com Elo
def expected_score(r_self, r_opp):
    """Expected score (win = 1, draw = 0.5) for a player rated r_self vs r_opp."""
    return 1.0 / (1.0 + 10 ** ((r_opp - r_self) / 400.0))


def k_factor(games_played):
    """k dictates how much a result will effect Elo, keep it high bc we won't have that many total games."""
    return K_Preseason if games_played < Preseason else K_Established


def update(r_self, r_opp, score, games_played):
    """New rating after one game."""
    return r_self + k_factor(games_played) * (score - expected_score(r_self, r_opp))


# File handling
RESULT_ALIASES = {
    "1-0": 1.0, "1": 1.0, "w": 1.0, "white": 1.0,
    "0-1": 0.0, "0": 0.0, "b": 0.0, "black": 0.0,
    "1/2": 0.5, "1/2-1/2": 0.5, "0.5": 0.5, ".5": 0.5, "d": 0.5, "draw": 0.5,
}
RESULT_TEXT = {1.0: "1-0", 0.0: "0-1", 0.5: "1/2"}


def parse_result(text):
    key = text.strip().lower()
    if key not in RESULT_ALIASES:
        sys.exit(f"Unknown result '{text}'. Use 1-0, 0-1 or 1/2.")
    return RESULT_ALIASES[key]


def load_players():
    if not PLAYERS_FILE.exists():
        return []
    with open(PLAYERS_FILE, newline="") as f:
        return [row["name"].strip() for row in csv.DictReader(f) if row["name"].strip()]


def load_games():
    if not GAMES_FILE.exists():
        return []
    with open(GAMES_FILE, newline="") as f:
        games = []
        for line_no, row in enumerate(csv.DictReader(f), start=2):
            if not any((v or "").strip() for v in row.values()):
                continue  # skip blank lines
            try:
                games.append({
                    "date": row["date"].strip(),
                    "white": row["white"].strip(),
                    "black": row["black"].strip(),
                    "result": parse_result(row["result"]),
                })
            except (KeyError, AttributeError):
                sys.exit(f"games.csv line {line_no} is malformed: {row}")
        return games


def write_games(games):
    with open(GAMES_FILE, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["date", "white", "black", "result"])
        for g in games:
            w.writerow([g["date"], g["white"], g["black"], RESULT_TEXT[g["result"]]])


# Functions for replaying games and ratings
def replay(players, games):
    """Run every game in order. Returns final state and a per-game log."""
    names = list(players)
    for g in games:  # tolerate names that are only in games.csv
        for n in (g["white"], g["black"]):
            if n not in names:
                names.append(n)

    rating = {n: float(Start_Elo) for n in names}
    played = {n: 0 for n in names}
    record = {n: [0, 0, 0] for n in names}  # wins, draws, losses
    last_played = {n: None for n in names}
    log = []

    for i, g in enumerate(games, start=1):
        w, b, s = g["white"], g["black"], g["result"]
        rw, rb = rating[w], rating[b]
        # Both updates use the pre-game ratings.
        new_w = update(rw, rb, s, played[w])
        new_b = update(rb, rw, 1 - s, played[b])
        log.append({**g, "n": i, "w_before": rw, "w_after": new_w,
                    "b_before": rb, "b_after": new_b})
        rating[w], rating[b] = new_w, new_b
        played[w] += 1
        played[b] += 1
        for n, sc in ((w, s), (b, 1 - s)):
            record[n][0 if sc == 1 else 1 if sc == 0.5 else 2] += 1
            last_played[n] = g["date"]

    return names, rating, played, record, last_played, log


def is_active(last, today):
    if Inactivity is None:
        return True
    if last is None:
        return False
    try:
        return (today - date.fromisoformat(last)).days <= Inactivity
    except ValueError:
        return True  # unparseable date: don't punish


# Commands

def cmd_leaderboard(_args):
    names, rating, played, record, last, _ = replay(load_players(), load_games())
    if not names:
        print("No players yet. Add names to players.csv.")
        return
    today = date.today()
    ranked = [n for n in names
              if played[n] >= Preseason and is_active(last[n], today)]
    unranked = [n for n in names if n not in ranked]
    ranked.sort(key=lambda n: -rating[n])
    unranked.sort(key=lambda n: -rating[n])

    def row(prefix, n, note=""):
        wi, d, l = record[n]
        print(f"{prefix:>4}  {n:<14}{rating[n]:>7.0f}  {played[n]:>5}   "
              f"{wi}-{d}-{l:<6}{note}")

    print(f"{'':>4}  {'Player':<14}{'Rating':>7}  {'Games':>5}   W-D-L")
    print("-" * 52)
    for i, n in enumerate(ranked, start=1):
        row(f"{i}.", n)
    if not ranked:
        print("  (nobody ranked yet)")
    if unranked:
        print(f"\nProvisional / unranked (need {Preseason} games"
              + (f", one in the last {Inactivity} days" if Inactivity else "") + "):")
        for n in unranked:
            if played[n] < Preseason:
                note = f"{Preseason - played[n]} more to go"
            else:
                note = "inactive"
            row("-", n, note)


def cmd_add(args):
    players = load_players()
    for n in (args.white, args.black):
        if players and n not in players:
            sys.exit(f"'{n}' isn't in players.csv. Players: {', '.join(players)}")
    if args.white == args.black:
        sys.exit("A player can't play themselves.")
    result = parse_result(args.result)
    game_date = args.date or date.today().isoformat()
    try:
        date.fromisoformat(game_date)
    except ValueError:
        sys.exit("Dates must look like 2026-12-15.")

    games = load_games()
    games.append({"date": game_date, "white": args.white, "black": args.black,
                  "result": result})
    write_games(games)

    *_, log = replay(players, games)
    g = log[-1]
    print(f"Logged game {g['n']}: {args.white} (W) vs {args.black} (B), "
          f"{RESULT_TEXT[result]}")
    for side in ("w", "b"):
        name = g["white"] if side == "w" else g["black"]
        before, after = g[f"{side}_before"], g[f"{side}_after"]
        print(f"  {name:<14}{before:7.0f} -> {after:7.0f}  ({after - before:+.1f})")
    print()
    cmd_leaderboard(args)


def cmd_undo(_args):
    games = load_games()
    if not games:
        sys.exit("No games to undo.")
    g = games.pop()
    write_games(games)
    print(f"Removed: {g['date']}  {g['white']} vs {g['black']}  "
          f"{RESULT_TEXT[g['result']]}")


def cmd_history(args):
    *_, log = replay(load_players(), load_games())
    if args.player:
        log = [g for g in log if args.player in (g["white"], g["black"])]
    if not log:
        print("No games found.")
        return
    for g in log:
        dw = g["w_after"] - g["w_before"]
        db = g["b_after"] - g["b_before"]
        print(f"#{g['n']:<3} {g['date']}  {g['white']:<12}{dw:+6.1f}  "
              f"{RESULT_TEXT[g['result']]:^5}  {g['black']:<12}{db:+6.1f}")


def cmd_plot(_args):
    try:
        import matplotlib.pyplot as plt
    except ImportError:
        sys.exit("plot needs matplotlib: pip install matplotlib")
    names, *_, log = replay(load_players(), load_games())
    series = {n: [(0, Start_Elo)] for n in names}
    for g in log:
        series[g["white"]].append((g["n"], g["w_after"]))
        series[g["black"]].append((g["n"], g["b_after"]))
    for n, pts in series.items():
        xs, ys = zip(*pts)
        plt.step(xs, ys, where="post", label=n, marker="o", markersize=3)
    plt.axhline(Start_Elo, color="gray", lw=0.8, ls="--")
    plt.xlabel("Game #")
    plt.ylabel("Rating")
    plt.title("Ratings over time")
    plt.legend()
    plt.tight_layout()
    out = HERE / "ratings.png"
    plt.savefig(out, dpi=150)
    print(f"Saved {out}")
    plt.show()


def main():
    p = argparse.ArgumentParser(description="Roommate chess Elo")
    sub = p.add_subparsers(dest="cmd")
    a = sub.add_parser("add", help="log a game")
    a.add_argument("white")
    a.add_argument("black")
    a.add_argument("result", help="1-0, 0-1 or 1/2 (from White's view)")
    a.add_argument("--date", help="YYYY-MM-DD, defaults to today")
    sub.add_parser("undo", help="remove the last game")
    h = sub.add_parser("history", help="game log with rating changes")
    h.add_argument("player", nargs="?")
    sub.add_parser("plot", help="ratings over time")
    args = p.parse_args()

    {"add": cmd_add, "undo": cmd_undo, "history": cmd_history,
     "plot": cmd_plot}.get(args.cmd, cmd_leaderboard)(args)


if __name__ == "__main__":
    main()
