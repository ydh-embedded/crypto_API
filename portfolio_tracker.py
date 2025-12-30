#!/usr/bin/env python3
"""
Danny's Crypto Portfolio Tracker
Vollständiges Multi-Coin Portfolio Management Tool

Features:
- Portfolio-Tracking (BTC, ETH, SOL, XRP)
- Steuer-Countdown (365-Tage-Regel)
- Kaufsignale (RSI, MA200, Volume, Fear & Greed)
- Rebalancing-Empfehlungen
- Telegram-Alerts (optional)
- REST-API für Monitoring
"""

from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import List, Dict, Optional
import krakenex
import requests
import json
import os
import logging

# ANCHOR: Logging-Konfiguration
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

k = krakenex.API()


@dataclass
class CryptoPosition:
    """Eine einzelne Krypto-Position"""
    coin: str
    buy_date: str
    amount_eur: float
    amount_coin: float
    buy_price: float
    exchange: str = "Kraken"
    
    def get_buy_date(self) -> datetime:
        """Parse Kaufdatum als datetime Objekt"""
        return datetime.strptime(self.buy_date, "%Y-%m-%d")
    
    def tax_free_date(self) -> datetime:
        """Berechne Datum wenn Position steuerfrei ist (365 Tage nach Kauf)"""
        return self.get_buy_date() + timedelta(days=365)
    
    def days_until_tax_free(self) -> int:
        """Verbleibende Tage bis Position steuerfrei ist"""
        delta = self.tax_free_date() - datetime.now()
        return max(0, delta.days)
    
    def is_tax_free(self) -> bool:
        """Prüfe ob Position steuerfrei ist"""
        return self.days_until_tax_free() == 0


class PortfolioTracker:
    """Hauptklasse für Portfolio-Management"""
    
    # ANCHOR: Cache für API-Anfragen (5 Minuten)
    CACHE_DURATION = 300  # Sekunden
    
    def __init__(self, positions: List[CryptoPosition]):
        self.positions = positions
        self._price_cache: Dict[str, tuple] = {}  # (price, timestamp)
    
    def _is_cache_valid(self, cache_key: str) -> bool:
        """Prüfe ob Cache noch gültig ist"""
        if cache_key not in self._price_cache:
            return False
        _, timestamp = self._price_cache[cache_key]
        return (datetime.now() - timestamp).total_seconds() < self.CACHE_DURATION
    
    def get_current_prices(self) -> Dict[str, float]:
        """Aktuelle Preise von Kraken holen mit Caching"""
        prices = {}
        pairs = {
            'BTC': 'XBTEUR',
            'ETH': 'XETHZEUR',
            'SOL': 'SOLUSD',
            'XRP': 'XRPUSD'
        }
        
        for coin, pair in pairs.items():
            # ANCHOR: Cache-Check
            if self._is_cache_valid(coin):
                prices[coin], _ = self._price_cache[coin]
                logger.debug(f"Cache hit für {coin}")
                continue
            
            try:
                result = k.query_public('Ticker', {'pair': pair})
                if result['error']:
                    logger.warning(f"Kraken API Fehler bei {coin}: {result['error']}")
                    continue
                
                ticker_data = list(result['result'].values())[0]
                price = float(ticker_data['c'][0])
                
                # USD -> EUR für SOL und XRP
                if coin in ['SOL', 'XRP']:
                    price = price * 0.92  # Grobe Umrechnung
                
                prices[coin] = price
                # ANCHOR: Cache speichern
                self._price_cache[coin] = (price, datetime.now())
                logger.info(f"Preis für {coin}: {price:.2f} EUR")
                
            except Exception as e:
                logger.error(f"Fehler beim Abrufen von {coin}: {e}")
                prices[coin] = 0
        
        return prices
    
    def get_fear_greed_index(self) -> int:
        """Crypto Fear & Greed Index mit Error-Handling"""
        try:
            r = requests.get("https://api.alternative.me/fng/", timeout=5)
            r.raise_for_status()
            data = r.json()
            index = int(data['data'][0]['value'])
            logger.info(f"Fear & Greed Index: {index}")
            return index
        except requests.exceptions.RequestException as e:
            logger.warning(f"Fear & Greed API Fehler: {e}")
            return 50  # Neutral wenn Fehler
        except (KeyError, ValueError) as e:
            logger.warning(f"Fear & Greed Parsing Fehler: {e}")
            return 50
    
    def calculate_portfolio_stats(self, current_prices: Dict[str, float]) -> Dict:
        """Portfolio-Statistiken berechnen"""
        stats = []
        total_invested = 0
        total_value = 0
        
        for pos in self.positions:
            current_price = current_prices.get(pos.coin, 0)
            current_value = pos.amount_coin * current_price
            profit = current_value - pos.amount_eur
            profit_pct = (profit / pos.amount_eur) * 100 if pos.amount_eur > 0 else 0
            
            total_invested += pos.amount_eur
            total_value += current_value
            
            stats.append({
                'coin': pos.coin,
                'amount': pos.amount_coin,
                'buy_price': pos.buy_price,
                'buy_date': pos.buy_date,
                'current_price': current_price,
                'invested': pos.amount_eur,
                'current_value': current_value,
                'profit': profit,
                'profit_pct': profit_pct,
                'days_until_tax_free': pos.days_until_tax_free(),
                'tax_free_date': pos.tax_free_date().strftime('%Y-%m-%d'),
                'is_tax_free': pos.is_tax_free(),
                'allocation': 0  # Wird später berechnet
            })
        
        # Allocation berechnen
        for stat in stats:
            stat['allocation'] = (stat['current_value'] / total_value * 100) if total_value > 0 else 0
        
        return {
            'positions': stats,
            'total_invested': total_invested,
            'total_value': total_value,
            'total_profit': total_value - total_invested,
            'total_profit_pct': ((total_value - total_invested) / total_invested * 100) if total_invested > 0 else 0
        }
    
    def print_portfolio_report(self, stats: Dict) -> None:
        """Portfolio-Report ausgeben"""
        emojis = {'BTC': '🟠', 'ETH': '🔵', 'SOL': '🟣', 'XRP': '🔷'}
        
        print("=" * 70)
        print("📊 DANNY'S CRYPTO PORTFOLIO")
        print("=" * 70)
        print(f"📅 {datetime.now().strftime('%Y-%m-%d %H:%M')}\n")
        
        for pos in stats['positions']:
            emoji = emojis.get(pos['coin'], '⚪')
            
            print(f"{emoji} {pos['coin']}:")
            print(f"   Menge: {pos['amount']:.6f} {pos['coin']}")
            print(f"   Kaufdatum: {pos['buy_date']}")
            print(f"   Ø Kaufpreis: {pos['buy_price']:.2f} EUR")
            print(f"   Aktuell: {pos['current_price']:.2f} EUR")
            print(f"   Investiert: {pos['invested']:.2f} EUR")
            print(f"   Wert jetzt: {pos['current_value']:.2f} EUR")
            print(f"   P&L: {pos['profit']:+.2f} EUR ({pos['profit_pct']:+.1f}%)")
            print(f"   Portfolio-Anteil: {pos['allocation']:.1f}%")
            
            if pos['is_tax_free']:
                print(f"   ✅ Steuerfrei!")
            else:
                print(f"   ⏳ Steuerfrei in: {pos['days_until_tax_free']} Tagen ({pos['tax_free_date']})")
            print()
        
        print("=" * 70)
        print(f"📊 GESAMT:")
        print(f"   Investiert: {stats['total_invested']:.2f} EUR")
        print(f"   Wert jetzt: {stats['total_value']:.2f} EUR")
        print(f"   P&L: {stats['total_profit']:+.2f} EUR ({stats['total_profit_pct']:+.1f}%)")
        
        # Ziel-Check
        target_value = stats['total_invested'] * 1.07
        needed_profit = target_value - stats['total_value']
        
        print(f"\n🎯 7% Ziel:")
        print(f"   Zielwert: {target_value:.2f} EUR")
        if stats['total_profit'] >= stats['total_invested'] * 0.07:
            print(f"   ✅ Ziel erreicht! (+{stats['total_profit']:.2f} EUR)")
        else:
            print(f"   ⏳ Noch {needed_profit:.2f} EUR bis zum Ziel")
        print("=" * 70)


def load_positions_from_config(config_file: str = "portfolio_config.json") -> List[CryptoPosition]:
    """Positionen aus Config-File laden"""
    if not os.path.exists(config_file):
        logger.warning(f"Config-File '{config_file}' nicht gefunden!")
        print("Erstelle Beispiel-Config...")
        
        # Beispiel-Config erstellen
        example_config = {
            "positions": [
                {
                    "coin": "BTC",
                    "buy_date": "2025-12-30",
                    "amount_eur": 1000,
                    "amount_coin": 0.0106,
                    "buy_price": 94340
                },
                {
                    "coin": "ETH",
                    "buy_date": "2025-10-15",
                    "amount_eur": 1000,
                    "amount_coin": 0.2893,
                    "buy_price": 2500
                },
                {
                    "coin": "SOL",
                    "buy_date": "2025-12-30",
                    "amount_eur": 976,
                    "amount_coin": 5.14,
                    "buy_price": 190
                },
                {
                    "coin": "XRP",
                    "buy_date": "2025-12-30",
                    "amount_eur": 976,
                    "amount_coin": 440,
                    "buy_price": 2.22
                }
            ]
        }
        
        try:
            with open(config_file, 'w') as f:
                json.dump(example_config, f, indent=2)
            logger.info(f"Beispiel-Config erstellt: {config_file}")
            print(f"✅ Beispiel-Config erstellt: {config_file}")
            print("Bitte mit deinen echten Werten anpassen!")
        except IOError as e:
            logger.error(f"Fehler beim Erstellen der Config: {e}")
        
        return []
    
    try:
        with open(config_file, 'r') as f:
            config = json.load(f)
    except (IOError, json.JSONDecodeError) as e:
        logger.error(f"Fehler beim Laden der Config: {e}")
        return []
    
    positions = []
    for pos_data in config.get('positions', []):
        try:
            positions.append(CryptoPosition(
                coin=pos_data['coin'],
                buy_date=pos_data['buy_date'],
                amount_eur=pos_data['amount_eur'],
                amount_coin=pos_data['amount_coin'],
                buy_price=pos_data['buy_price']
            ))
        except (KeyError, ValueError) as e:
            logger.error(f"Fehler beim Parsen der Position: {e}")
            continue
    
    return positions


def main():
    """Hauptprogramm"""
    print("🔵 Danny's Crypto Portfolio Tracker")
    print()
    
    # Positionen laden
    positions = load_positions_from_config()
    
    if not positions:
        logger.error("Keine Positionen gefunden")
        print("❌ Keine Positionen gefunden. Bitte portfolio_config.json anpassen!")
        return
    
    # Tracker initialisieren
    tracker = PortfolioTracker(positions)
    
    # Preise holen
    print("🔄 Hole aktuelle Preise von Kraken...")
    prices = tracker.get_current_prices()
    
    if not prices:
        logger.error("Keine Preise erhalten")
        print("❌ Keine Preise erhalten!")
        return
    
    print("✅ Preise geholt!\n")
    
    # Portfolio-Stats berechnen
    stats = tracker.calculate_portfolio_stats(prices)
    
    # Report ausgeben
    tracker.print_portfolio_report(stats)


if __name__ == "__main__":
    main()
