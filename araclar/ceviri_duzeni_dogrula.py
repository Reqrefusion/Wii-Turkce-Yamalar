#!/usr/bin/env python3
"""Kanonik çeviri girdilerinin yapay numaralı parçalara bölünmediğini denetle."""
from pathlib import Path
import argparse
import re

ROOT = Path(__file__).resolve().parents[1]
GAME = re.compile(r"\[[A-Z0-9]{6}\]$")
SHARD = re.compile(r"(?:metin|review|script|caption|ana|ek|world|menu_text|menu_extra_text|skill|texttable|text|story|extra|demo|frontend|global|ingame)_\d{2,}\.(?:csv|tsv)$", re.I)


def check(root: Path):
    found = []
    games = 0
    for project in sorted(root.iterdir()):
        directory = project / "ceviri"
        if not GAME.search(project.name) or not directory.is_dir():
            continue
        games += 1
        for table in sorted(directory.rglob("*")):
            if table.is_file() and SHARD.fullmatch(table.name):
                found.append(table.relative_to(root))
    return games, found


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=ROOT)
    args = parser.parse_args()
    games, found = check(args.root)
    for file in found:
        print("Yapay çeviri parçası:", file.as_posix())
    print(f"Çeviri düzeni: {games} oyun, {len(found)} yapay parça; HATA {len(found)}")
    return 1 if found else 0


if __name__ == "__main__":
    raise SystemExit(main())
