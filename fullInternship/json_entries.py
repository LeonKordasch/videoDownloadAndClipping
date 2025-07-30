import json

METADATA_FILE = "./downloaded_videos.json"

with open(METADATA_FILE, "r") as f:
    metadata = json.load(f)

# Nur eindeutige IDs zählen
unique_ids = {entry["id"] for entry in metadata}

print(f"Anzahl eindeutiger Video-IDs: {len(unique_ids)}")