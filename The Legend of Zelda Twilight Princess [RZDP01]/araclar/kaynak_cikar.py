"""Tam RZDP01 özgün CSV çıkarımı; mevcut çeviri hiçbir zaman ezilmez."""
import argparse
import csv
from pathlib import Path
from yama_uret import source_data, bytes_to_disp

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    rows = source_data()
    with args.output.open("x", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=["EN", "TR"], quoting=csv.QUOTE_ALL)
        writer.writeheader()
        for raw in rows:
            text = bytes_to_disp(raw)
            writer.writerow({"EN": text, "TR": text})
    print(len(rows), "benzersiz tam kaynak metin")

if __name__ == "__main__":
    main()
