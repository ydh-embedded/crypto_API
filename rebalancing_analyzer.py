#!/usr/bin/env python3
"""
Portfolio Rebalancing Analyzer
Gibt steuerlich optimierte Rebalancing-Empfehlungen
"""

from portfolio_tracker import PortfolioTracker, CryptoPosition, load_positions_from_config
from datetime import datetime
from typing import List, Dict, Optional
import json
import os
import logging

# ANCHOR: Logging-Konfiguration
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class RebalancingAdvisor:
    """Portfolio Rebalancing mit Steuer-Optimierung"""
    
    def __init__(self, tracker: PortfolioTracker, target_allocation: Dict[str, float]):
        self.tracker = tracker
        self.target_allocation = target_allocation
        
        total = sum(target_allocation.values())
        if abs(total - 100) > 0.1:
            error_msg = f"Target allocation muss 100% sein, ist aber {total}%"
            logger.error(error_msg)
            raise ValueError(error_msg)
        
        logger.info(f"RebalancingAdvisor initialisiert mit Ziel-Allokation: {target_allocation}")
    
    def analyze_rebalancing(self, stats: Dict) -> List[Dict]:
        """Rebalancing-Bedarf analysieren"""
        total_value = stats['total_value']
        actions = []
        
        if total_value <= 0:
            logger.warning("Portfolio-Wert ist 0 oder negativ")
            return actions
        
        for coin in self.target_allocation.keys():
            target_pct = self.target_allocation[coin]
            
            # Finde Position
            pos_stat = next((p for p in stats['positions'] if p['coin'] == coin), None)
            if not pos_stat:
                logger.warning(f"Position für {coin} nicht gefunden")
                continue
            
            current_pct = pos_stat['allocation']
            diff_pct = current_pct - target_pct
            diff_eur = (diff_pct / 100) * total_value
            
            # Nur wenn Abweichung >5%
            if abs(diff_pct) > 5:
                action = {
                    'coin': coin,
                    'current_pct': current_pct,
                    'target_pct': target_pct,
                    'diff_pct': diff_pct,
                    'diff_eur': abs(diff_eur),
                    'is_tax_free': pos_stat['is_tax_free'],
                    'days_until_tax_free': pos_stat['days_until_tax_free'],
                    'action': 'sell' if diff_pct > 0 else 'buy'
                }
                actions.append(action)
                logger.info(f"Rebalancing-Aktion für {coin}: {action['action']} ({abs(diff_pct):.1f}%)")
        
        return sorted(actions, key=lambda x: abs(x['diff_pct']), reverse=True)
    
    def print_rebalancing_report(self, stats: Dict, actions: List[Dict]) -> None:
        """Rebalancing-Report ausgeben"""
        print("\n" + "=" * 70)
        print("🔄 REBALANCING-ANALYSE")
        print("=" * 70)
        print(f"📅 {datetime.now().strftime('%Y-%m-%d %H:%M')}\n")
        
        print("📊 AKTUELLE vs. ZIEL-ALLOKATION:\n")
        for coin in self.target_allocation.keys():
            pos_stat = next((p for p in stats['positions'] if p['coin'] == coin), None)
            if not pos_stat:
                logger.warning(f"Position für {coin} nicht in Stats gefunden")
                continue
            
            current_pct = pos_stat['allocation']
            target_pct = self.target_allocation[coin]
            diff = current_pct - target_pct
            
            status = "✅" if abs(diff) < 5 else ("⚠️" if abs(diff) < 10 else "🚨")
            
            print(f"   {status} {coin}: {current_pct:.1f}% → Ziel: {target_pct:.1f}% (Δ {diff:+.1f}%)")
        
        if not actions:
            print("\n✅ Portfolio ist perfekt balanced!")
            print("   Alle Coins innerhalb von ±5% der Ziel-Allokation.\n")
            logger.info("Portfolio ist ausreichend balanced")
            return
        
        print("\n⚡ EMPFOHLENE AKTIONEN:\n")
        
        # Strategie 1: Nur Nachkäufe
        print("🟢 STRATEGIE 1: NUR NACHKÄUFE (Empfohlen!)")
        print("   → Keine Verkäufe, keine Steuern\n")
        
        buy_actions = [a for a in actions if a['action'] == 'buy']
        if buy_actions:
            total_buy = sum(a['diff_eur'] for a in buy_actions)
            print(f"   Benötigt: {total_buy:.0f} EUR\n")
            
            for action in buy_actions:
                print(f"   📥 {action['coin']}: {action['diff_eur']:.0f} EUR nachkaufen")
                print(f"      → Von {action['current_pct']:.1f}% auf {action['target_pct']:.1f}%\n")
        else:
            print("   ℹ️  Keine Nachkäufe nötig\n")
        
        # Strategie 2: Verkaufen + Kaufen
        print("🟡 STRATEGIE 2: VERKAUFEN + KAUFEN")
        print("   → Nur steuerfreie Coins verkaufen!\n")
        
        for action in actions:
            if action['action'] == 'sell':
                if action['is_tax_free']:
                    print(f"   📤 {action['coin']}: {action['diff_eur']:.0f} EUR verkaufen ✅")
                    print(f"      → Steuerfrei!")
                    logger.info(f"{action['coin']} kann steuerfrei verkauft werden")
                else:
                    print(f"   ⏳ {action['coin']}: Warten! Noch {action['days_until_tax_free']} Tage")
                    print(f"      → Aktuell {action['current_pct']:.1f}% (Ziel: {action['target_pct']:.1f}%)")
                    logger.info(f"{action['coin']} muss noch {action['days_until_tax_free']} Tage warten")
            elif action['action'] == 'buy':
                print(f"   📥 {action['coin']}: {action['diff_eur']:.0f} EUR kaufen")
            print()
        
        # Warnung
        any_not_tax_free = any(not a['is_tax_free'] and a['action'] == 'sell' for a in actions)
        if any_not_tax_free:
            print("⚠️  HINWEIS: Einige Coins sind noch nicht steuerfrei!")
            print("   → Nutze Strategie 1 (Nachkäufe)")
            print("   → Oder warte bis alle Coins steuerfrei sind")
            logger.warning("Einige Coins sind noch nicht steuerfrei")
        
        print("=" * 70)


def load_target_allocation(config_file: str = "portfolio_config.json") -> Dict[str, float]:
    """Ziel-Allokation aus Config laden"""
    if not os.path.exists(config_file):
        logger.warning(f"Config-File '{config_file}' nicht gefunden, nutze Defaults")
        # Default
        return {
            'BTC': 30,
            'ETH': 25,
            'SOL': 25,
            'XRP': 20
        }
    
    try:
        with open(config_file, 'r') as f:
            config = json.load(f)
        
        allocation = config.get('target_allocation', {
            'BTC': 30,
            'ETH': 25,
            'SOL': 25,
            'XRP': 20
        })
        
        logger.info(f"Ziel-Allokation geladen: {allocation}")
        return allocation
        
    except (IOError, json.JSONDecodeError) as e:
        logger.error(f"Fehler beim Laden der Ziel-Allokation: {e}")
        return {
            'BTC': 30,
            'ETH': 25,
            'SOL': 25,
            'XRP': 20
        }


def main():
    """Hauptprogramm"""
    print("🔄 Danny's Portfolio Rebalancing Analyzer\n")
    
    # Positionen laden
    positions = load_positions_from_config()
    if not positions:
        logger.error("Keine Positionen gefunden")
        print("❌ Keine Positionen gefunden!")
        return
    
    # Tracker & Advisor initialisieren
    tracker = PortfolioTracker(positions)
    target_allocation = load_target_allocation()
    
    try:
        advisor = RebalancingAdvisor(tracker, target_allocation)
    except ValueError as e:
        logger.error(f"Fehler bei Advisor-Initialisierung: {e}")
        print(f"❌ Fehler: {e}")
        return
    
    # Daten holen
    print("🔄 Hole Preise...")
    prices = tracker.get_current_prices()
    
    if not prices:
        logger.error("Keine Preise erhalten")
        print("❌ Keine Preise erhalten!")
        return
    
    stats = tracker.calculate_portfolio_stats(prices)
    
    # Rebalancing analysieren
    actions = advisor.analyze_rebalancing(stats)
    
    # Report ausgeben
    advisor.print_rebalancing_report(stats, actions)


if __name__ == "__main__":
    main()
