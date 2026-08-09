import re

NET_FILE = "simulation/networks/chennai/gemini/network.net.xml"

# Exact classes the deployed SUMO doesn't recognize (from your error log)
UNSUPPORTED = ["container", "cable_car", "subway", "aircraft", "wheelchair", "scooter", "drone"]

with open(NET_FILE, "r", encoding="utf-8") as f:
    content = f.read()

def clean_class_list(match):
    attr_name = match.group(1)   # "allow" or "disallow"
    classes = match.group(2).split()
    cleaned = [c for c in classes if c not in UNSUPPORTED]
    return f'{attr_name}="{" ".join(cleaned)}"'

# Matches allow="..." and disallow="..." attributes
content = re.sub(r'(allow|disallow)="([^"]*)"', clean_class_list, content)

with open(NET_FILE, "w", encoding="utf-8") as f:
    f.write(content)

print("network.net.xml cleaned — unsupported vehicle classes removed.")