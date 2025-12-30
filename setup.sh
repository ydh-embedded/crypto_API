#!/bin/bash
#
# Danny's Crypto Portfolio Toolkit - Setup Script
# Installiert alle Dependencies und richtet das System ein
#

set -e

echo "🚀 Danny's Crypto Portfolio Toolkit - Setup"
echo "============================================"
echo ""

# Check Python Version
echo "📋 Checking Python version..."
python_version=$(python3 --version 2>&1 | awk '{print $2}')
echo "   Python version: $python_version"

# Install Python packages
echo ""
echo "📦 Installing Python dependencies..."
pip3 install --user --break-system-packages -r requirements.txt

# Create directories
echo ""
echo "📁 Creating directories..."
mkdir -p ~/crypto-toolkit
mkdir -p ~/crypto-toolkit/logs
mkdir -p ~/crypto-toolkit/data

# Copy files
echo ""
echo "📄 Copying files..."
cp portfolio_tracker.py ~/crypto-toolkit/
cp rebalancing_analyzer.py ~/crypto-toolkit/
cp buy_signal_analyzer.py ~/crypto-toolkit/
cp telegram_alerts.py ~/crypto-toolkit/
cp portfolio_config.json ~/crypto-toolkit/

# Set permissions
echo ""
echo "🔒 Setting permissions..."
chmod +x ~/crypto-toolkit/*.py
chmod 600 ~/crypto-toolkit/portfolio_config.json

echo ""
echo "✅ Setup complete!"
echo ""
echo "📝 Next steps:"
echo "   1. Edit config: nano ~/crypto-toolkit/portfolio_config.json"
echo "   2. Add your real positions (amounts, dates, prices)"
echo ""
echo "📊 Available tools:"
echo "   • portfolio_tracker.py      - Portfolio overview"
echo "   • rebalancing_analyzer.py   - Rebalancing recommendations"
echo "   • buy_signal_analyzer.py    - Buy signal analysis"
echo "   • telegram_alerts.py        - Telegram Bot for alerts"
echo ""
echo "🚀 Quick start:"
echo "   # Run portfolio tracker"
echo "   python3 ~/crypto-toolkit/portfolio_tracker.py"
echo ""
echo "   # Run Telegram Bot"
echo "   export TELEGRAM_BOT_TOKEN='your_token'"
echo "   export TELEGRAM_CHAT_ID='your_chat_id'"
echo "   python3 ~/crypto-toolkit/telegram_alerts.py"
echo ""
echo "🎯 Enjoy your crypto tracking! 🚀"
echo ""
echo "📱 Telegram Bot Commands:"
echo "   /portfolio - Show portfolio overview"
echo "   /signals - Show buy signals"
echo "   /rebalancing - Show rebalancing recommendations"
echo "   /help - Show help"
