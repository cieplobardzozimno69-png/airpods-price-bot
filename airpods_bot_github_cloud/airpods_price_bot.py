import json
import os
import re
from datetime import datetime
from pathlib import Path
from urllib.parse import urlparse

import requests
from playwright.sync_api import sync_playwright, TimeoutError as PlaywrightTimeoutError

TARGET_PRICE_PLN = 650.00
PRODUCT_URL = (
    "https://www.mediaexpert.pl/telewizory-i-rtv/sluchawki/wszystkie-sluchawki/"
    "sluchawki-douszne-apple-airpods-5-bialy-etui-ladujace"
)
PRODUCT_KEYWORDS = ["airpods", "5"]
TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN", "").strip()
TELEGRAM_CHAT_ID = os.getenv("TELEGRAM_CHAT_ID", "").strip()
STATE_FILE = Path("price_bot_state.json")


def load_state():
    try:
        return json.loads(STATE_FILE.read_text(encoding="utf-8")) if STATE_FILE.exists() else {}
    except Exception:
        return {}


def save_state(state):
    STATE_FILE.write_text(
        json.dumps(state, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )


def parse_price(text):
    found = []
    patterns = (
        r"(\d[\d\s\u00a0]*[,.]\d{2})\s*zł",
        r"(\d[\d\s\u00a0]*)\s*zł",
        r"(\d[\d\s\u00a0]*[,.]\d{2})\s*PLN",
    )
    for pattern in patterns:
        for match in re.findall(pattern, text, re.I):
            value = match.replace("\u00a0", "").replace(" ", "").replace(",", ".")
            try:
                price = float(value)
                if 100 <= price <= 20000:
                    found.append(price)
            except ValueError:
                pass
    return min(found) if found else None


def extract_price(page):
    for selector in [
        'meta[property="product:price:amount"]',
        'meta[itemprop="price"]',
        '[itemprop="price"]',
    ]:
        try:
            loc = page.locator(selector).first
            if loc.count():
                value = (
                    loc.get_attribute("content")
                    or loc.get_attribute("value")
                    or loc.inner_text(timeout=1500)
                )
                match = re.search(r"\d+(?:[,.]\d{1,2})?", (value or "").replace(",", "."))
                if match:
                    price = float(match.group())
                    if 100 <= price <= 20000:
                        return price
        except Exception:
            pass
    try:
        return parse_price(page.locator("body").inner_text(timeout=5000))
    except Exception:
        return None


def send_telegram(message):
    if not TELEGRAM_BOT_TOKEN or not TELEGRAM_CHAT_ID:
        raise RuntimeError("Brak TELEGRAM_BOT_TOKEN lub TELEGRAM_CHAT_ID w GitHub Secrets.")
    response = requests.post(
        f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/sendMessage",
        json={"chat_id": TELEGRAM_CHAT_ID, "text": message},
        timeout=20,
    )
    response.raise_for_status()
    data = response.json()
    if not data.get("ok"):
        raise RuntimeError(f"Telegram zwrócił błąd: {data}")


def main():
    state = load_state()
    print(f"Start kontroli: {datetime.now().isoformat(timespec='seconds')}")
    print(f"Produkt: {PRODUCT_URL}")
    print(f"Próg alertu: poniżej {TARGET_PRICE_PLN:.2f} zł")

    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(headless=True)
        page = browser.new_page(locale="pl-PL")
        try:
            page.goto(PRODUCT_URL, wait_until="domcontentloaded", timeout=60000)
            page.wait_for_timeout(7000)
            title = page.title()
            print("Tytuł strony:", title)

            if not all(word in title.lower() for word in PRODUCT_KEYWORDS):
                raise RuntimeError(
                    "Tytuł strony nie potwierdza produktu AirPods 5. "
                    "Dla bezpieczeństwa nie wysyłam alertu."
                )

            price = extract_price(page)
            if price is None:
                raise RuntimeError("Nie udało się odczytać ceny. Nie wysyłam alertu.")

            print(f"Odczytana cena: {price:.2f} zł")
        finally:
            browser.close()

    old_price = state.get("last_price")
    was_below = state.get("below_target", False)
    is_below = price < TARGET_PRICE_PLN

    if is_below and (not was_below or old_price is None or price < float(old_price)):
        message = (
            f"AirPods 5 ANC: cena {price:.2f} zł "
            f"(limit poniżej {TARGET_PRICE_PLN:.0f} zł)\n"
            f"{title}\n{PRODUCT_URL}\n"
            "Sprawdź ręcznie model, dostępność i dostawę."
        )
        send_telegram(message)
        print("Powiadomienie wysłane na Telegram.")

    state.update(
        last_price=price,
        below_target=is_below,
        last_checked=datetime.now().isoformat(timespec="seconds"),
    )
    save_state(state)
    print("Kontrola zakończona.")


if __name__ == "__main__":
    main()
