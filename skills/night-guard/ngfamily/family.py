"""Who Night Guard protects, set up once by the parents (night-guard/family.json in the workspace).

A notification only names a device and an app, so this file says whose device it is, which end of the
family that person is (child or elder), and whether Night Guard may answer a scammer in their place.
"""

import json

from . import cases

DEMO = {
    "guardians": [{"name": "Jenni", "channel": "whatsapp", "to": "+55 11 90000-0001"}],
    "members": [
        {"name": "Lucas", "role": "child", "age": 11, "devices": ["lucas-android", "lucas-pc"]},
        {"name": "Dona Cida", "role": "elder", "age": 78, "devices": ["cida-whatsapp", "cida-android"],
         "vovo_mode": True},
    ],
    "note": "Fictional demo family. Vovó mode answers scammers only for members with vovo_mode: true, "
            "which the member agreed to.",
}


def load():
    f = cases.DATA / "family.json"
    if not f.exists():
        cases.DATA.mkdir(parents=True, exist_ok=True)
        f.write_text(json.dumps(DEMO, ensure_ascii=False, indent=1))
    return json.loads(f.read_text())


def member_for(device=None, name=None):
    fam = load()
    for m in fam["members"]:
        if (name and m["name"].lower() == name.lower()) or (device and device in m.get("devices", [])):
            return m
    return None
