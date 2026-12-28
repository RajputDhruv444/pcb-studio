"""Build a read-only catalogue from KiCad 9 libraries installed by setup."""

import json, os, re, sqlite3
from pathlib import Path

base = Path(os.environ.get("KICAD9_DATA", "/usr/share/kicad"))
dbfile = (
    Path(os.environ.get("PCB_HOME", Path.home() / ".local/share/pcb-studio"))
    / "libraries.sqlite"
)


def build():
    dbfile.parent.mkdir(parents=True, exist_ok=True)
    tmp = dbfile.with_suffix(".tmp")
    tmp.unlink(missing_ok=True)
    db = sqlite3.connect(tmp)
    db.execute(
        "CREATE TABLE items(id TEXT PRIMARY KEY, fp TEXT, description TEXT, url TEXT, pins TEXT, search TEXT, mount TEXT)"
    )
    for folder in sorted((base / "footprints").glob("*.pretty")):
        for path in folder.glob("*.kicad_mod"):
            name = folder.stem + ":" + path.stem
            data = path.read_text(encoding="utf8")
            descr = re.search(r'\(descr "([^"]*)"', data)
            desc = descr[1] if descr else ""
            mount = "THT" if " thru_hole " in data else "SMD" if " smd " in data else ""
            db.execute(
                "INSERT INTO items VALUES(?,?,?,?,?,?,?)",
                ("Footprint/" + name, name, desc, "", "[]", name + " " + desc, mount),
            )
    for file in sorted((base / "symbols").glob("*.kicad_sym")):
        parts = {}
        for block in file.read_text(encoding="utf8").split('\n\t(symbol "')[1:]:
            key = block.split('"', 1)[0]
            props = dict(re.findall(r'\(property "([^"]+)" "([^"]*)"', block))
            parent = re.search(r'\(extends "([^"]+)"', block)
            pins = []
            for chunk in re.split(r"\n\t+\(pin ", block)[1:]:
                number = re.search(r'\(number "([^"]+)"', chunk)
                label = re.search(r'\(name "([^"]*)"', chunk)
                pos = re.search(r"\(at ([-.\d]+) ([-.\d]+) ", chunk)
                if number and label and pos:
                    pins.append(
                        [
                            number[1],
                            label[1],
                            chunk.split()[0],
                            float(pos[1]),
                            -float(pos[2]),
                        ]
                    )
            parts[key] = (props, parent[1] if parent else "", pins)
        for key, (prop, parent, pins) in parts.items():
            seen = set()
            while parent in parts and parent not in seen:
                seen.add(parent)
                inherited, parent, original = parts[parent]
                prop = {**inherited, **prop}
                pins = pins or original
            name = file.stem + ":" + key
            fp = prop.get("Footprint", "")
            desc = prop.get("Description", "")
            db.execute(
                "INSERT INTO items VALUES(?,?,?,?,?,?,coalesce((SELECT mount FROM items WHERE id=?),''))",
                (
                    name,
                    fp,
                    desc,
                    prop.get("Datasheet", ""),
                    json.dumps(pins),
                    " ".join(
                        [
                            name,
                            fp,
                            desc,
                            prop.get("ki_keywords", ""),
                            prop.get("Manufacturer", ""),
                        ]
                    ),
                    "Footprint/" + fp,
                ),
            )
    n = db.execute("SELECT count(*) FROM items").fetchone()[0]
    if n < 1000:
        raise RuntimeError("Incomplete KiCad library tree")
    db.commit()
    db.close()
    tmp.replace(dbfile)
    print(n, "entries")


def connect():
    if not dbfile.is_file():
        raise ValueError("Run setup to build the offline index")
    db = sqlite3.connect(dbfile.as_uri() + "?mode=ro", uri=True)
    db.row_factory = sqlite3.Row
    return db


def search(q):
    terms = q.get("query", "")[:100].split()[:6]
    where = ["instr(lower(search),lower(?))>0"] * len(terms)
    if q.get("mount"):
        where.append("mount=?")
        terms.append(q["mount"])
    where.append(
        "id " + ("LIKE" if q.get("footprints") else "NOT LIKE") + " 'Footprint/%'"
    )
    rows = connect().execute(
        "SELECT id,fp,description,url,mount FROM items WHERE "
        + " AND ".join(where)
        + " ORDER BY id LIMIT 60",
        terms,
    )
    return dict(items=[dict(r) for r in rows])


def resolve(key, override=""):
    import pcbnew as p

    db = connect()
    row = db.execute("SELECT * FROM items WHERE id=?", (key,)).fetchone()
    if not row:
        raise ValueError("Unknown library entry")
    pins = json.loads(row["pins"])
    fp = override or row["fp"]
    if not db.execute(
        "SELECT 1 FROM items WHERE id=?", ("Footprint/" + fp,)
    ).fetchone():
        return None, dict(
            pins=pins, fp=fp, reason="Select an installed footprint", pads=[]
        )
    lib, name = fp.split(":", 1)
    f = p.FootprintLoad(str(base / "footprints" / (lib + ".pretty")), name)
    if not f:
        raise ValueError("Footprint unavailable")
    pads = [
        dict(
            num=a.GetNumber(),
            x=p.ToMM(a.GetPosition().x),
            y=p.ToMM(a.GetPosition().y),
            w=p.ToMM(a.GetSize().x),
            h=p.ToMM(a.GetSize().y),
            drill=p.ToMM(a.GetDrillSize().x),
            angle=a.GetOrientationDegrees(),
        )
        for a in f.Pads()
    ]
    reason = ""
    if not key.startswith("Footprint/") and (
        not pins or {a[0] for a in pins} != {a["num"] for a in pads if a["num"]}
    ):
        reason = "Pin and pad sets differ or pin definition unavailable"
    return f, dict(pins=pins, fp=fp, pads=pads, reason=reason)


if __name__ == "__main__":
    build()
