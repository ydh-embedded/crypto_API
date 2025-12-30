#!/usr/bin/env fish

# Farben für bessere Lesbarkeit
set -l GREEN '\033[0;32m'
set -l RED '\033[0;31m'
set -l YELLOW '\033[1;33m'
set -l BLUE '\033[0;34m'
set -l CYAN '\033[0;36m'
set -l NC '\033[0m' # No Color

# Zähler für Fehler
set -l error_count 0
set -l warning_count 0

function print_header
    echo ""
    echo -e "$BLUE━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━$NC"
    echo -e "$BLUE$argv$NC"
    echo -e "$BLUE━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━$NC"
end

function print_ok
    echo -e "$GREEN✅ $argv$NC"
end

function print_error
    echo -e "$RED❌ $argv$NC"
    set error_count (math $error_count + 1)
end

function print_warning
    echo -e "$YELLOW⚠️  $argv$NC"
    set warning_count (math $warning_count + 1)
end

function print_info
    echo -e "$BLUE ℹ️  $argv$NC"
end

function print_section
    echo -e "$CYAN▶ $argv$NC"
end

# ============================================================================
# TELEGRAM TEST FUNKTION
# ============================================================================

function test_telegram_message
    echo ""
    print_section "Test-Nachricht senden"
    
    if test -f .env -a -f telegram_alerts.py -a -f test_telegram.py
        echo "   Sende Test-Nachricht an Telegram..."
        
        # Führe test_telegram.py aus
        set -l test_result (venv/bin/python3 test_telegram.py 2>&1)
        
        if string match -q "ERFOLG" $test_result
            print_ok "Test-Nachricht erfolgreich gesendet! ✅"
            echo "   Überprüfe deinen Telegram Chat"
        else
            print_error "Test-Nachricht konnte nicht gesendet werden!"
            echo "   Fehler: $test_result"
        end
    else
        print_warning "Kann Test-Nachricht nicht senden (telegram_alerts.py, test_telegram.py oder .env fehlt)"
    end
end

# ============================================================================
# HAUPTPRÜFUNGEN
# ============================================================================

clear
echo ""
echo -e "$BLUE🔍 Crypto Portfolio Automation - Erweiterte Diagnose$NC"
echo -e "$BLUE$(date '+%Y-%m-%d %H:%M:%S')$NC"
echo ""

# 1. VERZEICHNIS & DATEIEN
# ============================================================================
print_header "1️⃣  VERZEICHNIS & DATEIEN"

echo ""
echo "📁 Aktuelles Verzeichnis:"
set -l current_dir (pwd)
echo "   $current_dir"

echo ""
echo "📋 Erforderliche Dateien:"

for file in portfolio_tracker.py buy_signal_analyzer.py rebalancing_analyzer.py telegram_alerts.py automation.py
    if test -f $file
        print_ok "$file existiert"
    else
        print_error "$file FEHLT!"
    end
end

echo ""
echo "⚙️  Konfigurationsdateien:"

if test -f portfolio_config.json
    print_ok "portfolio_config.json existiert"
    if python3 -m json.tool portfolio_config.json > /dev/null 2>&1
        print_ok "portfolio_config.json ist gültiges JSON"
    else
        print_error "portfolio_config.json hat JSON-Fehler!"
    end
else
    print_error "portfolio_config.json FEHLT!"
end

if test -f .env
    print_ok ".env existiert"
    if grep -q "TELEGRAM_BOT_TOKEN" .env
        print_ok "TELEGRAM_BOT_TOKEN gesetzt"
    else
        print_error "TELEGRAM_BOT_TOKEN nicht in .env!"
    end
    if grep -q "TELEGRAM_CHAT_ID" .env
        print_ok "TELEGRAM_CHAT_ID gesetzt"
    else
        print_error "TELEGRAM_CHAT_ID nicht in .env!"
    end
else
    print_error ".env FEHLT!"
end

if test -f requirements.txt
    print_ok "requirements.txt existiert"
else
    print_warning "requirements.txt nicht gefunden"
end

# 2. VIRTUAL ENVIRONMENT - ERWEITERT
# ============================================================================
print_header "2️⃣  VIRTUAL ENVIRONMENT (ERWEITERT)"

echo ""
print_section "Basis-Informationen"

if test -d venv
    print_ok "venv-Verzeichnis existiert"
    
    set -l venv_size (du -sh venv 2>/dev/null | awk '{print $1}')
    echo "   Größe: $venv_size"
    
    set -l python_version (venv/bin/python3 --version 2>&1)
    echo "   Python: $python_version"
    
    set -l python_path (venv/bin/python3 -c "import sys; print(sys.executable)" 2>/dev/null)
    echo "   Pfad: $python_path"
    
    set -l pip_version (venv/bin/pip --version 2>&1)
    echo "   pip: $pip_version"
    
    set -l site_packages_size (du -sh venv/lib/python*/site-packages 2>/dev/null | awk '{print $1}')
    echo "   site-packages: $site_packages_size"
    
    set -l pkg_count (venv/bin/pip list 2>/dev/null | wc -l)
    echo "   Pakete installiert: $pkg_count"
    
    echo ""
    print_section "Aktivierungsstatus"
    
    if string match -q "*venv*" $VIRTUAL_ENV
        print_ok "venv ist AKTIV"
        echo "   VIRTUAL_ENV: $VIRTUAL_ENV"
    else
        print_warning "venv ist NICHT aktiv"
        echo "   VIRTUAL_ENV: (nicht gesetzt)"
        echo "   Aktiviere mit: source venv/bin/activate.fish"
    end
    
    echo ""
    print_section "venv-Verzeichnisstruktur"
    
    set -l checks \
        "bin/python3:Python Interpreter" \
        "bin/pip:pip Package Manager" \
        "bin/activate.fish:Fish Activation Script" \
        "lib:Library Directory" \
        "include:Include Directory" \
        "pyvenv.cfg:Configuration File"
    
    for check in $checks
        set -l path (echo $check | cut -d':' -f1)
        set -l name (echo $check | cut -d':' -f2)
        
        if test -e "venv/$path"
            print_ok "$name vorhanden"
        else
            print_error "$name FEHLT!"
        end
    end
    
    echo ""
    print_section "Python sys.path"
    
    venv/bin/python3 -c "import sys; [print(f'   {i+1}. {p}') for i, p in enumerate(sys.path[:6])]"
    
    echo ""
    print_section "venv Konfiguration (pyvenv.cfg)"
    
    if test -f venv/pyvenv.cfg
        cat venv/pyvenv.cfg | sed 's/^/   /'
    else
        print_warning "pyvenv.cfg nicht gefunden"
    end
    
    echo ""
    print_section "Umgebungsvariablen"
    
    echo "   PYTHONHOME: (nicht gesetzt)"
    echo "   PYTHONPATH: (nicht gesetzt)"
    echo "   VIRTUAL_ENV: $VIRTUAL_ENV"
    
    echo ""
    print_section "venv Berechtigungen"
    
    if test -x venv/bin/python3
        print_ok "python3 ist ausführbar"
    else
        print_error "python3 ist NICHT ausführbar!"
    end
    
    if test -x venv/bin/pip
        print_ok "pip ist ausführbar"
    else
        print_error "pip ist NICHT ausführbar!"
    end
    
else
    print_error "venv-Verzeichnis FEHLT!"
    echo "   Erstelle mit: python3 -m venv venv"
end

# 3. DEPENDENCIES - DETAILLIERT
# ============================================================================
print_header "3️⃣  PYTHON DEPENDENCIES (DETAILLIERT)"

echo ""
print_section "Erforderliche Pakete"

set -l required_packages apscheduler krakenex requests pandas python-telegram-bot python-dotenv

for package in $required_packages
    set -l installed (venv/bin/pip list 2>/dev/null | grep -i "^$package" | awk '{print $2}')
    
    if test -n "$installed"
        print_ok "$package ($installed)"
    else
        print_error "$package NICHT INSTALLIERT!"
    end
end

echo ""
print_section "Alle installierten Pakete (Top 15)"

venv/bin/pip list 2>/dev/null | tail -n +3 | head -15 | sed 's/^/   /'

# 4. AUTOMATION PROZESS - DETAILLIERT
# ============================================================================
print_header "4️⃣  AUTOMATION PROZESS (DETAILLIERT)"

echo ""
print_section "Prozess-Status"

set -l pid (pgrep -f "automation.py" 2>/dev/null)

if test -n "$pid"
    print_ok "automation.py läuft (PID: $pid)"
    
    set -l ps_info (ps aux | grep $pid | grep -v grep)
    if test -n "$ps_info"
        echo "   Details:"
        echo "   $ps_info" | awk '{print "   User: " $1 " | CPU: " $3 "% | Memory: " $4 "% | Uptime: " $9 " " $10}'
    end
    
    set -l proc_exe (readlink /proc/$pid/exe 2>/dev/null)
    if string match -q "*venv*" $proc_exe
        print_ok "Verwendet venv-Python"
    else
        print_warning "Könnte System-Python verwenden"
    end
    
    echo ""
    print_section "Speichernutzung"
    ps aux | grep $pid | grep -v grep | awk '{print "   RSS: " $6 " KB | VSZ: " $5 " KB"}'
    
else
    print_error "automation.py läuft NICHT!"
    echo "   Starte mit: venv/bin/python3 automation.py"
end

# 5. TELEGRAM BOT - DETAILLIERT + TEST
# ============================================================================
print_header "5️⃣  TELEGRAM BOT KONFIGURATION (DETAILLIERT)"

echo ""
print_section "Bot-Status"

if test -f .env
    set -l token (grep "TELEGRAM_BOT_TOKEN" .env | cut -d'=' -f2)
    set -l chat_id (grep "TELEGRAM_CHAT_ID" .env | cut -d'=' -f2)
    
    if test -n "$token"
        if string match -q "*:*" $token
            print_ok "Bot-Token Format gültig"
            echo "   Token: $(string sub -l 20 $token)..."
            echo "   Länge: $(string length $token) Zeichen"
        else
            print_error "Bot-Token Format ungültig!"
        end
    else
        print_error "Bot-Token nicht gesetzt!"
    end
    
    if test -n "$chat_id"
        print_ok "Chat-ID: $chat_id"
        echo "   Länge: $(string length $chat_id) Zeichen"
    else
        print_error "Chat-ID nicht gesetzt!"
    end
else
    print_error ".env nicht vorhanden!"
end

# TEST-NACHRICHT
test_telegram_message

# 6. LOGS - ERWEITERT
# ============================================================================
print_header "6️⃣  LOGS & FEHLER (ERWEITERT)"

echo ""
print_section "Log-Datei Status"

if test -f /tmp/crypto_automation.log
    set -l log_size (du -h /tmp/crypto_automation.log | awk '{print $1}')
    set -l log_lines (wc -l < /tmp/crypto_automation.log)
    print_ok "Log-Datei existiert"
    echo "   Größe: $log_size"
    echo "   Zeilen: $log_lines"
    echo "   Pfad: /tmp/crypto_automation.log"
    
    echo ""
    print_section "Letzte 15 Log-Einträge"
    echo "   ─────────────────────────────────────────"
    tail -15 /tmp/crypto_automation.log | sed 's/^/   /'
    
    echo ""
    print_section "Fehleranalyse"
    
    set -l error_lines (grep -c "ERROR" /tmp/crypto_automation.log 2>/dev/null)
    set -l warning_lines (grep -c "WARNING" /tmp/crypto_automation.log 2>/dev/null)
    set -l info_lines (grep -c "INFO" /tmp/crypto_automation.log 2>/dev/null)
    
    echo "   ERROR-Einträge: $error_lines"
    echo "   WARNING-Einträge: $warning_lines"
    echo "   INFO-Einträge: $info_lines"
    
    if test $error_lines -gt 0
        print_warning "Es gibt $error_lines ERROR-Einträge!"
        echo "   Letzte Fehler:"
        grep "ERROR" /tmp/crypto_automation.log | tail -5 | sed 's/^/   /'
    else
        print_ok "Keine Fehler in den Logs"
    end
    
else
    print_warning "Log-Datei nicht vorhanden (wird beim Start erstellt)"
end

# 7. NETZWERK & API
# ============================================================================
print_header "7️⃣  NETZWERK & API VERBINDUNG"

echo ""
print_section "Verbindungsprüfung"

if ping -c 1 8.8.8.8 > /dev/null 2>&1
    print_ok "Internet-Verbindung aktiv"
else
    print_error "Keine Internet-Verbindung!"
end

echo ""
print_section "API-Verfügbarkeit"

if curl -s -I https://api.kraken.com/0/public/Time > /dev/null 2>&1
    print_ok "Kraken API erreichbar"
else
    print_error "Kraken API nicht erreichbar!"
end

if curl -s -I https://api.telegram.org > /dev/null 2>&1
    print_ok "Telegram API erreichbar"
else
    print_error "Telegram API nicht erreichbar!"
end

# 8. PYTHON SYNTAX CHECK
# ============================================================================
print_header "8️⃣  PYTHON SYNTAX CHECK"

echo ""
print_section "Python-Dateien überprüfen"

for file in portfolio_tracker.py buy_signal_analyzer.py rebalancing_analyzer.py telegram_alerts.py automation.py
    if test -f $file
        if python3 -m py_compile $file 2>/dev/null
            print_ok "$file - Syntax OK"
        else
            print_error "$file - Syntax-Fehler!"
            python3 -m py_compile $file 2>&1 | sed 's/^/   /'
        end
    end
end

# 9. SPEICHER & RESSOURCEN
# ============================================================================
print_header "9️⃣  SPEICHER & RESSOURCEN"

echo ""
print_section "System-Ressourcen"

set -l mem_total (free -h | grep "Mem:" | awk '{print $2}')
set -l mem_used (free -h | grep "Mem:" | awk '{print $3}')
set -l mem_percent (free | grep "Mem:" | awk '{printf "%.1f", ($3/$2)*100}')
echo "   Speicher: $mem_used / $mem_total ($mem_percent%)"

set -l disk_usage (df -h . | tail -1 | awk '{print $3 " / " $2 " (" $5 ")"}')
echo "   Festplatte: $disk_usage"

set -l cpu_count (nproc)
echo "   CPU-Kerne: $cpu_count"

# 10. ZUSAMMENFASSUNG
# ============================================================================
print_header "📊 ZUSAMMENFASSUNG"

echo ""
echo "Fehler: $error_count"
echo "Warnungen: $warning_count"

if test $error_count -eq 0
    if test $warning_count -eq 0
        print_ok "ALLES PERFEKT! ✨"
        echo ""
        echo "Deine Automation sollte problemlos laufen!"
    else
        print_ok "LÄUFT, aber mit kleinen Warnungen"
        echo ""
        echo "Überprüfe die Warnungen oben!"
    end
else
    print_error "ES GIBT FEHLER!"
    echo ""
    echo "Überprüfe die Fehler oben und behebe sie!"
end

echo ""
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo ""

# 11. SCHNELLE BEFEHLE
# ============================================================================
print_header "🚀 SCHNELLE BEFEHLE"

echo ""
echo "Wenn automation.py nicht läuft:"
echo "   venv/bin/python3 automation.py"
echo ""
echo "Logs anschauen:"
echo "   tail -f /tmp/crypto_automation.log"
echo ""
echo "Prozess beenden:"
echo "   pkill -f automation.py"
echo ""
echo "venv neu erstellen:"
echo "   rm -rf venv && python3 -m venv venv && venv/bin/pip install -r requirements.txt"
echo ""
echo "Test-Nachricht senden:"
echo "   ./check_with_test.fish"
echo ""
