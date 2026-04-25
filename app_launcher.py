import os
import subprocess
import webbrowser
import shutil
from pathlib import Path

# === WEB APPS ===
def open_youtube(): webbrowser.open("https://www.youtube.com")
def open_gmail(): webbrowser.open("https://mail.google.com")
def open_whatsapp_web(): webbrowser.open("https://web.whatsapp.com")
def open_google(): webbrowser.open("https://www.google.com")
def open_facebook(): webbrowser.open("https://www.facebook.com")
def open_instagram(): webbrowser.open("https://www.instagram.com")

# === PC APPS (DYNAMIC SCAN) ===
def open_chrome():
    chrome_path = shutil.which("chrome") or "C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe"
    if os.path.exists(chrome_path):
        os.startfile(chrome_path)
    else:
        webbrowser.open("https://www.google.com/chrome")

def open_vscode():
    vscode_path = shutil.which("code") or str(Path.home() / "AppData/Local/Programs/Microsoft VS Code/Code.exe")
    if os.path.exists(vscode_path):
        os.startfile(vscode_path)
    else:
        print("VS Code not found.")

def open_notepad():
    subprocess.Popen(["notepad.exe"])

def open_calculator():
    subprocess.Popen(["calc.exe"])

def open_cmd():
    subprocess.Popen(["cmd"])

def open_explorer():
    subprocess.Popen(["explorer"])

def open_paint():
    subprocess.Popen(["mspaint"])

def open_task_manager():
    subprocess.Popen(["taskmgr"])

def open_settings():
    subprocess.Popen(["start", "ms-settings:"], shell=True)

# === Helper: Generic Opener ===
def open_custom_app(app_name):
    path = shutil.which(app_name)
    if path:
        subprocess.Popen([path])
    else:
        print(f"App '{app_name}' not found in PATH.")
