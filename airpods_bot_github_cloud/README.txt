AIRPODS PRICE BOT - GITHUB ACTIONS

Ten pakiet uruchamia monitor cen w chmurze GitHub Actions.
Komputer nie musi być włączony.

Ustawienia:
- Produkt: Apple AirPods 5 ANC w Media Expert
- Alert: cena poniżej 650 zł
- Harmonogram: co 15 minut (GitHub może czasem uruchomić zadanie z opóźnieniem)
- Powiadomienia: Telegram

WAŻNE:
1. Nie wpisuj tokena Telegrama do plików ani kodu.
2. Dodaj go w GitHub jako Secret o nazwie TELEGRAM_BOT_TOKEN.
3. Chat ID dodaj jako Secret o nazwie TELEGRAM_CHAT_ID.
4. Najlepiej utworzyć PUBLICZNE repozytorium, aby korzystać z darmowych minut GitHub Actions.
   Kod nie zawiera tokena ani chat ID. Sekrety pozostają ukryte.
5. Odczyt ceny ze strony może czasem się nie udać lub wymagać ręcznej weryfikacji.
6. Harmonogram GitHub Actions nie gwarantuje uruchomienia dokładnie co do minuty.

Pliki:
- airpods_price_bot.py: program
- requirements.txt: biblioteki
- .github/workflows/monitor.yml: harmonogram GitHub Actions
