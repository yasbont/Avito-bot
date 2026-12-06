import json, os, sys
import requests
from bs4 import BeautifulSoup

URL = os.environ["AVITO_URL"]
TOKEN = os.environ["TG_TOKEN"]
CHAT = os.environ["TG_CHAT"]
SEEN_FILE = "seen.json"

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Linux; Android 13; Pixel 7) AppleWebKit/537.36 "
                  "(KHTML, like Gecko) Chrome/124.0 Mobile Safari/537.36",
    "Accept-Language": "ru-RU,ru;q=0.9",
}

r = requests.get(URL, headers=HEADERS, timeout=30)
if r.status_code != 200:
    print("Авито не пустил, код:", r.status_code)
    sys.exit(1)

soup = BeautifulSoup(r.text, "html.parser")
items = []
for it in soup.select('[data-marker="item"]'):
    item_id = it.get("data-item-id")
    a = it.select_one('a[data-marker="item-title"]')
    if not item_id or not a:
        continue
    price = it.select_one('[data-marker="item-price"]')
    href = a.get("href", "")
    if href.startswith("/"):
        href = "https://www.avito.ru" + href
    items.append({
        "id": item_id,
        "title": a.get("title") or a.get_text(strip=True),
        "price": price.get_text(strip=True) if price else "",
        "link": href,
    })

print("Найдено объявлений:", len(items))
if not items:
    print("Пусто: возможно, капча или изменилась вёрстка")
    sys.exit(1)

first_run = not os.path.exists(SEEN_FILE)
seen = set(json.load(open(SEEN_FILE))) if not first_run else set()

new = [i for i in items if i["id"] not in seen]
if not first_run:
    for i in reversed(new[:10]):
        text = f'{i["title"]}\n{i["price"]}\n{i["link"]}'
        requests.post(
            f"https://api.telegram.org/bot{TOKEN}/sendMessage",
            data={"chat_id": CHAT, "text": text},
            timeout=30,
        )
    print("Отправлено новых:", len(new[:10]))
else:
    print("Первый запуск: просто запоминаю текущие объявления")

seen |= {i["id"] for i in items}
json.dump(sorted(seen)[-3000:], open(SEEN_FILE, "w"))
