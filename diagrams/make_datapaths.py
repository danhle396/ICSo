"""
CE2031 Project 23 - data-path diagrams, one per board scenario, in grayscale.

Each diagram is architecture_en.drawio with the blocks and wires of one
scenario drawn thick and black, everything else greyed out, and numbered
step badges. Output: diagrams/datapath/dp_<case>.drawio; export them with

    python diagrams\\make_datapaths.py
    python diagrams\\export_drawio.py datapath\\dp_*.drawio   (run from diagrams\\)
"""
import pathlib
import re

HERE = pathlib.Path(__file__).resolve().parent
SRC = HERE / "architecture_en.drawio"
OUT = HERE / "datapath"

DIM_STROKE, DIM_FONT, CONTAINER_FONT = "#C8C8C8", "#A0A0A0", "#707070"

# vertices: id -> badge number (None = highlighted, no badge)
# edges: ids drawn thick
# notes: (text, x, y, w, h) extra labels
CASES = {
    "normal": dict(
        v={"c1": 1, "c22": 2, "c21": 3, "c23": 4, "c24": 5, "c37": None,
           "c47": 6, "c49": None, "c36": None, "c45": 7, "c38": None,
           "c53": None, "c39": None, "c55": None},
        e=["c29", "c40", "c46", "c31", "c32", "c33", "c44", "c41", "c48",
           "c50", "c42", "c54", "c43", "c56"]),
    "reset": dict(
        v={"c2": 1, "c8": 2, "c13": 3, "c14": None, "c22": None, "c21": 4,
           "c23": None, "c37": None, "c47": 5, "c49": None, "c38": None,
           "c53": None, "c39": None, "c55": None},
        e=["c10", "c35", "c41", "c48", "c50", "c42", "c54", "c43", "c56"]),
    "pedestrian": dict(
        v={"c3": 1, "c9": 2, "c14": 3, "c20": 4, "c21": 5, "c23": 6,
           "c24": None, "c37": None, "c51": 7, "c39": None, "c55": 8},
        e=["c11", "c17", "c26", "c27", "c31", "c33", "c44", "c41", "c52",
           "c43", "c56"]),
    "emergency": dict(
        v={"c4": 1, "c14": 2, "c21": 3, "c23": 4, "c37": None, "c47": 5,
           "c49": None, "c51": None, "c38": None, "c53": None, "c39": None,
           "c55": None},
        e=["c16", "c25", "c31", "c32", "c41", "c48", "c50", "c52", "c42",
           "c54", "c43", "c56"]),
    "car_sensor": dict(
        v={"c5": 1, "c14": 2, "c21": 3, "c23": 4, "c24": 5, "c37": None,
           "c47": 6, "c49": None, "c39": None, "c55": None},
        e=["c18", "c25", "c31", "c32", "c33", "c44", "c41", "c48", "c50",
           "c43", "c56"],
        notes=[("hold", 700, 520, 50, 22)]),
    "fast": dict(
        v={"c6": 1, "c14": 2, "c22": 3, "c21": 4, "c23": 5, "c24": None,
           "c36": None, "c45": 6, "c39": None, "c55": 6},
        e=["c19", "c28", "c29", "c40", "c46", "c31", "c32", "c33", "c44",
           "c43", "c56"],
        notes=[("tick 10 Hz", 585, 197, 80, 22)]),
}


def set_style(style, **kv):
    for k, v in kv.items():
        if re.search(rf"(^|;){k}=", style):
            style = re.sub(rf"(^|;){k}=[^;]*", rf"\g<1>{k}={v}", style)
        else:
            style = style.rstrip(";") + f";{k}={v};"
    return style


def build(name, case):
    s = SRC.read_text(encoding="utf-8")
    geo = {m.group(1): tuple(float(m.group(i)) for i in (2, 3, 4, 5))
           for m in re.finditer(r'<mxCell id="(c\d+)"[^>]*vertex="1"[^>]*>\s*'
                                r'<mxGeometry (?=[^>]*x=)[^>]*?height="([\d.]+)" '
                                r'width="([\d.]+)" x="([\d.]+)" y="([\d.]+)"', s)}

    def restyle(m):
        tag = m.group(0)
        cid = re.search(r'id="([^"]+)"', tag).group(1)
        st = re.search(r'style="([^"]*)"', tag)
        if not st or cid in ("0", "1"):
            return tag
        style = st.group(1)
        if cid in ("c7", "c12"):
            style = set_style(style, strokeColor=DIM_STROKE, fontColor=CONTAINER_FONT)
        elif cid in case["v"] or cid in case["e"]:
            style = set_style(style, strokeColor="#000000", fontColor="#000000",
                              strokeWidth="3")
            if cid in case["v"] and "fontSize=11" not in style:  # pin boxes stay regular
                style = set_style(style, fontStyle="1")
        else:
            style = set_style(style, strokeColor=DIM_STROKE, fontColor=DIM_FONT)
        return tag.replace(st.group(0), f'style="{style}"')

    s = re.sub(r"<mxCell [^>]*>", restyle, s)

    extra = []
    for cid, num in case["v"].items():
        if num is None:
            continue
        h, w, x, y = geo[cid]
        extra.append(
            f'<mxCell id="b_{cid}" value="{num}" style="ellipse;whiteSpace=wrap;html=1;'
            f'fillColor=#000000;strokeColor=#FFFFFF;strokeWidth=2;fontColor=#FFFFFF;'
            f'fontStyle=1;fontSize=14;" vertex="1" parent="1">'
            f'<mxGeometry x="{x - 14}" y="{y - 14}" width="28" height="28" as="geometry"/></mxCell>')
    for i, (text, x, y, w, h) in enumerate(case.get("notes", [])):
        extra.append(
            f'<mxCell id="n{i}" value="{text}" style="rounded=0;whiteSpace=wrap;html=1;'
            f'fillColor=#FFFFFF;strokeColor=#000000;strokeWidth=2;fontColor=#000000;'
            f'fontStyle=1;fontSize=13;" vertex="1" parent="1">'
            f'<mxGeometry x="{x}" y="{y}" width="{w}" height="{h}" as="geometry"/></mxCell>')
    s = s.replace("</root>", "".join(extra) + "</root>", 1)
    s = s.replace('name="Architecture"', f'name="Data path: {name}"', 1)
    OUT.mkdir(exist_ok=True)
    (OUT / f"dp_{name}.drawio").write_text(s, encoding="utf-8")
    print("wrote", f"datapath/dp_{name}.drawio")


if __name__ == "__main__":
    for n, c in CASES.items():
        build(n, c)
