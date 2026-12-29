"""Package the local county graph and the portable, single-file lab."""
import csv
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def build():
    graph = {}
    with (ROOT.parent / "adjacency.csv").open(encoding="utf-8-sig", newline="") as data:
        for a, b in csv.reader(data):
            graph.setdefault(a, set()).add(b)
            graph.setdefault(b, set()).add(a)
    ids = {n: i for i, n in enumerate(sorted(graph))}
    neighbors = [[ids[b] for b in sorted(graph[a] - {a})] for a in ids]
    payload = json.dumps([list(ids), neighbors], separators=(",", ":")).replace("<", r"\u003c")
    (ROOT / "graph.js").write_text("const countyGraph = " + payload + ";\n", encoding="utf-8")
    html = (ROOT / "index.html").read_text(encoding="utf-8")
    for filename in ("font.css", "style.css"):
        css = (ROOT / filename).read_text(encoding="utf-8")
        html = html.replace(f'<link rel="stylesheet" href="{filename}">', f"<style>{css}</style>")
    for filename in ("graph.js", "atlas.js", "engine.js", "map.js", "app.js"):
        js = (ROOT / filename).read_text(encoding="utf-8")
        html = html.replace(f'<script src="{filename}"></script>', f"<script>{js}</script>")
    notices = "\n".join((ROOT / name).read_text(encoding="utf-8") for name in ("OFL.txt", "SOURCES.md"))
    html = html.replace("</body>", "<!--\n" + notices.replace("--", "- -") + "\n-->\n</body>")
    (ROOT / "Hub_Search_Lab.html").write_text(html, encoding="utf-8")


if __name__ == "__main__":
    build()
