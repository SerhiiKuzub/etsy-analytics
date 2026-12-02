"""Знімок переглядів і вподобань оголошень (поле views в API накопичувальне).

Читає data/raw[/b]/listings/*.json і дописує рядки в snapshots/listing_views.csv.
Спершу має відпрацювати extract_listings, інакше знімок буде зі старих даних.
Запуск: SHOP=b python -m src.extract.snapshot_views
"""
import csv
import json
import sys
from datetime import date

from src.shop import RAW, SHOP

STATES = ("active", "inactive", "sold_out", "expired")


def main() -> None:
    today = date.today()
    out = RAW / "snapshots" / "listing_views.csv"
    out.parent.mkdir(parents=True, exist_ok=True)

    if out.exists() and f"\n{today.isoformat()}," in "\n" + out.read_text(encoding="utf-8"):
        sys.exit(f"Магазин {SHOP.upper()}: знімок за {today} уже є")

    rows = []
    for state in STATES:
        path = RAW / "listings" / f"{state}.json"
        if date.fromtimestamp(path.stat().st_mtime) != today:
            sys.exit(f"{path.name} не оновлювався сьогодні: спершу запусти extract_listings")
        data = json.loads(path.read_text(encoding="utf-8"))
        for it in (data["results"] if isinstance(data, dict) else data):
            rows.append([today.isoformat(), it["listing_id"], state,
                         it.get("views") or 0, it.get("num_favorers") or 0])

    is_new = not out.exists()
    with out.open("a", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        if is_new:
            writer.writerow(["date", "listing_id", "state", "views", "favorers"])
        writer.writerows(rows)
    print(f"Магазин {SHOP.upper()}: додано {len(rows)} рядків за {today}")


if __name__ == "__main__":
    main()