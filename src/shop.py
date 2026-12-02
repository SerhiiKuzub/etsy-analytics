"""Перемикач магазину. SHOP=a (за замовчуванням) це малий магазин зі старими шляхами,
SHOP=b це основний: data/raw/b, secrets/etsy_tokens_b.json, база etsy_b."""
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SHOP = os.getenv("SHOP", "a").lower()
_LEGACY = SHOP == "a"  # малий магазин: шляхи й назви як було раніше
_SUFFIX = "" if _LEGACY else f"_{SHOP.upper()}"

RAW = ROOT / "data" / "raw" / ("" if _LEGACY else SHOP)
TOKEN_FILE = ROOT / "secrets" / ("etsy_tokens.json" if _LEGACY else f"etsy_tokens_{SHOP}.json")
DB_NAME = "etsy_real" if _LEGACY else f"etsy_{SHOP}"


def env(name: str) -> str:
    """Змінна для поточного магазину: ETSY_API_KEY (a) або ETSY_API_KEY_B (b)."""
    return os.environ[f"{name}{_SUFFIX}"]