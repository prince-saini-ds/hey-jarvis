import os
import subprocess
import logging
import sys
import asyncio
import random
import pyttsx3
from fuzzywuzzy import process

# Voice Engine Setup
engine = pyttsx3.init()
engine.setProperty('rate', 150)
engine.setProperty('voice', engine.getProperty('voices')[1].id)  # Choose voice index

# Bounce Prompts
success_lines = [
    "Prince Sir , kaam ho gaya. Execution successful.",
    "System task complete kar chuka hai.",
    "Done. Protocols executed perfectly.",
    "Task khatam. Interface stable hai.",
    "App ya file open kar diya gaya hai — proceed kar सकते हैं."
]

fail_lines = [
    "Prince Sir , lagta hai system ne command samajhne se inkaar kar diya.",
    "Hmm... ye thoda glitchy tha. Retry karें?",
    "Command failed. Shayad koi system mismatch ho गया है.",
    "Sorry Prince Sir, kuch modules respond नहीं कर रहे हैं.",
    "Task execute नहीं हुआ. मुझे troubleshoot karna पड़ेगा."
]

# Logging
sys.stdout.reconfigure(encoding='utf-8')
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

try:
    from livekit.agents import function_tool
except ImportError:
    def function_tool(func): 
        return func

try:
    import win32gui
    import win32con
except ImportError:
    win32gui = None
    win32con = None

try:
    import pygetwindow as gw
except ImportError:
    gw = None

# App command map
APP_MAPPINGS = {
    "notepad": "notepad",
    "calculator": "calc",
    "chrome":"C:\\Program Files\\Google\\Chrome\\Application",
    "vlc": "C:\\Program Files\\VideoLAN\\VLC\\vlc.exe",
    "command prompt": "cmd",
    "control panel": "control",
    "settings": "start ms-settings:",
    "paint": "mspaint",
    "vs code": "C:\\Users\\gaura\\AppData\\Local\\Programs\\Microsoft VS Code\\Code.exe",
    "postman": "C:\\Users\\gaura\\AppData\\Local\\Postman\\Postman.exe",
    "gta 5": "C:\\Program Files (x86)\\Rockstar Games\\Grand Theft Auto V\\gta5.exe",
}

# Focus utility
async def focus_window(title_keyword: str) -> bool:
    if not gw:
        logger.warning("⚠ pygetwindow missing")
        return False
    await asyncio.sleep(1.5)
    title_keyword = title_keyword.lower().strip()
    for window in gw.getAllWindows():
        if title_keyword in window.title.lower():
            if window.isMinimized:
                window.restore()
            window.activate()
            return True
    return False

# Index file/folder system
async def index_items(base_dirs):
    item_index = []
    for base_dir in base_dirs:
        for root, dirs, files in os.walk(base_dir):
            for d in dirs:
                item_index.append({"name": d, "path": os.path.join(root, d), "type": "folder"})
            for f in files:
                item_index.append({"name": f, "path": os.path.join(root, f), "type": "file"})
    logger.info(f"✅ Indexed {len(item_index)} items.")
    return item_index

async def search_item(query, index, item_type):
    filtered = [item for item in index if item["type"] == item_type]
    choices = [item["name"] for item in filtered]
    if not choices:
        return None
    best_match, score = process.extractOne(query, choices)
    logger.info(f"🔍 Matched '{query}' to '{best_match}' with score {score}")
    if score > 70:
        for item in filtered:
            if item["name"] == best_match:
                return item
    return None

# File/folder actions
async def open_folder(path):
    try:
        os.startfile(path)
        await focus_window(os.path.basename(path))
        engine.say(random.choice(success_lines))
    except Exception as e:
        logger.error(f"❌ फ़ोल्डर open में error: {e}")
        engine.say(random.choice(fail_lines))
    engine.runAndWait()

async def play_file(path):
    try:
        os.startfile(path)
        await focus_window(os.path.basename(path))
        engine.say(random.choice(success_lines))
    except Exception as e:
        logger.error(f"❌ फ़ाइल play में error: {e}")
        engine.say(random.choice(fail_lines))
    engine.runAndWait()

async def create_folder(path):
    try:
        os.makedirs(path, exist_ok=True)
        return f"✅ Folder create हो गया: {path}"
    except Exception as e:
        return f"❌ फ़ोल्डर बनाने में समस्या: {e}"

async def rename_item(old_path, new_path):
    try:
        os.rename(old_path, new_path)
        return f"✅ नाम बदलकर {new_path} कर दिया गया।"
    except Exception as e:
        return f"❌ नाम बदलना विफल: {e}"

async def delete_item(path):
    try:
        if os.path.isdir(path):
            os.rmdir(path)
        else:
            os.remove(path)
        return f"🗑️ Deleted: {path}"
    except Exception as e:
        return f"❌ Delete विफल: {e}"

# Open Application
@function_tool
async def open(app_title: str) -> str:
    app_title = app_title.lower().strip()
    app_command = APP_MAPPINGS.get(app_title, app_title)
    try:
        await asyncio.create_subprocess_shell(f'start "" "{app_command}"', shell=True)
        focused = await focus_window(app_title)
        engine.say(random.choice(success_lines))
        engine.runAndWait()
        return f"🚀 {app_title} launch किया गया।"
    except Exception as e:
        engine.say(random.choice(fail_lines))
        engine.runAndWait()
        return f"❌ {app_title} launch में error: {e}"

# Close Window
@function_tool
async def close(window_title: str) -> str:
    if not win32gui:
        return "❌ win32gui module missing"

    def enumHandler(hwnd, _):
        if win32gui.IsWindowVisible(hwnd):
            if window_title.lower() in win32gui.GetWindowText(hwnd).lower():
                win32gui.PostMessage(hwnd, win32con.WM_CLOSE, 0, 0)

    win32gui.EnumWindows(enumHandler, None)
    return f"❌ Window बंद कर दी गई: {window_title}"

# Smart file/folder logic
@function_tool
async def folder_file(command: str) -> str:
    folders_to_index = ["D:/"]
    index = await index_items(folders_to_index)
    command_lower = command.lower()

    if "create folder" in command_lower:
        folder_name = command.replace("create folder", "").strip()
        path = os.path.join("D:/", folder_name)
        return await create_folder(path)

    if "rename" in command_lower:
        parts = command_lower.replace("rename", "").strip().split("to")
        if len(parts) == 2:
            old_name = parts[0].strip()
            new_name = parts[1].strip()
            item = await search_item(old_name, index, "folder")
            if item:
                new_path = os.path.join(os.path.dirname(item["path"]), new_name)
                return await rename_item(item["path"], new_path)
        return "❌ Rename command valid नहीं है।"

    if "delete" in command_lower:
        item = await search_item(command, index, "folder") or await search_item(command, index, "file")
        if item:
            return await delete_item(item["path"])
        return "❌ Delete item नहीं मिला।"

    if "folder" in command_lower or "open folder" in command_lower:
        item = await search_item(command, index, "folder")
        if item:
            await open_folder(item["path"])
            return f"✅ Folder opened: {item['name']}"
        return "❌ Folder नहीं मिला।"

    item = await search_item(command, index, "file")
    if item:
        await play_file(item["path"])
        return f"✅ File opened: {item['name']}"

    return "⚠ कोई match नहीं मिला।"
