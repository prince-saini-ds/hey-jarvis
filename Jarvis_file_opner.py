import os
import subprocess
import logging
import sys
import asyncio
from fuzzywuzzy import process
from livekit.agents import function_tool

# Setup encoding and logger
sys.stdout.reconfigure(encoding='utf-8')
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# 1. Index files and folders
async def index_items(base_dirs):
    item_index = []
    for base_dir in base_dirs:
        for root, dirs, files in os.walk(base_dir):
            for d in dirs:
                item_index.append({
                    "name": d,
                    "path": os.path.join(root, d),
                    "type": "folder"
                })
            for f in files:
                item_index.append({
                    "name": f,
                    "path": os.path.join(root, f),
                    "type": "file"
                })
    logger.info(f"✅ Indexed {len(item_index)} items from {base_dirs}")
    return item_index

# 2. Fuzzy search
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

# 3. Open folder
async def open_folder(path):
    try:
        logger.info(f"📂 Opening folder: {path}")
        os.startfile(path) if os.name == 'nt' else subprocess.call(['xdg-open', path])
    except Exception as e:
        logger.error(f"❌ Error opening folder: {e}")

# 4. Open file
async def open_file(path):
    try:
        logger.info(f"📁 Opening file: {path}")
        os.startfile(path) if os.name == 'nt' else subprocess.call(['xdg-open', path])
    except Exception as e:
        logger.error(f"❌ Error opening file: {e}")

# 5. Handle command logic
async def handle_command(command, index):
    command_lower = command.lower()

    if "folder" in command_lower or "open folder" in command_lower:
        item = await search_item(command, index, "folder")
        if item:
            await open_folder(item["path"])
            return f"✅ Folder opened: {item['name']}"
        else:
            logger.warning("❌ Folder not found.")
            return "❌ Folder not found."

    item = await search_item(command, index, "file")
    if item:
        await open_file(item["path"])
        return f"✅ File opened: {item['name']}"
    else:
        logger.warning("❌ File not found.")
        return "❌ File not found."

# 6. Entry point with proper type hint for LiveKit
@function_tool
async def operate_comand(name: str) -> str:
    """
    Opens a file or folder by name using fuzzy search.

    Parameters:
    - name (str): Command like "play iron man" or "open downloads folder"

    Returns:
    - Result message (str)
    """
    folders_to_index = ["D:/","C:/"]
    logger.info("🔍 Indexing files and folders...")
    item_index = await index_items(folders_to_index)
    logger.info(f"✅ Indexed {len(item_index)} items.")

    command = name.strip()
    result = await handle_command(command, item_index)
    return result or "⚠ Nothing matched."
