#!/usr/bin/env python3
"""
Buy Signal Analyzer
Analysiert technische Indikatoren für Kaufempfehlungen
"""

from portfolio_tracker import PortfolioTracker, load_positions_from_config
from datetime import datetime
from typing import List, Dict, Optional
import krakenex
import pandas as pd
import requests
import logging

# ANCHOR: Logging-Konfiguration
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

k = krakenex.API()


class BuySignalAnalyzer:
    """Kaufsignal-Analyse basierend auf etablierten Indikatoren"""
    
    def __init__(self):
        pass
    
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
            return 50
        except (KeyError, ValueError) as e:
            logger.warning(f"Fear & Greed Parsing Fehler: {e}")
            return 50
    
    def get_ohlcv_data(self, pair: str, interval: int = 60) -> pd.DataFrame:
        """OHLCV Daten von Kraken mit Error-Handling"""
        pair_map = {
            'BTC': 'XBTEUR',
            'ETH': 'XETHZEUR',
            'SOL': 'SOLUSD',
            'XRP': 'XRPUSD'
        }
        
        kraken_pair = pair_map.get(pair, pair)
        
        try:
            result = k.query_public('OHLC', {
                'pair': kraken_pair,
                'interval': interval
            })
            
            if result['error']:
                logger.error(f"Kraken API Fehler für {pair}: {result['error']}")
                return pd.DataFrame()
            
            data = list(result['result'].values())[0]
            
            df = pd.DataFrame(data, columns=[
                'time', 'open', 'high', 'low', 'close', 
                'vwap', 'volume', 'count'
            ])
            
            for col in ['open', 'high', 'low', 'close', 'volume']:
                df[col] = pd.to_numeric(df[col], errors='coerce')
            
            logger.info(f"OHLCV Daten für {pair} geladen: {len(df)} Kerzen")
            return df
            
        except Exception as e:
            logger.error(f"Fehler beim Abrufen von OHLCV für {pair}: {e}")
            return pd.DataFrame()
    
    def calculate_rsi(self, df: pd.DataFrame, period: int = 14) -> Optional[float]:
        """RSI Indikator mit Validierung"""
        if df.empty or len(df) < period:
            logger.warning(f"Nicht genug Daten für RSI (benötigt {period}, hat {len(df)})")
            return None
        
        try:
            delta = df['close'].diff()
            gain = (delta.where(delta > 0, 0)).rolling(window=period).mean()
            loss = (-delta.where(delta < 0, 0)).rolling(window=period).mean()
            
            # Vermeidung von Division durch Null
            rs = gain / loss.replace(0, 1e-10)
            rsi = 100 - (100 / (1 + rs))
            
            rsi_value = rsi.iloc[-1]
            logger.info(f"RSI berechnet: {rsi_value:.2f}")
            return rsi_value
        except Exception as e:
            logger.error(f"Fehler bei RSI-Berechnung: {e}")
            return None
    
    def analyze_coin(self, coin: str) -> Optional[Dict]:
        """Analysiere ein Coin mit vollständiger Fehlerbehandlung"""
        try:
            df = self.get_ohlcv_data(coin, interval=60)
            
            if df.empty:
                logger.warning(f"Keine Daten für {coin}")
                return None
            
            current_price = df['close'].iloc[-1]
            
            # RSI
            rsi = self.calculate_rsi(df, period=14)
            if rsi is None:
                logger.warning(f"RSI konnte nicht berechnet werden für {coin}")
                return None
            
            # MA200
            ma200 = df['close'].rolling(window=200).mean().iloc[-1]
            
            # Volume
            current_volume = df['volume'].iloc[-1]
            avg_volume = df['volume'].rolling(window=20).mean().iloc[-1]
            volume_ratio = current_volume / avg_volume if avg_volume > 0 else 1
            
            # Fear & Greed
            fear_greed = self.get_fear_greed_index()
            
            # Signale bewerten
            signals = []
            score = 0
            
            # RSI Signal
            if rsi < 30:
                signals.append(f"🟢 RSI überverkauft: {rsi:.1f}")
                score += 2
            elif rsi < 40:
                signals.append(f"🟡 RSI niedrig: {rsi:.1f}")
                score += 1
            elif rsi > 70:
                signals.append(f"🔴 RSI überkauft: {rsi:.1f}")
                score -= 1
            else:
                signals.append(f"⚪ RSI neutral: {rsi:.1f}")
            
            # MA200 Signal
            if pd.notna(ma200):
                price_vs_ma = ((current_price - ma200) / ma200) * 100
                if current_price < ma200:
                    signals.append(f"🟢 Preis {abs(price_vs_ma):.1f}% unter MA200")
                    score += 2
                else:
                    signals.append(f"🔴 Preis {price_vs_ma:.1f}% über MA200")
                    score -= 1
            
            # Volume Signal
            if volume_ratio > 1.5:
                signals.append(f"🟢 Hohes Volumen: {volume_ratio:.1f}x")
                score += 1
            
            # Fear & Greed Signal
            if fear_greed < 20:
                signals.append(f"🟢 EXTREME FEAR: {fear_greed}/100")
                score += 2
            elif fear_greed < 30:
                signals.append(f"🟢 FEAR: {fear_greed}/100")
                score += 1
            elif fear_greed > 70:
                signals.append(f"🔴 GREED: {fear_greed}/100")
                score -= 1
            else:
                signals.append(f"⚪ Sentiment neutral: {fear_greed}/100")
            
            # Gesamt-Bewertung
            if score >= 5:
                recommendation = "🟢 STRONG BUY"
            elif score >= 3:
                recommendation = "🟢 BUY"
            elif score >= 1:
                recommendation = "🟡 HOLD"
            elif score <= -2:
                recommendation = "🔴 DON'T BUY"
            else:
                recommendation = "⚪ NEUTRAL"
            
            result = {
                'coin': coin,
                'price': current_price,
                'rsi': rsi,
                'ma200': ma200,
                'volume_ratio': volume_ratio,
                'fear_greed': fear_greed,
                'signals': signals,
                'score': score,
                'recommendation': recommendation
            }
            
            logger.info(f"{coin} Analyse abgeschlossen: {recommendation}")
            return result
            
        except Exception as e:
            logger.error(f"Fehler bei Analyse von {coin}: {e}")
            return None
    
    def print_signal_report(self, results: List[Dict]) -> None:
        """Signal-Report ausgeben"""
        print("=" * 70)
        print("📊 KAUFSIGNAL-ANALYSE")
        print("=" * 70)
        print(f"📅 {datetime.now().strftime('%Y-%m-%d %H:%M')}\n")
        
        valid_results = [r for r in results if r is not None]
        
        if not valid_results:
            print("❌ Keine Analyse-Ergebnisse verfügbar\n")
            print("=" * 70)
            return
        
        for result in valid_results:
            print(f"💰 {result['coin']}")
            print(f"   Preis: {result['price']:.2f} EUR")
            print(f"   Score: {result['score']}/7")
            print(f"   Empfehlung: {result['recommendation']}\n")
            
            print("   Indikatoren:")
            for signal in result['signals']:
                print(f"   {signal}")
            
            print()
        
        print("=" * 70)


def main():
    """Hauptprogramm"""
    print("📊 Danny's Buy Signal Analyzer\n")
    
    analyzer = BuySignalAnalyzer()
    
    coins = ['BTC', 'ETH', 'SOL', 'XRP']
    results = []
    
    for coin in coins:
        print(f"🔄 Analysiere {coin}...")
        result = analyzer.analyze_coin(coin)
        if result:
            results.append(result)
    
    print()
    analyzer.print_signal_report(results)


if __name__ == "__main__":
    main()
