#!/usr/bin/env python3
"""
Automatisierung für Crypto Portfolio Telegram Alerts
Sendet regelmäßige Updates und Alerts basierend auf Zeitplan
"""

import asyncio
import logging
from datetime import datetime, time
from typing import Optional, Dict, List
from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.cron import CronTrigger
from apscheduler.triggers.interval import IntervalTrigger
from dotenv import load_dotenv
import json
import os

from telegram_alerts import TelegramPortfolioBot, load_telegram_config
from portfolio_tracker import load_positions_from_config
from buy_signal_analyzer import BuySignalAnalyzer
from rebalancing_analyzer import RebalancingAdvisor, load_target_allocation

# ANCHOR: Lade Environment Variables
load_dotenv()

# ANCHOR: Logging-Konfiguration
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('/tmp/crypto_automation.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)


class PortfolioAutomation:
    """Automatisierung für Portfolio-Monitoring"""
    
    def __init__(self, config_file: str = 'portfolio_config.json'):
        """
        Initialisiere Automation
        
        Args:
            config_file: Pfad zur Konfigurationsdatei
        """
        self.config_file = config_file
        self.config = self._load_config()
        self.scheduler = BackgroundScheduler()
        
        # ANCHOR: Initialisiere Bot
        token, chat_id = load_telegram_config()
        if not token or not chat_id:
            raise ValueError("Telegram-Konfiguration nicht gefunden")
        
        self.bot = TelegramPortfolioBot(token, chat_id)
        logger.info("PortfolioAutomation initialisiert")
    
    def _load_config(self) -> Dict:
        """Lade Konfigurationsdatei"""
        try:
            with open(self.config_file, 'r') as f:
                config = json.load(f)
            
            # ANCHOR: Setze Defaults
            automation_config = config.get('automation', {})
            
            return {
                'enabled': automation_config.get('enabled', True),
                'daily_updates': automation_config.get('daily_updates', ['09:00', '14:00', '20:00']),
                'weekly_rebalancing_check': automation_config.get('weekly_rebalancing_check', 'Sunday 10:00'),
                'buy_signal_threshold': automation_config.get('buy_signal_threshold', 5),
                'portfolio_change_threshold': automation_config.get('portfolio_change_threshold', 5.0),
                'check_interval_minutes': automation_config.get('check_interval_minutes', 60),
            }
        except Exception as e:
            logger.error(f"Fehler beim Laden der Konfiguration: {e}")
            # ANCHOR: Verwende Defaults
            return {
                'enabled': True,
                'daily_updates': ['09:00', '14:00', '20:00'],
                'weekly_rebalancing_check': 'Sunday 10:00',
                'buy_signal_threshold': 5,
                'portfolio_change_threshold': 5.0,
                'check_interval_minutes': 60,
            }
    
    # ANCHOR: Scheduled Tasks
    async def send_daily_portfolio_update(self) -> None:
        """Sende tägliches Portfolio-Update"""
        try:
            logger.info("📊 Sende tägliches Portfolio-Update...")
            message = self.bot.format_portfolio_message()
            success = await self.bot.send_message(message)
            
            if success:
                logger.info("✅ Portfolio-Update gesendet")
            else:
                logger.error("❌ Portfolio-Update konnte nicht gesendet werden")
        except Exception as e:
            logger.error(f"Fehler beim Portfolio-Update: {e}")
    
    async def check_buy_signals(self) -> None:
        """Prüfe auf starke Kaufsignale"""
        try:
            logger.info("📈 Prüfe auf Kaufsignale...")
            
            if not self.bot.analyzer:
                logger.warning("Buy Signal Analyzer nicht verfügbar")
                return
            
            coins = ['BTC', 'ETH', 'SOL', 'XRP']
            strong_signals = []
            
            for coin in coins:
                result = self.bot.analyzer.analyze_coin(coin)
                if result and result['score'] >= self.config['buy_signal_threshold']:
                    strong_signals.append(result)
                    logger.info(f"🚨 Starkes Signal für {coin}: Score {result['score']}/7")
            
            # ANCHOR: Sende Alert nur wenn starke Signale vorhanden
            if strong_signals:
                message = "<b>🚨 STARKE KAUFSIGNALE ERKANNT!</b>\n\n"
                for result in strong_signals:
                    message += f"<b>{result['coin']}</b> - {result['recommendation']}\n"
                    message += f"   Score: {result['score']}/7\n"
                    message += f"   RSI: {result['rsi']:.1f}\n"
                    message += f"   Preis: €{result['price']:.2f}\n\n"
                
                success = await self.bot.send_message(message)
                if success:
                    logger.info(f"✅ Kaufsignal-Alert für {len(strong_signals)} Coins gesendet")
            else:
                logger.info("ℹ️ Keine starken Kaufsignale gefunden")
        except Exception as e:
            logger.error(f"Fehler beim Prüfen der Kaufsignale: {e}")
    
    async def check_portfolio_changes(self) -> None:
        """Prüfe auf signifikante Portfolio-Änderungen"""
        try:
            logger.info("💰 Prüfe auf Portfolio-Änderungen...")
            
            if not self.bot.tracker:
                logger.warning("Portfolio Tracker nicht verfügbar")
                return
            
            prices = self.bot.tracker.get_current_prices()
            if not prices:
                logger.warning("Preise nicht verfügbar")
                return
            
            stats = self.bot.tracker.calculate_portfolio_stats(prices)
            threshold = self.config['portfolio_change_threshold']
            
            # ANCHOR: Prüfe auf signifikante Änderungen
            if abs(stats['total_profit_pct']) >= threshold:
                message = f"<b>💹 PORTFOLIO-ÄNDERUNG!</b>\n\n"
                message += f"Portfolio hat sich um <b>{stats['total_profit_pct']:+.1f}%</b> verändert\n\n"
                message += f"Investiert: €{stats['total_invested']:.2f}\n"
                message += f"Aktueller Wert: €{stats['total_value']:.2f}\n"
                message += f"P&L: <b>€{stats['total_profit']:+.2f}</b>\n"
                
                success = await self.bot.send_message(message)
                if success:
                    logger.info(f"✅ Portfolio-Änderungs-Alert gesendet ({stats['total_profit_pct']:+.1f}%)")
            else:
                logger.info(f"ℹ️ Portfolio-Änderung innerhalb Schwellenwert ({stats['total_profit_pct']:+.1f}%)")
        except Exception as e:
            logger.error(f"Fehler beim Prüfen der Portfolio-Änderungen: {e}")
    
    async def send_weekly_rebalancing_check(self) -> None:
        """Sende wöchentlichen Rebalancing-Check"""
        try:
            logger.info("🔄 Sende wöchentlichen Rebalancing-Check...")
            message = self.bot.format_rebalancing_message()
            success = await self.bot.send_message(message)
            
            if success:
                logger.info("✅ Rebalancing-Check gesendet")
            else:
                logger.error("❌ Rebalancing-Check konnte nicht gesendet werden")
        except Exception as e:
            logger.error(f"Fehler beim Rebalancing-Check: {e}")
    
    async def send_morning_summary(self) -> None:
        """Sende Morgen-Zusammenfassung"""
        try:
            logger.info("🌅 Sende Morgen-Zusammenfassung...")
            
            message = "<b>🌅 GUTEN MORGEN! Hier ist dein Portfolio-Update:</b>\n\n"
            
            # ANCHOR: Portfolio
            portfolio_msg = self.bot.format_portfolio_message()
            message += portfolio_msg + "\n\n"
            
            # ANCHOR: Kaufsignale
            signals_msg = self.bot.format_buy_signals_message()
            message += signals_msg
            
            success = await self.bot.send_message(message)
            if success:
                logger.info("✅ Morgen-Zusammenfassung gesendet")
            else:
                logger.error("❌ Morgen-Zusammenfassung konnte nicht gesendet werden")
        except Exception as e:
            logger.error(f"Fehler beim Senden der Morgen-Zusammenfassung: {e}")
    
    async def send_evening_summary(self) -> None:
        """Sende Abend-Zusammenfassung"""
        try:
            logger.info("🌙 Sende Abend-Zusammenfassung...")
            
            message = "<b>🌙 GUTEN ABEND! Hier ist dein Portfolio-Update:</b>\n\n"
            
            # ANCHOR: Portfolio
            portfolio_msg = self.bot.format_portfolio_message()
            message += portfolio_msg
            
            success = await self.bot.send_message(message)
            if success:
                logger.info("✅ Abend-Zusammenfassung gesendet")
            else:
                logger.error("❌ Abend-Zusammenfassung konnte nicht gesendet werden")
        except Exception as e:
            logger.error(f"Fehler beim Senden der Abend-Zusammenfassung: {e}")
    
    # ANCHOR: Wrapper für async Tasks
    def _run_async_task(self, coro):
        """Führe async Task aus"""
        try:
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            loop.run_until_complete(coro)
        except Exception as e:
            logger.error(f"Fehler beim Ausführen der async Task: {e}")
        finally:
            loop.close()
    
    def schedule_jobs(self) -> None:
        """Richte Scheduled Jobs ein"""
        if not self.config['enabled']:
            logger.info("Automation ist deaktiviert")
            return
        
        logger.info("📅 Richte Scheduled Jobs ein...")
        
        # ANCHOR: Tägliche Updates
        daily_times = self.config['daily_updates']
        for time_str in daily_times:
            try:
                hour, minute = map(int, time_str.split(':'))
                trigger = CronTrigger(hour=hour, minute=minute)
                self.scheduler.add_job(
                    self._run_async_task,
                    trigger,
                    args=(self.send_daily_portfolio_update(),),
                    id=f'daily_update_{hour}_{minute}',
                    name=f'Tägliches Portfolio-Update um {time_str}'
                )
                logger.info(f"✅ Tägliches Update um {time_str} eingeplant")
            except Exception as e:
                logger.error(f"Fehler beim Einplanen des täglichen Updates um {time_str}: {e}")
        
        # ANCHOR: Stündliche Kaufsignal-Checks
        check_interval = self.config['check_interval_minutes']
        self.scheduler.add_job(
            self._run_async_task,
            IntervalTrigger(minutes=check_interval),
            args=(self.check_buy_signals(),),
            id='check_buy_signals',
            name=f'Kaufsignal-Check alle {check_interval} Minuten'
        )
        logger.info(f"✅ Kaufsignal-Check alle {check_interval} Minuten eingeplant")
        
        # ANCHOR: Portfolio-Änderungs-Check
        self.scheduler.add_job(
            self._run_async_task,
            IntervalTrigger(minutes=30),
            args=(self.check_portfolio_changes(),),
            id='check_portfolio_changes',
            name='Portfolio-Änderungs-Check alle 30 Minuten'
        )
        logger.info("✅ Portfolio-Änderungs-Check alle 30 Minuten eingeplant")
        
        # ANCHOR: Wöchentlicher Rebalancing-Check
        self.scheduler.add_job(
            self._run_async_task,
            CronTrigger(day_of_week=6, hour=10, minute=0),  # Sonntag 10:00
            args=(self.send_weekly_rebalancing_check(),),
            id='weekly_rebalancing',
            name='Wöchentlicher Rebalancing-Check'
        )
        logger.info("✅ Wöchentlicher Rebalancing-Check Sonntag 10:00 eingeplant")
    
    def start(self) -> None:
        """Starte Scheduler"""
        try:
            self.schedule_jobs()
            self.scheduler.start()
            logger.info("🚀 Automation gestartet!")
            logger.info("Drücke Ctrl+C zum Beenden")
            
            # ANCHOR: Halte Scheduler am Laufen
            try:
                while True:
                    pass
            except KeyboardInterrupt:
                logger.info("⏹️ Automation beendet")
                self.scheduler.shutdown()
        except Exception as e:
            logger.error(f"Fehler beim Starten der Automation: {e}")
            raise


def main():
    """Hauptprogramm"""
    print("🤖 Crypto Portfolio Automation\n")
    print("=" * 50)
    
    try:
        automation = PortfolioAutomation()
        
        print("\n📅 Geplante Jobs:")
        print("-" * 50)
        for job in automation.scheduler.get_jobs():
            print(f"  • {job.name}")
        print("-" * 50)
        
        print("\n🚀 Starte Automation...")
        automation.start()
    except ValueError as e:
        print(f"❌ Fehler: {e}")
        print("\nBitte stelle sicher, dass:")
        print("  1. .env Datei mit TELEGRAM_BOT_TOKEN und TELEGRAM_CHAT_ID existiert")
        print("  2. portfolio_config.json vorhanden ist")
        print("  3. Alle Dependencies installiert sind: pip install -r requirements.txt")
    except Exception as e:
        print(f"❌ Fehler: {e}")
        logger.exception("Kritischer Fehler in Automation")


if __name__ == "__main__":
    main()
