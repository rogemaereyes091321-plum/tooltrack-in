"""ToolTrack workshop inventory and monitoring system.

Deploy with Streamlit Community Cloud using ``app.py`` as the main file.
Data is stored in ``tooltrack_data.json``. Demo logins use ``ToolTrack123!``.
"""

from __future__ import annotations

import csv
import base64
import binascii
import hashlib
import hmac
import io
import json
import re
import secrets
import threading
from datetime import date, datetime, timedelta
from pathlib import Path
from urllib.parse import urlparse


DATA_FILE = Path(__file__).with_name("tooltrack_data.json")
IMAGE_DIR = Path(__file__).with_name("tooltrack_images")
LOCK = threading.RLock()
PASSWORD_ITERATIONS = 310_000
DEMO_PASSWORD = "ToolTrack123!"

USERS = [
    {"id": "admin", "name": "Workshop Admin", "role": "admin", "email": "admin@tooltrack.local", "phone": "09170000001"},
    {"id": "juan", "name": "Juan dela Cruz", "role": "borrower", "email": "juan@tooltrack.local", "phone": "09170000002"},
    {"id": "maria", "name": "Maria Santos", "role": "borrower", "email": "maria@tooltrack.local", "phone": "09170000003"},
    {"id": "pedro", "name": "Pedro Reyes", "role": "borrower", "email": "pedro@tooltrack.local", "phone": "09170000004"},
    {"id": "ana", "name": "Ana Lim", "role": "borrower", "email": "ana@tooltrack.local", "phone": "09170000005"},
]

PHOTO_URLS = {
    "Hand tools": "https://images.unsplash.com/photo-1504148455328-c376907d081c?auto=format&fit=crop&w=800&q=80",
    "Power tools": "https://images.unsplash.com/photo-1581092160562-40aa08e78837?auto=format&fit=crop&w=800&q=80",
    "Shop equipment": "https://images.unsplash.com/photo-1581783898377-1c85bf937427?auto=format&fit=crop&w=800&q=80",
    "Measuring & marking": "https://images.unsplash.com/photo-1530124566582-a618bc2615dc?auto=format&fit=crop&w=800&q=80",
    "Safety equipment": "https://images.unsplash.com/photo-1581092334651-ddf26d9a09d0?auto=format&fit=crop&w=800&q=80",
}

TOOL_PICTURES = {
    "hammer": "🔨", "mallet": "🔨", "screwdriver": "🪛", "pliers": "🗜️",
    "wrench": "🔧", "allen": "🗝️", "hex key": "🗝️", "saw": "🪚",
    "chisel": "🪛", "hand plane": "🪵", "tape measure": "📏", "steel ruler": "📏",
    "combination square": "📐", "spirit level": "📐", "utility knife": "🔪",
    "cutter": "🔪", "file": "🪒", "rasp": "🪒", "clamp": "🗜️",
    "drill": "🛠️", "grinder": "⚙️", "circular saw": "🪚", "jigsaw": "🪚",
    "sander": "🪵", "planer": "🪵", "router": "🪛", "heat gun": "♨️",
    "impact driver": "⚡", "workbench": "🧰", "vise": "🗜️", "lathe": "⚙️",
    "welding": "🥽", "helmet": "⛑️", "compressor": "💨", "spray gun": "🎨",
    "tool cabinet": "🗄️", "storage rack": "🗄️", "pegboard": "🧰",
    "caliper": "📏", "multimeter": "📟", "marking gauge": "📐",
    "scriber": "✏️", "pencil": "✏️", "chalk line": "📏", "center punch": "📍",
    "face shield": "🛡️", "gloves": "🧤", "respirator": "😷", "dust masks": "😷",
    "ear muffs": "🎧", "ear plugs": "🎧", "safety shoes": "🥾", "first aid": "🧰",
    "fire extinguisher": "🧯", "apron": "🥼", "coveralls": "🥼",
    "extension cord": "🔌",
    "power strip": "🔌", "work light": "🔦", "lubricant": "🛢️", "fastener": "🔩",
    "adhesive": "🧴", "epoxy": "🧴", "tape": "📏",
}

TOOL_LESSONS = {
    "hammer": ("Drive nails and pull them out with the claw.", "Use the flat face to strike; use the claw to remove nails."),
    "mallet": ("Tap parts into place without marking the surface.", "The soft face reduces dents on wood and other finished surfaces."),
    "screwdriver": ("Turn slotted and Phillips-head screws.", "Match the tip to the screw head to avoid slipping."),
    "pliers": ("Grip, bend, twist, or cut wire and small parts.", "Choose the jaw type that matches the job; never use pliers as a wrench."),
    "wrench": ("Turn nuts and bolts.", "Choose the correct size and pull steadily; avoid extending the handle."),
    "allen": ("Tighten or loosen hex-socket screws.", "Push the correct hex key fully into the socket before turning."),
    "hex key": ("Tighten or loosen hex-socket screws.", "Push the correct hex key fully into the socket before turning."),
    "saw": ("Cut material by drawing or pushing a toothed blade.", "Secure the workpiece and keep hands clear of the blade path."),
    "chisel": ("Pare or shape wood with a sharp beveled edge.", "Clamp the work and cut away from your body."),
    "hand plane": ("Shave thin layers from wood to flatten or smooth it.", "Take light cuts and keep the blade sharp."),
    "tape measure": ("Measure longer distances and dimensions.", "Hook the end securely and read the scale straight on."),
    "steel ruler": ("Measure short lengths and draw straight lines.", "Keep the ruler flat against the work for an accurate mark."),
    "combination square": ("Check 90-degree and 45-degree angles and mark lines.", "Keep the stock firmly against the edge of the workpiece."),
    "spirit level": ("Check whether a surface is level or plumb.", "Center the bubble between the marks for a level reading."),
    "utility knife": ("Score or cut sheet material with a retractable blade.", "Extend only a short blade section and cut away from yourself."),
    "cutter": ("Score or cut sheet material with a retractable blade.", "Extend only a short blade section and cut away from yourself."),
    "file": ("Smooth edges and shape metal or wood by hand.", "Push the file forward with light pressure; use a handle."),
    "rasp": ("Remove material quickly while shaping wood.", "Use controlled strokes and secure the workpiece."),
    "clamp": ("Hold workpieces together while cutting, gluing, or drilling.", "Use pads where needed and apply only enough pressure to hold the work."),
    "drill": ("Make round holes using a rotating drill bit.", "Secure the workpiece, choose the correct bit, and wear eye protection."),
    "grinder": ("Grind, sharpen, or cut material with a rotating abrasive disc.", "Use the guard and face protection; check the disc before use."),
    "circular saw": ("Make straight cuts with a rotating circular blade.", "Set the blade depth and keep both hands clear of the cut line."),
    "jigsaw": ("Cut curves and short straight lines with a reciprocating blade.", "Clamp the work and let the blade reach speed before cutting."),
    "sander": ("Smooth surfaces using an abrasive pad or sheet.", "Move evenly and wear eye and dust protection."),
    "planer": ("Reduce board thickness and flatten wood surfaces.", "Feed wood in the direction of the grain and use push blocks."),
    "router": ("Cut grooves, edges, and profiles in wood.", "Secure the work and move the router against the bit's rotation."),
    "heat gun": ("Apply controlled hot air for shrinking, softening, or drying.", "Keep it moving and away from skin, wiring, and flammable material."),
    "impact driver": ("Drive long screws and fasteners with high rotational force.", "Use impact-rated bits and the correct clutch or speed setting."),
    "bench grinder": ("Sharpen tools or shape metal on a fixed abrasive wheel.", "Stand to the side at startup and keep the tool rest close to the wheel."),
    "workbench": ("Support and secure work while you build or repair.", "Clamp the work securely before cutting, drilling, or filing."),
    "vise": ("Hold a workpiece firmly on a bench.", "Use soft jaws for finished surfaces and do not over-tighten."),
    "drill press": ("Drill accurate, repeatable holes vertically.", "Clamp the workpiece; never hold small stock by hand."),
    "table saw": ("Make straight rip and crosscuts in sheet or board stock.", "Use the blade guard, riving knife, and push stick."),
    "miter saw": ("Make accurate crosscuts and angled cuts.", "Hold the stock firmly against the fence and wait for the blade to stop."),
    "welding": ("Join metal using an arc or wire-feed welding process.", "Use a correctly rated welding helmet, gloves, and ventilation."),
    "helmet": ("Protect the face and eyes from welding arc and sparks.", "Lower the welding visor before striking an arc."),
    "compressor": ("Supply compressed air to pneumatic tools and spray equipment.", "Check the rated pressure and drain tank moisture as instructed."),
    "lathe": ("Shape metal or wood by rotating the workpiece against a cutting tool.", "Secure the work, remove the chuck key, and keep loose clothing away from rotating parts."),
    "spray gun": ("Apply an even coating of paint or finish.", "Use ventilation, respiratory protection, and the correct nozzle."),
    "tool cabinet": ("Store tools in an organized, protected location.", "Return each tool to its labelled drawer or hook."),
    "storage rack": ("Store tools and materials so they are easy to find.", "Place heavy items low and secure tall storage against tipping."),
    "pegboard": ("Hang frequently used tools on labelled hooks.", "Use hooks rated for the tool and keep heavy tools low."),
    "caliper": ("Measure inside, outside, and depth dimensions precisely.", "Clean the jaws, zero the caliper, and avoid excessive measuring force."),
    "multimeter": ("Measure electrical voltage, resistance, and current.", "Select the correct mode and rating; never measure live circuits unless qualified."),
    "marking gauge": ("Scribe a consistent line parallel to a wood edge.", "Set the fence to the required distance and score with the grain."),
    "scriber": ("Scratch a precise layout line on metal.", "Use eye protection and keep the sharp point capped when stored."),
    "center punch": ("Make a small starting dimple for drilling.", "Place the point on the mark and strike carefully with a hammer."),
    "face shield": ("Protect the face from flying chips and splashes.", "Wear safety glasses underneath; a face shield is not a substitute."),
    "goggles": ("Protect the eyes from dust, chips, and splashes.", "Choose impact-rated goggles that fit securely and keep them clean."),
    "gloves": ("Protect hands from abrasion, heat, or sharp edges as rated.", "Choose task-appropriate gloves; do not wear loose gloves near rotating tools."),
    "respirator": ("Filter airborne dust, fumes, or particles when properly fitted.", "Use the correct filter and check the seal before work."),
    "dust masks": ("Reduce exposure to nuisance dust when properly rated.", "Check the rating; a basic mask does not protect against every fume."),
    "ear muffs": ("Reduce exposure to loud workshop noise.", "Wear them snugly over both ears and combine protection when required."),
    "ear plugs": ("Reduce exposure to loud workshop noise.", "Fit them correctly and keep reusable plugs clean."),
    "safety shoes": ("Protect feet from impact, puncture, and workshop hazards.", "Choose safety footwear rated for the hazards in your work area."),
    "first aid": ("Provide basic supplies for minor injuries while help is arranged.", "Know where the kit is and call emergency services for serious injuries."),
    "fire extinguisher": ("Control a small fire only when it is safe to do so.", "Raise the alarm first; use the correct extinguisher and keep an exit behind you."),
    "apron": ("Protect clothing from dirt, sparks, or splashes as rated.", "Choose the right material for the task and secure loose straps."),
    "coveralls": ("Protect clothing and skin from workshop dirt and debris.", "Fasten closures and keep loose fabric away from rotating machinery."),
    "extension cord": ("Supply temporary power to compatible equipment.", "Inspect insulation, use the correct rating, and keep it out of walkways."),
    "power strip": ("Provide multiple outlets for low-load equipment.", "Do not exceed its rating or use it for high-power workshop machines."),
    "work light": ("Illuminate a work area for safer, clearer work.", "Position it to reduce glare and keep cables clear of hazards."),
    "lubricant": ("Reduce friction and protect moving metal parts from corrosion.", "Use the product specified for the machine and wipe up spills."),
    "fastener": ("Join parts using screws, nails, bolts, nuts, or washers.", "Choose the correct type, size, and material for the joint."),
    "adhesive": ("Bond materials using glue, epoxy, or tape.", "Follow cure time and ventilation instructions on the product label."),
    "epoxy": ("Bond or repair surfaces with a two-part adhesive.", "Mix the specified ratio and wear gloves; follow the product safety sheet."),
    "tape": ("Mask, hold, seal, or mark surfaces depending on tape type.", "Use a tape suitable for the surface and temperature."),
}

SAMPLE_CATALOG = [
    ("HT-005", "Ball-peen hammer", "Hand tools", "Shelf A5"),
    ("HT-006", "Rubber mallet", "Hand tools", "Shelf A6"),
    ("HT-007", "Hex key", "Hand tools", "Shelf A7"),
    ("HT-008", "Hand saw", "Hand tools", "Shelf A8"),
    ("HT-009", "Chisel", "Hand tools", "Shelf A9"),
    ("HT-010", "Steel ruler", "Hand tools", "Shelf A10"),
    ("HT-011", "Spirit level", "Hand tools", "Shelf A11"),
    ("HT-012", "Utility knife", "Hand tools", "Shelf A12"),
    ("HT-013", "File", "Hand tools", "Shelf A13"),
    ("HT-014", "C-clamp", "Hand tools", "Shelf A14"),
    ("HT-015", "Hacksaw", "Hand tools", "Shelf A15"),
    ("HT-016", "Coping saw", "Hand tools", "Shelf A16"),
    ("HT-017", "Hand plane", "Hand tools", "Shelf A17"),
    ("HT-018", "Combination square", "Hand tools", "Shelf A18"),
    ("HT-019", "Rasp", "Hand tools", "Shelf A19"),
    ("HT-020", "Bar clamp", "Hand tools", "Shelf A20"),
    ("HT-021", "Phillips screwdriver", "Hand tools", "Shelf A21"),
    ("HT-022", "Long-nose pliers", "Hand tools", "Shelf A22"),
    ("HT-023", "Locking pliers", "Hand tools", "Shelf A23"),
    ("HT-024", "Side cutters", "Hand tools", "Shelf A24"),
    ("HT-025", "Box-end wrench", "Hand tools", "Shelf A25"),
    ("HT-026", "Adjustable wrench", "Hand tools", "Shelf A26"),
    ("HT-027", "Ratchet handle", "Hand tools", "Shelf A27"),
    ("HT-028", "Socket wrench", "Hand tools", "Shelf A28"),
    ("PT-004", "Circular saw", "Power tools", "Cabinet B4"),
    ("PT-005", "Orbital sander", "Power tools", "Cabinet B5"),
    ("PT-006", "Electric planer", "Power tools", "Cabinet B6"),
    ("PT-007", "Woodworking router", "Power tools", "Cabinet B7"),
    ("PT-008", "Heat gun", "Power tools", "Cabinet B8"),
    ("PT-009", "Impact driver", "Power tools", "Cabinet B9"),
    ("PT-010", "Bench grinder", "Power tools", "Cabinet B10"),
    ("SE-001", "Workbench", "Shop equipment", "Workshop bay 1"),
    ("SE-002", "Drill press", "Shop equipment", "Workshop bay 2"),
    ("SE-003", "Table saw", "Shop equipment", "Workshop bay 3"),
    ("SE-004", "Miter saw", "Shop equipment", "Workshop bay 4"),
    ("SE-005", "Arc welding machine", "Shop equipment", "Welding station"),
    ("SE-006", "Welding helmet", "Shop equipment", "Welding station"),
    ("SE-007", "Air compressor", "Shop equipment", "Workshop bay 5"),
    ("SE-008", "Benchtop metal lathe", "Shop equipment", "Machine shop"),
    ("SE-009", "Tool cabinet", "Shop equipment", "Storage wall"),
    ("MS-004", "Vernier caliper", "Measuring & marking", "Drawer C4"),
    ("MS-005", "Marking gauge", "Measuring & marking", "Drawer C5"),
    ("MS-006", "Scriber", "Measuring & marking", "Drawer C6"),
    ("MS-007", "Center punch", "Measuring & marking", "Drawer C7"),
    ("SG-004", "Face shield", "Safety equipment", "Rack D4"),
    ("SG-005", "Welding gloves", "Safety equipment", "Rack D5"),
    ("SG-006", "Dust masks", "Safety equipment", "Rack D6"),
    ("SG-007", "Ear muffs", "Safety equipment", "Rack D7"),
    ("SG-008", "Safety shoes", "Safety equipment", "Rack D8"),
    ("SG-009", "First aid kit", "Safety equipment", "Safety station"),
    ("SG-010", "Fire extinguisher", "Safety equipment", "Safety station"),
    ("SG-011", "Workshop apron", "Safety equipment", "Rack D11"),
    ("SE-028", "Bench vise", "Shop equipment", "Workshop bay 1"),
    ("SE-010", "MIG welding machine", "Shop equipment", "Welding station"),
    ("SE-011", "Spray gun", "Shop equipment", "Workshop bay 5"),
    ("SE-012", "Storage rack", "Shop equipment", "Storage wall"),
    ("SE-013", "Pegboard", "Shop equipment", "Storage wall"),
    ("MS-008", "Pencils", "Measuring & marking", "Drawer C8"),
    ("MS-009", "Chalk line", "Measuring & marking", "Drawer C9"),
    ("SG-012", "Respirator", "Safety equipment", "Rack D12"),
    ("SG-013", "Ear plugs", "Safety equipment", "Rack D13"),
    ("SG-014", "Coveralls", "Safety equipment", "Rack D14"),
    ("SE-014", "Extension cord", "Shop equipment", "Cabinet E3"),
    ("SE-015", "Power strip", "Shop equipment", "Cabinet E3"),
    ("SE-016", "Portable work light", "Shop equipment", "Cabinet E4"),
    ("SE-017", "Penetrating oil", "Shop equipment", "Cabinet E5"),
    ("SE-018", "Machine grease", "Shop equipment", "Cabinet E5"),
    ("SE-019", "Machine oil", "Shop equipment", "Cabinet E5"),
    ("SE-020", "Screws", "Shop equipment", "Parts bin E6"),
    ("SE-021", "Nails", "Shop equipment", "Parts bin E6"),
    ("SE-022", "Bolts", "Shop equipment", "Parts bin E6"),
    ("SE-023", "Nuts", "Shop equipment", "Parts bin E6"),
    ("SE-024", "Washers", "Shop equipment", "Parts bin E6"),
    ("SE-025", "Glue", "Shop equipment", "Parts bin E7"),
    ("SE-026", "Epoxy", "Shop equipment", "Parts bin E7"),
    ("SE-027", "Tape", "Shop equipment", "Parts bin E7"),
]


def password_hash(password, salt):
    return hashlib.pbkdf2_hmac(
        "sha256", password.encode("utf-8"), salt, PASSWORD_ITERATIONS
    ).hex()


def demo_accounts():
    return [
        {
            **user,
            "salt": (salt := secrets.token_bytes(16)).hex(),
            "password_hash": password_hash(DEMO_PASSWORD, salt),
        }
        for user in USERS
    ]


def _tool(tool_id, name, category, condition, location, usage, health, due=None):
    return {
        "id": tool_id,
        "name": name,
        "category": category,
        "condition": condition,
        "location": location,
        "status": "Borrowed" if due else ("Repair" if condition == "Needs repair" else "Available"),
        "usage_count": usage,
        "health": health,
        "maintenance_due": due,
        "photo_url": "",
    }


def remove_tools_without_photos(data):
    tools = [tool for tool in data.get("tools", []) if str(tool.get("photo_url", "")).strip()]
    tool_ids = {tool["id"] for tool in tools}
    data["tools"] = tools
    for key in ("loans", "history", "maintenance"):
        data[key] = [
            entry for entry in data.get(key, [])
            if entry.get("tool_id") in tool_ids
        ]
    return data


def initial_data():
    today = date.today()
    tools = [
        _tool("HT-001", "Claw hammer", "Hand tools", "Good", "Shelf A1", 19, 92),
        _tool("HT-002", "Flathead screwdriver", "Hand tools", "Good", "Shelf A2", 28, 84),
        _tool("HT-003", "Combination pliers", "Hand tools", "Fair", "Shelf A3", 14, 72),
        _tool("HT-004", "Open-end wrench", "Hand tools", "Good", "Shelf A4", 11, 89),
        _tool("PT-001", "Cordless drill", "Power tools", "Good", "Cabinet B1", 35, 78, (today + timedelta(days=2)).isoformat()),
        _tool("PT-002", "Angle grinder", "Power tools", "Good", "Cabinet B2", 23, 86),
        _tool("PT-003", "Jigsaw", "Power tools", "Fair", "Cabinet B3", 16, 69),
        _tool("MS-001", "Digital caliper", "Measuring", "Good", "Drawer C1", 9, 94),
        _tool("MS-002", "Digital multimeter", "Measuring", "Good", "Drawer C2", 21, 88, (today - timedelta(days=1)).isoformat()),
        _tool("MS-003", "Tape measure", "Hand tools", "Good", "Shelf A15", 31, 83),
        _tool("SG-001", "Safety helmet", "Safety gear", "Good", "Rack D1", 12, 96),
        _tool("SG-002", "Work gloves", "Safety gear", "Fair", "Rack D2", 18, 67),
        _tool("SG-003", "Safety goggles", "Safety gear", "Needs repair", "Service bench", 8, 24),
    ]
    for tool_id, name, category, location in SAMPLE_CATALOG:
        tools.append(_tool(tool_id, name, category, "Good", location, 0, 100))
    for tool in tools:
        if tool["category"] == "Measuring":
            tool["category"] = "Measuring & marking"
        elif tool["category"] == "Safety gear":
            tool["category"] = "Safety equipment"
        tool["photo_url"] = ""
    loans = [
        {
            "id": "LN-1001",
            "tool_id": "PT-001",
            "borrower_id": "juan",
            "borrower": "Juan dela Cruz",
            "checkout": (today - timedelta(days=1)).isoformat(),
            "due": (today + timedelta(days=2)).isoformat(),
            "returned": None,
            "note": "Woodworking project",
        },
        {
            "id": "LN-1002",
            "tool_id": "MS-002",
            "borrower_id": "maria",
            "borrower": "Maria Santos",
            "checkout": (today - timedelta(days=4)).isoformat(),
            "due": (today - timedelta(days=1)).isoformat(),
            "returned": None,
            "note": "Electrical bench",
        },
    ]
    history = [
        {
            "id": "EV-1001",
            "tool_id": "HT-001",
            "tool_name": "Claw hammer",
            "borrower": "Pedro Reyes",
            "action": "Returned",
            "date": (today - timedelta(days=1)).isoformat(),
            "due": (today - timedelta(days=1)).isoformat(),
        },
        {
            "id": "EV-1002",
            "tool_id": "PT-001",
            "tool_name": "Cordless drill",
            "borrower": "Juan dela Cruz",
            "action": "Borrowed",
            "date": (today - timedelta(days=1)).isoformat(),
            "due": (today + timedelta(days=2)).isoformat(),
        },
        {
            "id": "EV-1003",
            "tool_id": "MS-002",
            "tool_name": "Digital multimeter",
            "borrower": "Maria Santos",
            "action": "Borrowed",
            "date": (today - timedelta(days=4)).isoformat(),
            "due": (today - timedelta(days=1)).isoformat(),
        },
    ]
    maintenance = [
        {
            "id": "MT-001",
            "tool_id": "PT-003",
            "tool_name": "Jigsaw",
            "task": "Blade alignment and safety check",
            "due": (today + timedelta(days=3)).isoformat(),
            "status": "Scheduled",
        },
        {
            "id": "MT-002",
            "tool_id": "SG-003",
            "tool_name": "Safety goggles",
            "task": "Replace damaged strap",
            "due": today.isoformat(),
            "status": "Needs attention",
        },
    ]
    data = {
        "tools": tools,
        "loans": loans,
        "history": history,
        "maintenance": maintenance,
        "accounts": demo_accounts(),
    }
    return remove_tools_without_photos(data)


def load_data():
    if not DATA_FILE.exists():
        return initial_data()
    try:
        data = json.loads(DATA_FILE.read_text(encoding="utf-8"))
        for key in ("tools", "loans", "history", "maintenance"):
            if not isinstance(data.get(key), list):
                raise ValueError(f"Invalid data: {key} must be a list")
        if not isinstance(data.get("accounts"), list) or not data["accounts"]:
            data["accounts"] = demo_accounts()
        seeded = {user["id"]: user for user in USERS}
        for account in data["accounts"]:
            profile = seeded.get(account.get("id"), {})
            for key in ("name", "role", "email", "phone"):
                if key not in account and key in profile:
                    account[key] = profile[key]
        category_aliases = {
            "Measuring": "Measuring & marking",
            "Safety gear": "Safety equipment",
        }
        cleaning_ids = {
            tool.get("id")
            for tool in data["tools"]
            if tool.get("id", "").startswith("CL-")
            or tool.get("category") == "Cleaning & supplies"
        }
        data["tools"] = [
            tool for tool in data["tools"] if tool.get("id") not in cleaning_ids
        ]
        if cleaning_ids:
            for key in ("loans", "history", "maintenance"):
                data[key] = [
                    entry for entry in data[key]
                    if entry.get("tool_id") not in cleaning_ids
                ]
        remove_tools_without_photos(data)

        legacy_names = {
            "HT-002": {"Screwdriver set", "Screwdriver set (flathead and Phillips)"},
            "HT-003": {
                "Pliers set (combination, long-nose, locking, and side cutters)"
            },
            "HT-004": {
                "Wrench set",
                "Wrench set (open-end, box-end, adjustable, sockets, and ratchet)",
            },
            "HT-007": {"Allen / hex key set"},
            "HT-008": {"Hand saw set: hand, hack, and coping saws"},
            "HT-009": {"Chisel and hand plane set"},
            "HT-010": {"Tape measure, steel ruler, and combination square"},
            "HT-012": {"Utility knife / cutter"},
            "HT-013": {"File and rasp set"},
            "HT-014": {"Clamp set: C-clamps and bar clamps"},
            "SE-001": {"Workbench with bench vise"},
            "SE-005": {"Arc / MIG welding machine"},
            "SE-007": {"Air compressor and spray gun"},
            "SE-009": {"Tool cabinet, storage rack, and pegboard"},
            "MS-006": {"Scriber, pencils, and chalk line"},
            "SG-006": {"Dust masks and respirator"},
            "SG-007": {"Ear muffs and ear plugs"},
            "SG-011": {"Workshop apron and coveralls"},
        }
        catalog_names = {
            **{tool_id: name for tool_id, name, _, _ in SAMPLE_CATALOG},
            "HT-002": "Flathead screwdriver",
            "HT-003": "Combination pliers",
            "HT-004": "Open-end wrench",
        }
        existing_ids = {tool.get("id") for tool in data["tools"]}
        for tool in data["tools"]:
            tool["category"] = category_aliases.get(tool.get("category"), tool.get("category"))
            if tool["category"] not in PHOTO_URLS:
                tool["category"] = "Hand tools"
            if tool.get("name") in legacy_names.get(tool.get("id"), set()):
                tool["name"] = catalog_names.get(tool["id"], tool["name"])
            if tool.get("photo_url") in PHOTO_URLS.values():
                tool["photo_url"] = ""
            else:
                tool.setdefault("photo_url", "")
        for tool in data["tools"]:
            if tool["id"] == "MS-003" and tool.get("name") == "Tape measure":
                tool["category"] = "Hand tools"
        return data
    except (OSError, json.JSONDecodeError, ValueError) as exc:
        raise RuntimeError(f"Could not load {DATA_FILE}: {exc}") from exc


DATA = load_data()


def save_data():
    temporary = DATA_FILE.with_suffix(".json.tmp")
    temporary.write_text(json.dumps(DATA, indent=2), encoding="utf-8")
    temporary.replace(DATA_FILE)


def person(user_id):
    account = next((entry for entry in DATA["accounts"] if entry["id"] == user_id), None)
    if not account:
        return None
    return {key: account[key] for key in ("id", "name", "role", "email", "phone") if key in account}


def public_users():
    return [person(account["id"]) for account in DATA["accounts"] if person(account["id"])]


def require_user(body):
    user = person(body.get("user_id", ""))
    if not user:
        raise ValueError("Please sign in with a valid account.")
    return user


def require_admin(user):
    if user["role"] != "admin":
        raise PermissionError("Only admins can report damage or manage maintenance.")


def authenticate(identifier, password):
    identifier = str(identifier).strip()
    password = str(password)
    if not identifier or not password or len(identifier) > 254 or len(password) > 1024:
        return None
    normalized = identifier.lower()
    normalized_phone = "".join(character for character in identifier if character.isdigit())
    account = next(
        (
            entry for entry in DATA["accounts"]
            if normalized == entry.get("email", "").lower()
            or (
                normalized_phone
                and normalized_phone
                == "".join(character for character in entry.get("phone", "") if character.isdigit())
            )
        ),
        None,
    )
    if not account:
        return None
    try:
        salt = bytes.fromhex(account["salt"])
        expected = account["password_hash"]
    except (KeyError, ValueError):
        return None
    if not hmac.compare_digest(password_hash(password, salt), expected):
        return None
    return person(account["id"])


def register_account(body):
    name = str(body.get("name", "")).strip()
    email = str(body.get("email", "")).strip().lower()
    phone = str(body.get("phone", "")).strip()
    password = str(body.get("password", ""))
    confirmation = str(body.get("password_confirmation", ""))
    if not name or len(name) > 80:
        raise ValueError("Enter your name (up to 80 characters).")
    if len(email) > 254 or not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email):
        raise ValueError("Enter a valid email address.")
    if len(phone) > 32:
        raise ValueError("Enter a valid phone number.")
    phone_digits = "".join(character for character in phone if character.isdigit())
    if phone and not 7 <= len(phone_digits) <= 15:
        raise ValueError("Phone numbers must contain 7 to 15 digits.")
    if len(password) < 8 or len(password) > 1024:
        raise ValueError("Passwords must be at least 8 characters long.")
    if not hmac.compare_digest(password, confirmation):
        raise ValueError("The password and confirmation do not match.")
    for existing in DATA["accounts"]:
        if existing.get("email", "").lower() == email:
            raise ValueError("That email address is already registered.")
        existing_phone = "".join(character for character in existing.get("phone", "") if character.isdigit())
        if phone_digits and existing_phone == phone_digits:
            raise ValueError("That phone number is already registered.")

    account = {
        "id": f"user-{secrets.token_hex(8)}",
        "name": name,
        "email": email,
        "phone": phone,
        "role": "borrower",
        "salt": (salt := secrets.token_bytes(16)).hex(),
        "password_hash": password_hash(password, salt),
    }
    DATA["accounts"].append(account)
    save_data()
    return person(account["id"])


def event_id(prefix):
    return f"{prefix}-{int(datetime.now().timestamp() * 1000)}"


def borrow_tool(body):
    user = require_user(body)
    borrower = person(body.get("borrower_id", user["id"]))
    if user["role"] != "admin":
        borrower = user
    if not borrower or borrower["role"] != "borrower":
        raise ValueError("Choose a borrower from the list.")
    tool = next((item for item in DATA["tools"] if item["id"] == body.get("tool_id")), None)
    if not tool:
        raise ValueError("Tool not found.")
    if tool["status"] != "Available":
        raise ValueError(f"{tool['name']} is not available right now.")
    if tool["condition"] in ("Needs repair", "Damaged"):
        raise ValueError("Tools that need repair cannot be borrowed.")
    due = body.get("due", "")
    try:
        due_date = date.fromisoformat(due)
    except (TypeError, ValueError) as exc:
        raise ValueError("Enter a valid due date.") from exc
    if due_date < date.today():
        raise ValueError("The due date cannot be in the past.")

    loan = {
        "id": event_id("LN"),
        "tool_id": tool["id"],
        "borrower_id": borrower["id"],
        "borrower": borrower["name"],
        "checkout": date.today().isoformat(),
        "due": due,
        "returned": None,
        "note": str(body.get("note", ""))[:180],
    }
    tool["status"] = "Borrowed"
    tool["usage_count"] += 1
    tool["health"] = max(10, tool["health"] - 2)
    DATA["loans"].append(loan)
    DATA["history"].append(
        {
            "id": event_id("EV"),
            "tool_id": tool["id"],
            "tool_name": tool["name"],
            "borrower": borrower["name"],
            "action": "Borrowed",
            "date": loan["checkout"],
            "due": due,
        }
    )
    save_data()
    return {"message": f"{tool['name']} checked out to {borrower['name']}!", "loan": loan}


def add_tool(body):
    user = require_user(body)
    require_admin(user)
    tool_id = str(body.get("id", "")).strip().upper()
    name = str(body.get("name", "")).strip()
    category = str(body.get("category", "")).strip()
    condition = str(body.get("condition", "")).strip()
    location = str(body.get("location", "")).strip()
    photo_url = str(body.get("photo_url", "")).strip()
    photo_data = body.get("photo_data", "")
    if not re.fullmatch(r"[A-Z0-9][A-Z0-9./$+% -]{1,31}", tool_id):
        raise ValueError("Enter a 2–32 character ID using letters, numbers, spaces, or Code 39 symbols.")
    if any(tool["id"].casefold() == tool_id.casefold() for tool in DATA["tools"]):
        raise ValueError("That tool ID is already in use.")
    if not name or len(name) > 80:
        raise ValueError("Enter a tool name (up to 80 characters).")
    if category not in PHOTO_URLS:
        raise ValueError("Choose a valid tool category.")
    if condition not in ("Good", "Fair", "Needs repair", "Damaged"):
        raise ValueError("Choose a valid tool condition.")
    if not location or len(location) > 80:
        raise ValueError("Enter a storage location (up to 80 characters).")
    if photo_data:
        photo_url = save_uploaded_photo(photo_data)
    elif photo_url:
        parsed_photo = urlparse(photo_url)
        if (
            len(photo_url) > 1200
            or parsed_photo.scheme != "https"
            or not parsed_photo.netloc
            or parsed_photo.username
            or parsed_photo.password
        ):
            raise ValueError("Enter a valid HTTPS image URL.")
    else:
        photo_url = ""

    health = {"Good": 100, "Fair": 65, "Needs repair": 35, "Damaged": 10}[condition]
    tool = {
        "id": tool_id,
        "name": name,
        "category": category,
        "condition": condition,
        "location": location,
        "status": "Repair" if condition in ("Needs repair", "Damaged") else "Available",
        "usage_count": 0,
        "health": health,
        "maintenance_due": None,
        "photo_url": photo_url,
    }
    DATA["tools"].append(tool)
    save_data()
    return {"message": f"{tool['name']} added to inventory.", "tool": tool}


def save_uploaded_photo(data_url):
    if not isinstance(data_url, str) or len(data_url) > 1_400_000:
        raise ValueError("Choose an image smaller than 1 MB.")
    match = re.fullmatch(r"data:image/(jpeg|png|webp);base64,([A-Za-z0-9+/=]+)", data_url)
    if not match:
        raise ValueError("Upload a JPG, PNG, or WebP image.")
    mime, encoded = match.groups()
    try:
        image = base64.b64decode(encoded, validate=True)
    except (binascii.Error, ValueError) as exc:
        raise ValueError("The uploaded image could not be read.") from exc
    if not image or len(image) > 1_000_000:
        raise ValueError("Choose an image smaller than 1 MB.")
    signatures = {
        "jpeg": (b"\xff\xd8\xff", ".jpg"),
        "png": (b"\x89PNG\r\n\x1a\n", ".png"),
        "webp": (b"RIFF", ".webp"),
    }
    signature, extension = signatures[mime]
    if not image.startswith(signature) or (mime == "webp" and image[8:12] != b"WEBP"):
        raise ValueError("The uploaded file does not match its image format.")
    IMAGE_DIR.mkdir(parents=True, exist_ok=True)
    filename = f"tool-{secrets.token_hex(12)}{extension}"
    target = IMAGE_DIR / filename
    temporary = IMAGE_DIR / f".{filename}.tmp"
    temporary.write_bytes(image)
    temporary.replace(target)
    return f"/images/{filename}"


def return_tool(body):
    user = require_user(body)
    loan = next(
        (
            item
            for item in reversed(DATA["loans"])
            if item["tool_id"] == body.get("tool_id") and item["returned"] is None
        ),
        None,
    )
    if not loan:
        raise ValueError("There is no active loan for this tool.")
    if user["role"] != "admin" and loan["borrower_id"] != user["id"]:
        raise PermissionError("Only the borrower or an admin can return this tool.")
    tool = next(item for item in DATA["tools"] if item["id"] == loan["tool_id"])
    loan["returned"] = date.today().isoformat()
    tool["status"] = "Available" if tool["condition"] not in ("Needs repair", "Damaged") else "Repair"
    DATA["history"].append(
        {
            "id": event_id("EV"),
            "tool_id": tool["id"],
            "tool_name": tool["name"],
            "borrower": loan["borrower"],
            "action": "Returned",
            "date": loan["returned"],
            "due": loan["due"],
        }
    )
    save_data()
    return {"message": f"{tool['name']} returned. Thank you, {loan['borrower']}!"}


def report_damage(body):
    user = require_user(body)
    require_admin(user)
    tool = next((item for item in DATA["tools"] if item["id"] == body.get("tool_id")), None)
    if not tool:
        raise ValueError("Tool not found.")
    tool["condition"] = "Needs repair"
    tool["status"] = "Repair"
    detail = str(body.get("note", "")).strip()[:180]
    DATA["maintenance"].append(
        {
            "id": event_id("MT"),
            "tool_id": tool["id"],
            "tool_name": tool["name"],
            "task": detail or "Inspect and repair reported damage",
            "due": date.today().isoformat(),
            "status": "Needs attention",
        }
    )
    DATA["history"].append(
        {
            "id": event_id("EV"),
            "tool_id": tool["id"],
            "tool_name": tool["name"],
            "borrower": user["name"],
            "action": "Reported damage",
            "date": date.today().isoformat(),
            "due": "",
        }
    )
    save_data()
    return {"message": f"{tool['name']} was flagged for repair."}


def complete_maintenance(body):
    user = require_user(body)
    require_admin(user)
    item = next((entry for entry in DATA["maintenance"] if entry["id"] == body.get("id")), None)
    if not item:
        raise ValueError("Maintenance task not found.")
    item["status"] = "Complete"
    tool = next((entry for entry in DATA["tools"] if entry["id"] == item["tool_id"]), None)
    if tool and tool["status"] == "Repair":
        tool["condition"] = "Good"
        tool["status"] = "Available"
        tool["health"] = max(tool["health"], 75)
    save_data()
    return {"message": f"Maintenance completed for {item['tool_name']}."}


def csv_report():
    output = io.StringIO(newline="")
    writer = csv.writer(output)
    writer.writerow(["Tool", "Tool ID", "Borrower", "Action", "Date", "Due date"])
    with LOCK:
        for row in reversed(DATA["history"]):
            writer.writerow(
                [row["tool_name"], row["tool_id"], row["borrower"], row["action"], row["date"], row["due"]]
            )
    return output.getvalue().encode("utf-8-sig")


def pdf_escape(value):
    return str(value).replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")


def pdf_report():
    with LOCK:
        rows = list(reversed(DATA["history"]))[:35]
    lines = ["TOOLTRACK  |  WORKSHOP ACTIVITY REPORT", f"Generated: {date.today().isoformat()}", ""]
    lines.extend(f"{row['date']}  {row['action']:<16} {row['tool_name']} - {row['borrower']}" for row in rows)
    commands = ["BT", "/F1 10 Tf", "48 790 Td", "14 TL"]
    for index, line in enumerate(lines):
        if index:
            commands.append("T*")
        commands.append(f"({pdf_escape(line[:105])}) Tj")
    commands.append("ET")
    stream = "\n".join(commands).encode("latin-1", errors="replace")
    objects = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 842] /Resources << /Font << /F1 4 0 R >> >> /Contents 5 0 R >>",
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
        f"<< /Length {len(stream)} >>\nstream\n".encode() + stream + b"\nendstream",
    ]
    document = bytearray(b"%PDF-1.4\n")
    offsets = [0]
    for number, obj in enumerate(objects, 1):
        offsets.append(len(document))
        document.extend(f"{number} 0 obj\n".encode() + obj + b"\nendobj\n")
    xref_offset = len(document)
    document.extend(f"xref\n0 {len(offsets)}\n".encode())
    document.extend(b"0000000000 65535 f \n")
    for offset in offsets[1:]:
        document.extend(f"{offset:010d} 00000 n \n".encode())
    document.extend(
        f"trailer\n<< /Size {len(offsets)} /Root 1 0 R >>\nstartxref\n{xref_offset}\n%%EOF".encode()
    )
    return bytes(document)


def streamlit_main():
    import random
    import streamlit as st

    st.set_page_config(page_title="ToolTrack", page_icon="🔧", layout="wide")
    st.title("🔧 ToolTrack")
    st.caption("Workshop inventory and monitoring system")

    if "user_id" not in st.session_state:
        st.session_state.user_id = None

    if not st.session_state.user_id:
        login_tab, register_tab = st.tabs(["Sign in", "Create borrower account"])
        with login_tab:
            with st.form("login_form"):
                identifier = st.text_input("Email or phone")
                password = st.text_input("Password", type="password")
                submitted = st.form_submit_button("Sign in", type="primary")
            if submitted:
                result = authenticate(identifier, password)
                if result:
                    st.session_state.user_id = result["id"]
                    st.rerun()
                st.error("Invalid email/phone or password.")
            st.caption("Demo admin: admin@tooltrack.local · ToolTrack123!")
        with register_tab:
            with st.form("register_form"):
                name = st.text_input("Name")
                email = st.text_input("Email")
                phone = st.text_input("Phone (optional)")
                new_password = st.text_input("Password", type="password")
                confirmation = st.text_input("Confirm password", type="password")
                submitted = st.form_submit_button("Create account", type="primary")
            if submitted:
                try:
                    account = register_account({
                        "name": name, "email": email, "phone": phone,
                        "password": new_password, "password_confirmation": confirmation,
                    })
                    st.session_state.user_id = account["id"]
                    st.rerun()
                except ValueError as exc:
                    st.error(str(exc))
        return

    user = person(st.session_state.user_id)
    if not user:
        st.session_state.user_id = None
        st.rerun()
    is_admin = user["role"] == "admin"

    with st.sidebar:
        st.write(f"Signed in as **{user['name']}**")
        st.caption("Administrator" if is_admin else "Borrower")
        if st.button("Sign out", width="stretch"):
            st.session_state.user_id = None
            st.rerun()
        page = st.radio(
            "Navigation",
            ["Dashboard", "Inventory", "Scan tool", "Borrow / return", "Maintenance", "History & reports", "Tool quiz"],
        )

    tools = DATA["tools"]
    active_loans = [loan for loan in DATA["loans"] if loan["returned"] is None]
    overdue_count = sum(loan["due"] < date.today().isoformat() for loan in active_loans)

    def show_tool_image(tool, width="stretch"):
        photo = tool.get("photo_url", "")
        try:
            if photo.startswith("/images/"):
                filename = Path(photo).name
                image_path = IMAGE_DIR / filename
                if image_path.is_file():
                    st.image(str(image_path), width=width)
                    return
            elif photo.startswith("https://"):
                st.image(photo, width=width)
                return
        except (OSError, ValueError):
            st.warning("Tool photo could not be loaded.")

    def save_streamlit_photo(upload):
        if upload is None:
            return ""
        encoded = base64.b64encode(upload.getvalue()).decode("ascii")
        return save_uploaded_photo(f"data:{upload.type};base64,{encoded}")

    def start_quiz():
        question_tools = random.sample(tools, min(10, len(tools)))
        questions = []
        for tool in question_tools:
            same_category = [item for item in tools if item["id"] != tool["id"] and item["category"] == tool["category"]]
            alternatives = same_category or [item for item in tools if item["id"] != tool["id"]]
            choices = random.sample(alternatives, min(3, len(alternatives))) + [tool]
            random.shuffle(choices)
            questions.append({"tool": tool, "choices": choices})
        st.session_state.quiz_questions = questions
        st.session_state.quiz_index = 0
        st.session_state.quiz_score = 0
        st.session_state.quiz_answered = False

    if page == "Dashboard":
        borrowed_count = len(active_loans)
        repair_count = sum(tool["status"] == "Repair" for tool in tools)
        columns = st.columns(5)
        for column, label, value in zip(
            columns,
            ("Tools tracked", "Available", "Borrowed", "Overdue", "In repair"),
            (len(tools), sum(tool["status"] == "Available" for tool in tools), borrowed_count, overdue_count, repair_count),
        ):
            column.metric(label, value)
        st.subheader("Currently checked out")
        if active_loans:
            st.dataframe(
                [{"Tool ID": loan["tool_id"], "Borrower": loan["borrower"], "Due": loan["due"],
                  "Status": "Overdue" if loan["due"] < date.today().isoformat() else "On time"}
                 for loan in active_loans],
                width="stretch",
                hide_index=True,
            )
        else:
            st.info("No active check-outs.")

    elif page == "Inventory":
        st.subheader("Tools & equipment")
        search_col, category_col, status_col = st.columns([2, 1, 1])
        search = search_col.text_input("Search inventory", placeholder="Name, ID, category, location")
        category = category_col.selectbox("Category", ["All", *PHOTO_URLS.keys()])
        status_filter = status_col.selectbox("Status", ["All", "Available", "Borrowed", "Repair"])
        filtered = [
            tool for tool in tools
            if (category == "All" or tool["category"] == category)
            and (status_filter == "All" or tool["status"] == status_filter)
            and (not search or search.lower() in f"{tool['name']} {tool['id']} {tool['category']} {tool['location']}".lower())
        ]
        st.caption(f"{len(filtered)} tool(s)")
        for start in range(0, len(filtered), 3):
            cards = st.columns(3)
            for column, tool in zip(cards, filtered[start:start + 3]):
                with column:
                    with st.container(border=True):
                        show_tool_image(tool)
                        st.markdown(f"**{tool['name']}** · `{tool['id']}`")
                        st.caption(f"{tool['category']} · {tool['location']}")
                        st.write(f"**{tool['status']}** · {tool['condition']} · Health {tool['health']}%")
                        if is_admin:
                            with st.expander("Manage tool"):
                                photo = st.file_uploader(
                                    "Upload/replace photo", type=["jpg", "jpeg", "png", "webp"],
                                    key=f"photo-{tool['id']}",
                                )
                                if st.button("Save photo", key=f"save-photo-{tool['id']}"):
                                    try:
                                        if not photo:
                                            raise ValueError("Choose an image first.")
                                        tool["photo_url"] = save_streamlit_photo(photo)
                                        save_data()
                                        st.success("Photo saved.")
                                        st.rerun()
                                    except (ValueError, OSError) as exc:
                                        st.error(str(exc))
                                note = st.text_input("Repair note", key=f"damage-note-{tool['id']}")
                                if st.button("Report damage", key=f"damage-{tool['id']}"):
                                    try:
                                        with LOCK:
                                            report_damage({"user_id": user["id"], "tool_id": tool["id"], "note": note})
                                        st.success("Tool flagged for repair.")
                                        st.rerun()
                                    except (ValueError, PermissionError) as exc:
                                        st.error(str(exc))
        if is_admin:
            with st.expander("Add a tool"):
                with st.form("add_tool_form"):
                    new_id = st.text_input("Tool ID")
                    new_name = st.text_input("Tool name")
                    new_category = st.selectbox("Category", list(PHOTO_URLS))
                    condition = st.selectbox("Condition", ["Good", "Fair", "Needs repair", "Damaged"])
                    location = st.text_input("Storage location")
                    upload = st.file_uploader("Tool photo", type=["jpg", "jpeg", "png", "webp"], key="new-tool-photo")
                    submitted = st.form_submit_button("Add tool", type="primary")
                if submitted:
                    try:
                        photo_data = ""
                        if upload:
                            encoded = base64.b64encode(upload.getvalue()).decode("ascii")
                            photo_data = f"data:{upload.type};base64,{encoded}"
                        with LOCK:
                            add_tool({
                                "user_id": user["id"], "id": new_id, "name": new_name,
                                "category": new_category, "condition": condition,
                                "location": location, "photo_data": photo_data,
                            })
                        st.success("Tool added.")
                        st.rerun()
                    except (ValueError, PermissionError, OSError) as exc:
                        st.error(str(exc))

    elif page == "Scan tool":
        st.subheader("Scan a tool")
        st.caption("Use a USB barcode scanner (it types the ID), or enter the tool ID manually.")
        with st.form("scan_form"):
            scanned_id = st.text_input("Tool ID", placeholder="PT-001").strip().upper()
            submitted = st.form_submit_button("Find tool", type="primary")
        if submitted:
            tool = next((item for item in tools if item["id"].upper() == scanned_id), None)
            if tool:
                show_tool_image(tool)
                st.success(f"{tool['name']} · {tool['status']} · {tool['location']}")
                if tool["status"] == "Available":
                    st.info("Select Borrow / return in the sidebar to check it out.")
                elif tool["status"] == "Borrowed":
                    loan = next((item for item in active_loans if item["tool_id"] == tool["id"]), None)
                    if loan:
                        st.write(f"Borrower: {loan['borrower']} · Due: {loan['due']}")
            else:
                st.error(f'Tool ID "{scanned_id}" was not found.')
        camera_photo = st.camera_input("Optional camera capture")
        if camera_photo:
            st.image(camera_photo, caption="Captured label. Enter the printed ID above to look it up.")

    elif page == "Borrow / return":
        borrow_tab, return_tab = st.tabs(["Borrow", "Return"])
        with borrow_tab:
            available = [tool for tool in tools if tool["status"] == "Available"]
            if not available:
                st.info("No available tools.")
            else:
                with st.form("borrow_form"):
                    selected_tool = st.selectbox("Tool", available, format_func=lambda item: f"{item['id']} · {item['name']}")
                    if is_admin:
                        borrowers = [account for account in public_users() if account["role"] == "borrower"]
                        borrower = st.selectbox("Borrower", borrowers, format_func=lambda account: account["name"])
                    else:
                        borrower = user
                        st.text_input("Borrower", value=user["name"], disabled=True)
                    due = st.date_input("Due date", min_value=date.today(), value=date.today())
                    note = st.text_input("Project / note", max_chars=180)
                    submitted = st.form_submit_button("Confirm check-out", type="primary")
                if submitted:
                    try:
                        with LOCK:
                            borrow_tool({
                                "user_id": user["id"], "borrower_id": borrower["id"],
                                "tool_id": selected_tool["id"], "due": due.isoformat(), "note": note,
                            })
                        st.success(f"{selected_tool['name']} checked out.")
                        st.rerun()
                    except (ValueError, PermissionError, OSError) as exc:
                        st.error(str(exc))
        with return_tab:
            my_loans = active_loans if is_admin else [loan for loan in active_loans if loan["borrower_id"] == user["id"]]
            if not my_loans:
                st.info("No active check-outs to return.")
            else:
                selected_loan = st.selectbox(
                    "Active check-out", my_loans,
                    format_func=lambda loan: f"{loan['tool_id']} · {loan['borrower']} · due {loan['due']}",
                )
                if st.button("Confirm return", type="primary"):
                    try:
                        with LOCK:
                            return_tool({"user_id": user["id"], "tool_id": selected_loan["tool_id"]})
                        st.success("Tool returned.")
                        st.rerun()
                    except (ValueError, PermissionError, OSError) as exc:
                        st.error(str(exc))

    elif page == "Maintenance":
        tasks = sorted(DATA["maintenance"], key=lambda item: item["due"])
        st.subheader("Maintenance schedule")
        if not tasks:
            st.info("No maintenance tasks.")
        for task in tasks:
            with st.container(border=True):
                st.markdown(f"**{task['tool_name']}** · `{task['tool_id']}`")
                st.write(f"{task['task']} · Due {task['due']} · **{task['status']}**")
                if is_admin and task["status"] != "Complete":
                    if st.button("Mark maintenance complete", key=f"complete-{task['id']}"):
                        try:
                            with LOCK:
                                complete_maintenance({"user_id": user["id"], "id": task["id"]})
                            st.success("Maintenance completed.")
                            st.rerun()
                        except (ValueError, PermissionError, OSError) as exc:
                            st.error(str(exc))

    elif page == "History & reports":
        history = DATA["history"] if is_admin else [
            item for item in DATA["history"] if item["borrower"] == user["name"]
        ]
        st.subheader("Activity history")
        st.dataframe(
            [{"Date": item["date"], "Tool": item["tool_name"], "Tool ID": item["tool_id"],
              "Action": item["action"], "Borrower": item["borrower"], "Due": item["due"]}
             for item in reversed(history)],
            width="stretch",
            hide_index=True,
        )
        st.download_button("Download CSV report", csv_report(), "tooltrack-report.csv", "text/csv")
        st.download_button("Download PDF report", pdf_report(), "tooltrack-report.pdf", "application/pdf")

    elif page == "Tool quiz":
        st.subheader("Tool ID challenge")
        if not tools:
            st.info("Add tools to the inventory before starting the quiz.")
        elif "quiz_questions" not in st.session_state or st.button("Start a new quiz"):
            start_quiz()
            st.rerun()
        else:
            questions = st.session_state.quiz_questions
            index = st.session_state.quiz_index
            if index >= len(questions):
                score = st.session_state.quiz_score
                st.success(f"Quiz complete: {score} / {len(questions) * 10} points")
                st.session_state.quiz_best = max(st.session_state.get("quiz_best", 0), score)
                st.metric("Personal best", st.session_state.quiz_best)
                if st.button("Play again"):
                    start_quiz()
                    st.rerun()
            else:
                question = questions[index]
                tool = question["tool"]
                st.progress(index / len(questions), text=f"Question {index + 1} of {len(questions)} · Score {st.session_state.quiz_score}")
                show_tool_image(tool)
                if not tool.get("photo_url"):
                    st.caption(TOOL_PICTURES.get(tool["category"], "Tool illustration"))
                answer = st.radio(
                    "Which tool is shown?",
                    question["choices"],
                    format_func=lambda item: item["name"],
                    key=f"quiz-answer-{index}",
                )
                if not st.session_state.get("quiz_answered", False):
                    if st.button("Submit answer", type="primary"):
                        correct = answer["id"] == tool["id"]
                        st.session_state.quiz_answered = True
                        st.session_state.quiz_correct = correct
                        if correct:
                            st.session_state.quiz_score += 10
                        st.rerun()
                else:
                    correct = st.session_state.quiz_correct
                    st.success("Correct!" if correct else f"Correct answer: {tool['name']}")
                    lesson = next(
                        (value for key, value in TOOL_LESSONS.items() if key in tool["name"].lower()),
                        ("Learn the tool's intended use.", "Follow the tool's safety instructions."),
                    )
                    st.write(f"**What it's for:** {lesson[0]}")
                    st.write(f"**Safety tip:** {lesson[1]}")
                    if st.button("Next question" if index < len(questions) - 1 else "Finish quiz"):
                        st.session_state.quiz_index += 1
                        st.session_state.quiz_answered = False
                        st.rerun()
streamlit_main()