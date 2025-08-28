# Auto-Sync Development Workflow*

This guide helps you sync code changes near-instantaneously between your personal computer (with Claude access) and work computer (security-restricted) for seamless development.

## Problem Statement
- **Personal Computer**: Has Claude access for code assistance, but limited testing environment
- **Work Computer**: Has full development/testing environment, but no Claude access
- **Current Issue**: Manual copy/paste between computers is tedious and error-prone
- **Goal**: Near-instantaneous sync of code changes between both machines

## Solution Overview
Use Git with automated scripts for real-time synchronization between computers.

---

## 🚀 Option 1: Git + Auto-Sync Scripts (FASTEST)

### Personal Computer Setup (Auto-Push)

**Create `auto_sync.bat`:**
```batch
@echo off
echo Starting Auto-Sync Mode for Personal Computer
echo ============================================
echo This will automatically push changes every 30 seconds
echo Press Ctrl+C to stop
echo.

:loop
git add .
git diff --quiet && git diff --staged --quiet || (
    echo [%date% %time:~0,8%] Changes detected - syncing...
    git commit -m "Auto-sync: %date% %time:~0,5%"
    git push
    echo [%date% %time:~0,8%] ✓ Synced to work computer
    echo.
)
timeout /t 30 /nobreak > nul
goto loop
```

### Work Computer Setup (Auto-Pull)

**Create `auto_pull.bat`:**
```batch
@echo off
echo Starting Auto-Pull Mode for Work Computer
echo ========================================
echo This will automatically pull changes every 30 seconds
echo Press Ctrl+C to stop
echo.

:loop
git pull --rebase > temp_output.txt 2>&1
findstr /C:"Already up to date" temp_output.txt > nul
if %errorlevel% equ 0 (
    echo [%time:~0,8%] No updates
) else (
    echo [%date% %time:~0,8%] ✓ Code updated from personal computer
    type temp_output.txt
    echo.
)
del temp_output.txt
timeout /t 30 /nobreak > nul
goto loop
```

---

## ⚡ Option 2: File Watcher + Git (INSTANT)

### Personal Computer Setup (Instant Sync)

**Install Python watchdog:**
```bash
pip install watchdog
```

**Create `watch_sync.py`:**
```python
import time
import subprocess
import os
from datetime import datetime
from watchdog.observers import Observer
from watchdog.events import FileSystemEventHandler

class GitSyncHandler(FileSystemEventHandler):
    def __init__(self):
        self.last_sync = 0
        
    def on_modified(self, event):
        # Avoid syncing too frequently (debounce)
        current_time = time.time()
        if current_time - self.last_sync < 2:  # 2 second minimum between syncs
            return
            
        if not event.is_directory:
            # Only sync relevant files
            relevant_extensions = ['.cpp', '.py', '.md', '.ini', '.h', '.ino', '.bat']
            if any(event.src_path.endswith(ext) for ext in relevant_extensions):
                print(f"[{datetime.now().strftime('%H:%M:%S')}] File changed: {os.path.basename(event.src_path)}")
                
                try:
                    subprocess.run(['git', 'add', '.'], check=True, capture_output=True)
                    result = subprocess.run(['git', 'commit', '-m', 
                                           f'Auto: {os.path.basename(event.src_path)} modified at {datetime.now().strftime("%H:%M:%S")}'], 
                                          check=True, capture_output=True)
                    subprocess.run(['git', 'push'], check=True, capture_output=True)
                    print(f"[{datetime.now().strftime('%H:%M:%S')}] ✓ Synced to work computer!")
                    self.last_sync = current_time
                except subprocess.CalledProcessError:
                    print(f"[{datetime.now().strftime('%H:%M:%S')}] No changes to sync")

def main():
    print("🚀 File Watcher Auto-Sync Started")
    print("=================================")
    print("Monitoring for file changes...")
    print("Relevant files: .cpp, .py, .md, .ini, .h, .ino, .bat")
    print("Press Ctrl+C to stop")
    print()
    
    event_handler = GitSyncHandler()
    observer = Observer()
    observer.schedule(event_handler, path='.', recursive=True)
    observer.start()
    
    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        observer.stop()
        print("\n🛑 File watcher stopped")
    observer.join()

if __name__ == "__main__":
    main()
```

**Run with:** `python watch_sync.py`

---

## 🏆 Option 3: Hybrid Development Mode (RECOMMENDED)

### Personal Computer - Development Mode

**Create `start_dev_mode.bat`:**
```batch
@echo off
title Development Mode - Personal Computer
color 0A
echo.
echo  ██████╗ ███████╗██╗   ██╗    ███╗   ███╗ ██████╗ ██████╗ ███████╗
echo  ██╔══██╗██╔════╝██║   ██║    ████╗ ████║██╔═══██╗██╔══██╗██╔════╝
echo  ██║  ██║█████╗  ██║   ██║    ██╔████╔██║██║   ██║██║  ██║█████╗  
echo  ██║  ██║██╔══╝  ╚██╗ ██╔╝    ██║╚██╔╝██║██║   ██║██║  ██║██╔══╝  
echo  ██████╔╝███████╗ ╚████╔╝     ██║ ╚═╝ ██║╚██████╔╝██████╔╝███████╗
echo  ╚═════╝ ╚══════╝  ╚═══╝      ╚═╝     ╚═╝ ╚═════╝ ╚═════╝ ╚══════╝
echo.
echo Starting Personal Computer Development Mode
echo ==========================================
echo.
echo Options:
echo [1] File Watcher Mode (Instant sync on save)
echo [2] Timer Mode (Sync every 30 seconds)
echo [3] Manual Mode (Sync only when you press Enter)
echo.
set /p choice="Choose mode (1-3): "

if "%choice%"=="1" (
    echo Starting File Watcher Mode...
    python watch_sync.py
) else if "%choice%"=="2" (
    call auto_sync.bat
) else if "%choice%"=="3" (
    echo Manual Mode: Press Enter after making changes to sync
    :manual_loop
    pause
    git add .
    git commit -m "Manual sync: %date% %time:~0,5%"
    git push
    echo ✓ Synced! Press Enter to sync again, or Ctrl+C to exit
    goto manual_loop
) else (
    echo Invalid choice. Exiting.
    pause
)
```

### Work Computer - Sync Mode

**Create `start_work_mode.bat`:**
```batch
@echo off
title Work Mode - Pulling Updates
color 0B
echo.
echo  ██╗    ██╗ ██████╗ ██████╗ ██╗  ██╗    ███╗   ███╗ ██████╗ ██████╗ ███████╗
echo  ██║    ██║██╔═══██╗██╔══██╗██║ ██╔╝    ████╗ ████║██╔═══██╗██╔══██╗██╔════╝
echo  ██║ █╗ ██║██║   ██║██████╔╝█████╔╝     ██╔████╔██║██║   ██║██║  ██║█████╗  
echo  ██║███╗██║██║   ██║██╔══██╗██╔═██╗     ██║╚██╔╝██║██║   ██║██║  ██║██╔══╝  
echo  ╚███╔███╔╝╚██████╔╝██║  ██║██║  ██╗    ██║ ╚═╝ ██║╚██████╔╝██████╔╝███████╗
echo   ╚══╝╚══╝  ╚═════╝ ╚═╝  ╚═╝╚═╝  ╚═╝    ╚═╝     ╚═╝ ╚═════╝ ╚═════╝ ╚══════╝
echo.
echo Starting Work Computer Sync Mode
echo ================================
echo Monitoring for updates from personal computer...
echo Press Ctrl+C to stop
echo.

:loop
git pull --rebase > temp_output.txt 2>&1
findstr /C:"Already up to date" temp_output.txt > nul
if %errorlevel% equ 0 (
    echo [%time:~0,8%] Monitoring... (No updates)
) else (
    echo.
    echo ===============================================
    echo [%date% %time:~0,8%] 🚀 NEW CODE FROM PERSONAL COMPUTER!
    echo ===============================================
    type temp_output.txt
    echo.
    echo ✓ Ready to test updated code!
    echo ===============================================
    echo.
)
del temp_output.txt
timeout /t 10 /nobreak > nul
goto loop
```

---

## 📋 Setup Instructions

### Initial Setup (One Time)

1. **Initialize Git repository** (if not already done):
   ```bash
   git init
   git add .
   git commit -m "Initial commit"
   git remote add origin https://github.com/yourusername/your-repo.git
   git push -u origin main
   ```

2. **Clone repository on work computer**:
   ```bash
   git clone https://github.com/yourusername/your-repo.git
   ```

3. **Place scripts in project root** on both computers

### Daily Workflow

#### Personal Computer (with Claude):
1. Open terminal in project directory
2. Run `start_dev_mode.bat`
3. Choose your preferred sync mode
4. Edit code with Claude assistance
5. Changes automatically sync to work computer

#### Work Computer:
1. Open terminal in project directory  
2. Run `start_work_mode.bat`
3. Monitor for updates
4. Test code as it arrives
5. Provide feedback via Git commits if needed

---

## 🔧 Troubleshooting

### Common Issues and Solutions

**Problem: "Git push failed"**
```bash
# Solution: Pull first, then push
git pull --rebase
git push
```

**Problem: "Merge conflicts"**
```bash
# Solution: Reset to remote version
git fetch origin
git reset --hard origin/main
```

**Problem: "Too many commits"**
```bash
# Solution: Squash commits periodically
git rebase -i HEAD~10  # Squash last 10 commits
```

**Problem: "Scripts not working"**
- Ensure Git is in PATH
- Run scripts as Administrator if needed
- Check file permissions

### Performance Tips

- **Exclude large files**: Add to `.gitignore`:
  ```
  *.exe
  *.dll
  .pio/
  node_modules/
  __pycache__/
  ```

- **Optimize sync frequency**: 
  - Use File Watcher for instant sync during active coding
  - Use Timer Mode for background monitoring
  - Use Manual Mode for controlled updates

---

## 🚀 Advanced Features

### Custom Sync Filters
Edit `watch_sync.py` to only sync specific file types:
```python
# Only sync Arduino and Python files
relevant_extensions = ['.cpp', '.ino', '.py']
```

### Notification System
Add Windows notifications to sync scripts:
```batch
# Add to sync scripts
powershell -Command "& {Add-Type -AssemblyName System.Windows.Forms; [System.Windows.Forms.MessageBox]::Show('Code synced successfully!', 'Auto-Sync')}"
```

### Branch-Based Development
Use different branches for different features:
```bash
# Personal computer
git checkout -b new-feature
# Work on feature with Claude
git push origin new-feature

# Work computer  
git checkout new-feature
# Test feature
git checkout main
git merge new-feature  # If tests pass
```

---

## 🎯 Workflow Summary

**The Perfect Development Loop:**

1. **Personal Computer**: 
   - Use Claude to generate/edit code
   - File watcher detects changes
   - Auto-commits and pushes to Git
   
2. **Work Computer**:
   - Auto-pulls updates every 10 seconds
   - Immediately test new code
   - Push results/feedback back
   
3. **Feedback Loop**:
   - Results flow back to personal computer
   - Claude helps fix issues based on test results
   - Cycle continues seamlessly

**Result: Near-real-time collaboration between Claude (personal) and testing environment (work)!**