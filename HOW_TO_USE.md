# How to Use Monitor Price Tracker

## Starting the Bot

```bash
python main.py
```

The bot will:
1. Run an initial scan immediately
2. Schedule scans every 30 minutes
3. Send Telegram notifications for deals

## Stopping the Bot

### Method 1: Ctrl+C (Recommended)
Press `Ctrl+C` in the terminal where the bot is running.

The bot will:
- Detect the signal
- Stop gracefully
- Exit cleanly

**Note:** You may need to press `Ctrl+C` once or twice. The first press sends the signal, and the bot should respond within 1-2 seconds.

### Method 2: Close Terminal (Windows)
If Ctrl+C doesn't work:
1. Simply close the terminal window
2. The process will terminate automatically

### Method 3: Task Manager (Windows)
If the bot is stuck:
1. Open Task Manager (`Ctrl+Shift+Esc`)
2. Find `python.exe` or `pythonw.exe`
3. Right-click → End Task

### Method 4: Kill Process (Alternative)
```bash
# Find the process
tasklist | findstr python

# Kill it (replace PID with actual process ID)
taskkill /PID <process_id> /F
```

## Current Configuration

- **Scan interval:** 30 minutes
- **Max price:** 3000 PLN
- **Target size:** 27" (±1.4" = 26.5"-28.4")
- **Panel type:** OLED/WOLED only
- **Min resolution:** 1440p or 4K

## Monitored Shops

1. **x-kom.pl** - Using Selenium (Cloudflare bypass)
2. **morele.net** - Using requests
3. **mediamarkt.pl** - Using Selenium (anti-bot bypass)
4. **allegro.pl** - Using Selenium (anti-bot bypass)

## Logs

Logs are saved to: `logs/monitor_tracker.log`

View live logs:
```bash
# Windows PowerShell
Get-Content -Path "logs\monitor_tracker.log" -Wait -Tail 50

# Windows CMD
tail -f logs\monitor_tracker.log
```

## Troubleshooting

### Bot won't stop with Ctrl+C
- Try pressing Ctrl+C 2-3 times rapidly
- Use Method 2 or 3 above
- The improved signal handling should now work better on Windows

### Bot crashes during scan
- Check logs for error details
- Ensure internet connection is stable
- Edge browser must be installed (for Selenium scrapers)

### No Telegram notifications
- Verify `.env` file has correct `TELEGRAM_BOT_TOKEN` and `TELEGRAM_CHAT_ID`
- Test Telegram bot separately
