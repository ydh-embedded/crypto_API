#!/usr/bin/env python3
"""
Telegram Bot für Crypto Portfolio Alerts
Sendet Portfolio-Updates und Kaufsignale via Telegram
"""

from telegram import Bot, Update
from telegram.ext import Application, CommandHandler, ContextTypes
from telegram.error import TelegramError
from portfolio_tracker import PortfolioTracker, load_positions_from_config
from buy_signal_analyzer import BuySignalAnalyzer
from rebalancing_analyzer import RebalancingAdvisor, load_target_allocation
from datetime import datetime
from typing import Optional, Dict
import json
import os
import logging
from dotenv import load_dotenv

# ANCHOR: Lade Environment Variables
load_dotenv()

# ANCHOR: Logging-Konfiguration
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class TelegramPortfolioBot:
    """Telegram Bot für Portfolio-Monitoring"""
    
    def __init__(self, token: str, chat_id: str):
        """
        Initialisiere Telegram Bot
        
        Args:
            token: Telegram Bot Token
            chat_id: Chat ID für Nachrichten
        """
        self.token = token
        self.chat_id = chat_id
        self.bot = Bot(token=token)
        self.application: Optional[Application] = None
        
        # ANCHOR: Initialisiere Tracker und Analyzer
        positions = load_positions_from_config()
        if not positions:
            logger.error("Keine Positionen geladen")
            self.tracker = None
            self.analyzer = None
            self.advisor = None
        else:
            self.tracker = PortfolioTracker(positions)
            self.analyzer = BuySignalAnalyzer()
            target_allocation = load_target_allocation()
            try:
                self.advisor = RebalancingAdvisor(self.tracker, target_allocation)
            except ValueError as e:
                logger.error(f"Fehler bei Advisor-Initialisierung: {e}")
                self.advisor = None
        
        logger.info(f"Telegram Bot initialisiert für Chat ID: {chat_id}")
    
    async def send_message(self, text: str) -> bool:
        """
        Sende Nachricht an Telegram Chat
        
        Args:
            text: Nachricht-Text
            
        Returns:
            True wenn erfolgreich, False sonst
        """
        try:
            await self.bot.send_message(
                chat_id=self.chat_id,
                text=text,
                parse_mode='HTML'
            )
            logger.info(f"Nachricht gesendet: {len(text)} Zeichen")
            return True
        except TelegramError as e:
            logger.error(f"Telegram Fehler: {e}")
            return False
        except Exception as e:
            logger.error(f"Fehler beim Senden der Nachricht: {e}")
            return False
    
    def format_portfolio_message(self) -> str:
        """Formatiere Portfolio-Nachricht für Telegram"""
        if not self.tracker:
            return "❌ Portfolio-Tracker nicht verfügbar"
        
        try:
            prices = self.tracker.get_current_prices()
            if not prices:
                return "❌ Preise nicht verfügbar"
            
            stats = self.tracker.calculate_portfolio_stats(prices)
            
            message = "<b>📊 PORTFOLIO UPDATE</b>\n"
            message += f"<i>{datetime.now().strftime('%Y-%m-%d %H:%M')}</i>\n\n"
            
            # Gesamt-Stats
            message += f"💰 <b>Gesamt:</b>\n"
            message += f"   Investiert: €{stats['total_invested']:.2f}\n"
            message += f"   Wert jetzt: €{stats['total_value']:.2f}\n"
            message += f"   P&L: <b>{stats['total_profit']:+.2f}€</b> "
            
            if stats['total_profit_pct'] >= 0:
                message += f"<b>📈 {stats['total_profit_pct']:+.1f}%</b>\n\n"
            else:
                message += f"<b>📉 {stats['total_profit_pct']:+.1f}%</b>\n\n"
            
            # Positionen
            message += "<b>Positionen:</b>\n"
            emojis = {'BTC': '🟠', 'ETH': '🔵', 'SOL': '🟣', 'XRP': '🔷'}
            
            for pos in stats['positions']:
                emoji = emojis.get(pos['coin'], '⚪')
                message += f"{emoji} <b>{pos['coin']}</b>: "
                message += f"€{pos['current_value']:.2f} "
                
                if pos['profit'] >= 0:
                    message += f"<b>📈 {pos['profit_pct']:+.1f}%</b>"
                else:
                    message += f"<b>📉 {pos['profit_pct']:+.1f}%</b>"
                
                if pos['is_tax_free']:
                    message += " ✅"
                else:
                    message += f" ⏳ {pos['days_until_tax_free']}d"
                
                message += "\n"
            
            # Ziel-Check
            target_value = stats['total_invested'] * 1.07
            if stats['total_profit'] >= stats['total_invested'] * 0.07:
                message += f"\n🎯 <b>7% Ziel erreicht!</b> ✅"
            else:
                needed = target_value - stats['total_value']
                message += f"\n🎯 Noch €{needed:.2f} bis zum Ziel"
            
            return message
        except Exception as e:
            logger.error(f"Fehler beim Formatieren der Portfolio-Nachricht: {e}")
            return f"❌ Fehler: {e}"
    
    def format_buy_signals_message(self) -> str:
        """Formatiere Kaufsignal-Nachricht für Telegram"""
        if not self.analyzer:
            return "❌ Buy Signal Analyzer nicht verfügbar"
        
        try:
            coins = ['BTC', 'ETH', 'SOL', 'XRP']
            results = []
            
            for coin in coins:
                result = self.analyzer.analyze_coin(coin)
                if result:
                    results.append(result)
            
            if not results:
                return "❌ Keine Kaufsignale verfügbar"
            
            message = "<b>📊 KAUFSIGNAL ANALYSE</b>\n"
            message += f"<i>{datetime.now().strftime('%Y-%m-%d %H:%M')}</i>\n\n"
            
            for result in results:
                message += f"<b>{result['coin']}</b> - {result['recommendation']}\n"
                message += f"   Preis: €{result['price']:.2f}\n"
                message += f"   RSI: {result['rsi']:.1f}\n"
                message += f"   Score: {result['score']}/7\n"
                
                # Nur Top-Signale zeigen
                if result['signals']:
                    message += f"   Signal: {result['signals'][0]}\n"
                
                message += "\n"
            
            return message
        except Exception as e:
            logger.error(f"Fehler beim Formatieren der Kaufsignal-Nachricht: {e}")
            return f"❌ Fehler: {e}"
    
    def format_rebalancing_message(self) -> str:
        """Formatiere Rebalancing-Nachricht für Telegram"""
        if not self.advisor or not self.tracker:
            return "❌ Rebalancing Advisor nicht verfügbar"
        
        try:
            prices = self.tracker.get_current_prices()
            if not prices:
                return "❌ Preise nicht verfügbar"
            
            stats = self.tracker.calculate_portfolio_stats(prices)
            actions = self.advisor.analyze_rebalancing(stats)
            
            message = "<b>🔄 REBALANCING ANALYSE</b>\n"
            message += f"<i>{datetime.now().strftime('%Y-%m-%d %H:%M')}</i>\n\n"
            
            if not actions:
                message += "✅ Portfolio ist perfekt balanced!\n"
                message += "Alle Coins innerhalb von ±5% der Ziel-Allokation."
                return message
            
            message += "<b>Aktuelle vs. Ziel-Allokation:</b>\n"
            for coin in self.advisor.target_allocation.keys():
                pos_stat = next((p for p in stats['positions'] if p['coin'] == coin), None)
                if not pos_stat:
                    continue
                
                current_pct = pos_stat['allocation']
                target_pct = self.advisor.target_allocation[coin]
                diff = current_pct - target_pct
                
                status = "✅" if abs(diff) < 5 else ("⚠️" if abs(diff) < 10 else "🚨")
                message += f"{status} {coin}: {current_pct:.1f}% → {target_pct:.1f}%\n"
            
            # Empfohlene Aktionen
            if actions:
                message += "\n<b>Empfehlung:</b>\n"
                buy_actions = [a for a in actions if a['action'] == 'buy']
                
                if buy_actions:
                    message += "📥 <b>Nachkäufe:</b>\n"
                    for action in buy_actions:
                        message += f"   {action['coin']}: €{action['diff_eur']:.0f}\n"
                
                sell_actions = [a for a in actions if a['action'] == 'sell']
                if sell_actions:
                    message += "📤 <b>Verkäufe:</b>\n"
                    for action in sell_actions:
                        if action['is_tax_free']:
                            message += f"   {action['coin']}: €{action['diff_eur']:.0f} ✅\n"
                        else:
                            message += f"   {action['coin']}: Warten {action['days_until_tax_free']}d ⏳\n"
            
            return message
        except Exception as e:
            logger.error(f"Fehler beim Formatieren der Rebalancing-Nachricht: {e}")
            return f"❌ Fehler: {e}"
    
    # ANCHOR: Telegram Command Handlers
    async def start(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
        """Start Command"""
        message = (
            "👋 <b>Willkommen zum Crypto Portfolio Bot!</b>\n\n"
            "Verfügbare Befehle:\n"
            "/portfolio - Portfolio-Übersicht\n"
            "/signals - Kaufsignale\n"
            "/rebalancing - Rebalancing-Empfehlungen\n"
            "/help - Hilfe\n"
        )
        await self.send_message(message)
    
    async def portfolio_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
        """Portfolio Command"""
        message = self.format_portfolio_message()
        await self.send_message(message)
    
    async def signals_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
        """Buy Signals Command"""
        message = self.format_buy_signals_message()
        await self.send_message(message)
    
    async def rebalancing_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
        """Rebalancing Command"""
        message = self.format_rebalancing_message()
        await self.send_message(message)
    
    async def help_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
        """Help Command"""
        message = (
            "<b>📚 Hilfe</b>\n\n"
            "<b>/portfolio</b> - Zeige Portfolio-Übersicht\n"
            "   Investierter Betrag, aktueller Wert, P&L, Positionen\n\n"
            "<b>/signals</b> - Zeige Kaufsignale\n"
            "   RSI, MA200, Volume, Fear & Greed Index\n\n"
            "<b>/rebalancing</b> - Zeige Rebalancing-Empfehlungen\n"
            "   Aktuelle vs. Ziel-Allokation, Aktionen\n\n"
            "<b>/help</b> - Zeige diese Hilfe\n"
        )
        await self.send_message(message)
    
    async def setup_handlers(self) -> None:
        """Richte Command Handler ein"""
        self.application = Application.builder().token(self.token).build()
        
        # ANCHOR: Command Handlers
        self.application.add_handler(CommandHandler("start", self.start))
        self.application.add_handler(CommandHandler("portfolio", self.portfolio_command))
        self.application.add_handler(CommandHandler("signals", self.signals_command))
        self.application.add_handler(CommandHandler("rebalancing", self.rebalancing_command))
        self.application.add_handler(CommandHandler("help", self.help_command))
        
        logger.info("Command Handler eingerichtet")
    
    async def run(self) -> None:
        """Starte Bot"""
        await self.setup_handlers()
        logger.info("Starte Telegram Bot...")
        
        try:
            # Nutze run_polling() mit idle() für bessere Event Loop Verwaltung
            async with self.application:
                await self.application.start()
                logger.info("Bot gestartet, warte auf Nachrichten...")
                await self.application.updater.start_polling()
                await self.application.idle()
        except Exception as e:
            logger.error(f"Fehler beim Ausführen des Bots: {e}")
        finally:
            try:
                await self.application.stop()
            except:
                pass
    
    async def send_portfolio_alert(self, threshold_pct: float = 5.0) -> bool:
        """
        Sende Portfolio-Alert wenn P&L Schwellenwert überschritten
        
        Args:
            threshold_pct: Schwellenwert in Prozent
            
        Returns:
            True wenn Alert gesendet, False sonst
        """
        if not self.tracker:
            return False
        
        try:
            prices = self.tracker.get_current_prices()
            if not prices:
                return False
            
            stats = self.tracker.calculate_portfolio_stats(prices)
            
            # Sende Alert wenn Schwellenwert überschritten
            if abs(stats['total_profit_pct']) >= threshold_pct:
                message = self.format_portfolio_message()
                return await self.send_message(message)
            
            return False
        except Exception as e:
            logger.error(f"Fehler beim Senden des Portfolio-Alerts: {e}")
            return False
    
    async def send_buy_signal_alert(self, min_score: int = 5) -> bool:
        """
        Sende Alert für starke Kaufsignale
        
        Args:
            min_score: Minimaler Score für Alert
            
        Returns:
            True wenn Alert gesendet, False sonst
        """
        if not self.analyzer:
            return False
        
        try:
            coins = ['BTC', 'ETH', 'SOL', 'XRP']
            strong_signals = []
            
            for coin in coins:
                result = self.analyzer.analyze_coin(coin)
                if result and result['score'] >= min_score:
                    strong_signals.append(result)
            
            if strong_signals:
                message = "<b>🚨 STARKE KAUFSIGNALE!</b>\n\n"
                for result in strong_signals:
                    message += f"<b>{result['coin']}</b> - {result['recommendation']}\n"
                    message += f"Score: {result['score']}/7\n\n"
                
                return await self.send_message(message)
            
            return False
        except Exception as e:
            logger.error(f"Fehler beim Senden des Buy-Signal-Alerts: {e}")
            return False


def load_telegram_config() -> tuple:
    """Lade Telegram-Konfiguration"""
    # Versuche aus Environment Variables
    token = os.getenv('TELEGRAM_BOT_TOKEN')
    chat_id = os.getenv('TELEGRAM_CHAT_ID')
    
    # Fallback zu Config-File
    if not token or not chat_id:
        try:
            with open('portfolio_config.json', 'r') as f:
                config = json.load(f)
                telegram_config = config.get('telegram', {})
                token = telegram_config.get('token')
                chat_id = telegram_config.get('chat_id')
        except Exception as e:
            logger.error(f"Fehler beim Laden der Telegram-Config: {e}")
    
    return token, chat_id


async def main():
    """Hauptprogramm"""
    print("🤖 Crypto Portfolio Telegram Bot\n")
    
    token, chat_id = load_telegram_config()
    
    if not token or not chat_id or token == "YOUR_BOT_TOKEN_HERE":
        logger.error("Telegram Bot Token oder Chat ID nicht konfiguriert!")
        print("❌ Fehler: Telegram Bot nicht konfiguriert")
        print("\nBitte setze folgende Environment Variables:")
        print("   export TELEGRAM_BOT_TOKEN='dein_token'")
        print("   export TELEGRAM_CHAT_ID='deine_chat_id'")
        print("\nOder bearbeite portfolio_config.json")
        return
    
    bot = TelegramPortfolioBot(token, chat_id)
    
    try:
        # Sende Test-Nachricht
        print("📤 Sende Test-Nachricht...")
        success = await bot.send_message("✅ Crypto Portfolio Bot ist online!")
        
        if success:
            print("✅ Verbindung erfolgreich!\n")
            await bot.run()
        else:
            print("❌ Verbindung fehlgeschlagen")
    except KeyboardInterrupt:
        logger.info("Bot wurde beendet (Ctrl+C)")
        print("\n👋 Bot beendet")
    except Exception as e:
        logger.error(f"Fehler in main(): {e}")
        print(f"❌ Fehler: {e}")


if __name__ == "__main__":
    import asyncio
    import sys
    
    try:
        # Nutze asyncio.run() für saubere Event Loop Verwaltung
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\n👋 Bot beendet")
        sys.exit(0)
    except Exception as e:
        logger.error(f"Kritischer Fehler: {e}")
        print(f"❌ Kritischer Fehler: {e}")
        sys.exit(1)
