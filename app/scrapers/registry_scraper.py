# Placeholder for future scraping tasks (e.g., build region -> restaurant lists).
# Example skeleton:
from typing import Iterable

async def scrape_directory_example(region: str) -> Iterable[dict]:
    # TODO: implement with httpx + selectolax/bs4 or Playwright
    yield {"name": "Demo Restaurant", "address": "123 Road", "region": region}
