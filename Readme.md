# Danny's Crypto Portfolio Toolkit

Ein professionelles Multi-Coin Portfolio Management Tool mit **Telegram Bot Integration** für Echtzeit-Monitoring und Alerts.

## Features

### 📊 Portfolio Tracking
- Multi-Coin Portfolio Management (BTC, ETH, SOL, XRP)
- Echtzeit-Preisabfrage von Kraken
- Gewinn/Verlust-Berechnung
- Portfolio-Allokation
- **Steuer-Countdown** (365-Tage-Regel für steuerfreie Verkäufe)

### 🎯 Kaufsignale
- **RSI Indikator** (Überverkauft/Überkauft)
- **Moving Average 200** (Trend-Analyse)
- **Volume-Analyse** (Handelsaktivität)
- **Fear & Greed Index** (Marktsentiment)
- Automatische Kaufempfehlungen mit Score-System

### 🔄 Rebalancing-Optimierung
- Steuerlich optimierte Rebalancing-Empfehlungen
- Automatische Steuerfreie-Verkauf-Erkennung
- Zwei Strategien: Nachkäufe oder Verkaufen+Kaufen
- Portfolio-Allokation-Tracking

### 📱 Telegram Bot Integration
- **Live Portfolio Updates** via Telegram
- **Kaufsignal Alerts** bei starken Signalen
- **Rebalancing Empfehlungen** direkt im Chat
- Interaktive Bot-Befehle
- Formatierte HTML-Nachrichten mit Emojis

### 🔒 Robustheit
- Umfassendes Error-Handling
- Logging-System
- API-Caching (5 Minuten)
- Validierung aller Eingaben
- Sichere Konfiguration

## Installation

### Voraussetzungen
- Python 3.8+
- pip3
- Internet-Verbindung (für Kraken API & Telegram)
- Telegram Bot Token (von @BotFather)

### Setup

```bash
# 1. Klone oder kopiere das Projekt
cd crypto-toolkit

# 2. Führe Setup-Script aus
bash setup.sh

# 3. Bearbeite Config mit deinen Positionen
nano ~/crypto-toolkit/portfolio_config.json

# 4. Bearbeite .env mit deinen Telegram-Daten
nano ~/crypto-toolkit/.env
```

## Verwendung

### 1. Portfolio Tracker (CLI)

```bash
python3 portfolio_tracker.py
```

Zeigt:
- Aktuelle Portfolio-Werte
- Gewinn/Verlust pro Position
- Portfolio-Allokation
- Steuer-Countdown für jede Position
- 7% Ziel-Tracking

**Beispiel-Output:**
```
🟠 BTC:
   Menge: 0.010600 BTC
   Kaufdatum: 2025-12-30
   Ø Kaufpreis: 94340.00 EUR
   Aktuell: 95000.00 EUR
   Investiert: 1000.00 EUR
   Wert jetzt: 1006.00 EUR
   P&L: +6.00 EUR (+0.6%)
   Portfolio-Anteil: 24.5%
   ⏳ Steuerfrei in: 365 Tagen (2026-12-30)
```

### 2. Buy Signal Analyzer (CLI)

```bash
python3 buy_signal_analyzer.py
```

Zeigt:
- RSI-Wert und Interpretation
- Preis vs. MA200
- Volume-Analyse
- Fear & Greed Index
- Kaufempfehlung mit Score

**Score-System:**
- 🟢 **STRONG BUY**: Score ≥ 5
- 🟢 **BUY**: Score ≥ 3
- 🟡 **HOLD**: Score ≥ 1
- ⚪ **NEUTRAL**: Score 0
- 🔴 **DON'T BUY**: Score ≤ -2

### 3. Rebalancing Analyzer (CLI)

```bash
python3 rebalancing_analyzer.py
```

Zeigt:
- Aktuelle vs. Ziel-Allokation
- Rebalancing-Bedarf
- Zwei Strategien:
  1. **Nur Nachkäufe** (empfohlen, keine Steuern)
  2. **Verkaufen + Kaufen** (nur steuerfreie Coins)

### 4. Telegram Bot

```bash
# Stelle sicher, dass .env konfiguriert ist
python3 telegram_alerts.py
```

**Bot-Befehle im Telegram Chat:**
- `/portfolio` - Portfolio-Übersicht
- `/signals` - Kaufsignale
- `/rebalancing` - Rebalancing-Empfehlungen
- `/help` - Hilfe

**Beispiel Telegram-Nachricht:**
```
📊 PORTFOLIO UPDATE
2025-12-30 13:59

💰 Gesamt:
   Investiert: €3952.00
   Wert jetzt: €4125.50
   P&L: +173.50€ 📈 +4.4%

Positionen:
🟠 BTC: €800.00 📈 +2.1% ✅
🔵 ETH: €900.00 📈 +3.5% ⏳ 364d
🟣 SOL: €1200.00 📈 +5.2% ✅
🔷 XRP: €1225.50 📈 +6.1% ✅

🎯 Noch €280.00 bis zum Ziel
```

## Konfiguration

### portfolio_config.json

```json
{
  "positions": [
    {
      "coin": "BTC",
      "buy_date": "2025-12-30",
      "amount_eur": 1000,
      "amount_coin": 0.0106,
      "buy_price": 94340,
      "exchange": "Kraken"
    }
  ],
  "target_allocation": {
    "BTC": 30,
    "ETH": 25,
    "SOL": 25,
    "XRP": 20
  },
  "telegram": {
    "enabled": true,
    "token": "YOUR_BOT_TOKEN",
    "chat_id": "YOUR_CHAT_ID"
  }
}
```

### .env Datei

```bash
# Telegram Bot Konfiguration
TELEGRAM_BOT_TOKEN=7610532660:xXXXXnSMOU0tlFlKgUq5XXxXXxXxXxxXXXx
TELEGRAM_CHAT_ID=000000000

# Kraken API (optional - für echte Daten)
# KRAKEN_API_KEY=your_key
# KRAKEN_API_SECRET=your_secret
```

**Felder:**
- `coin`: Kryptowährung (BTC, ETH, SOL, XRP)
- `buy_date`: Kaufdatum (YYYY-MM-DD)
- `amount_eur`: Investierter Betrag in EUR
- `amount_coin`: Menge der Coins
- `buy_price`: Durchschnittlicher Kaufpreis
- `exchange`: Börse (informativ)

## Telegram Bot Setup

### 1. Bot erstellen (einmalig)
- Öffne Telegram und suche nach **@BotFather**
- Schreibe `/newbot`
- Folge den Anweisungen
- Kopiere den Token

### 2. Chat ID ermitteln
- Schreibe dem Bot eine Nachricht
- Öffne: `https://api.telegram.org/bot<TOKEN>/getUpdates`
- Kopiere die `chat_id` aus der Antwort

### 3. Konfigurieren
- Trage Token und Chat ID in `.env` oder `portfolio_config.json` ein
- Starte den Bot: `python3 telegram_alerts.py`

## Fehlerbehandlung

Das System hat umfassendes Error-Handling:

- **API-Fehler**: Automatisches Fallback auf Standardwerte
- **Netzwerkfehler**: Retry-Logik mit Timeouts
- **Datenfehler**: Validierung und Logging
- **Cache-Fehler**: Automatisches Refresh

## Logging

Alle Operationen werden geloggt:

```
2025-12-30 10:30:45 - portfolio_tracker - INFO - Preis für BTC: 95000.00 EUR
2025-12-30 10:30:46 - buy_signal_analyzer - INFO - RSI berechnet: 45.23
2025-12-30 10:30:47 - telegram_alerts - INFO - Nachricht gesendet: 386 Zeichen
```

## Performance

### Caching
- **Portfolio-Preise**: 5 Minuten Cache
- **Fear & Greed Index**: 5 Minuten Cache
- **Telegram Messages**: Sofort

### Optimierungen
- Parallele API-Anfragen
- Minimale Datenverarbeitung
- Effiziente DataFrame-Operationen
- Connection-Pooling

## Sicherheit

- Config-Datei mit 600-Permissions
- Keine API-Keys in Code
- Environment Variables für Secrets
- Input-Validierung
- Error-Handling ohne Datenlecks

## Troubleshooting

### "Kraken API Fehler"
- Überprüfe Internet-Verbindung
- Prüfe Kraken API-Status
- Warte 5 Minuten (Rate Limiting)

### "Keine Positionen gefunden"
- Überprüfe portfolio_config.json
- Stelle sicher, dass Datei im gleichen Verzeichnis ist
- Validiere JSON-Format

### "Telegram Fehler: Unauthorized"
- Überprüfe Token in .env
- Stelle sicher, dass Chat ID korrekt ist
- Teste mit @BotFather

### "Fear & Greed API Fehler"
- Nicht kritisch, System nutzt Standardwert (50)
- Überprüfe Internet-Verbindung

## Entwicklung

### Code-Struktur

```
crypto-toolkit/
├── portfolio_tracker.py      # Portfolio-Management
├── buy_signal_analyzer.py    # Kaufsignal-Analyse
├── rebalancing_analyzer.py   # Rebalancing-Optimierung
├── telegram_alerts.py        # Telegram Bot
├── portfolio_config.json     # Konfiguration
├── .env                      # Environment Variables
├── requirements.txt          # Dependencies
├── setup.sh                  # Setup-Script
└── README.md                 # Dokumentation
```

### Erweiterungen

Das System ist leicht erweiterbar:

1. **Neue Coins**: Füge zu `pairs` Dictionary hinzu
2. **Neue Indikatoren**: Implementiere in `BuySignalAnalyzer`
3. **Neue Bot-Befehle**: Füge zu `telegram_alerts.py` hinzu
4. **Scheduled Tasks**: Nutze APScheduler für regelmäßige Updates

## Best Practices

1. **Regelmäßige Updates**: Führe täglich aus
2. **Backup Config**: Speichere portfolio_config.json sicher
3. **Monitoring**: Nutze Telegram Bot für kontinuierliches Monitoring
4. **Rebalancing**: Überprüfe wöchentlich
5. **Steuerplanung**: Nutze Tax-Free-Countdown für Planung

## Lizenz

Privat - Für persönliche Verwendung

## Support

Bei Fragen oder Problemen:
1. Überprüfe Logs
2. Validiere Config
3. Überprüfe API-Status
4. Nutze `/help` im Telegram Bot

## Changelog

### Version 2.0.0 (2025-12-30)
- ✅ Telegram Bot Integration
- ✅ Live Portfolio Updates
- ✅ Kaufsignal Alerts
- ✅ Rebalancing Empfehlungen
- ✅ Umfassendes Error-Handling
- ✅ Logging-System
- ✅ API-Caching
- ✅ Vollständige Dokumentation

### Version 1.0.0 (2025-12-30)
- ✅ Portfolio Tracker
- ✅ Buy Signal Analyzer
- ✅ Rebalancing Analyzer
- ✅ REST-API mit FastAPI (entfernt in v2.0)

---

**Viel Erfolg beim Crypto-Tracking! 🚀**
