import argparse
from pypdf import PdfReader

def full_name(obj):
    parts = []
    while obj is not None:
        t = obj.get("/T")
        if t is not None:
            parts.append(str(t))
        p = obj.get("/Parent")
        obj = p.get_object() if p is not None else None
    return ".".join(reversed(parts))

def inherited(obj, key):
    while obj is not None:
        if key in obj:
            return obj[key]
        p = obj.get("/Parent")
        obj = p.get_object() if p is not None else None
    return None

parser = argparse.ArgumentParser(description="List PDF form fields and their locations.")
parser.add_argument("pdf_file")
args = parser.parse_args()
reader = PdfReader(args.pdf_file)
rows = []
for page_num, page in enumerate(reader.pages, start=1):
    for annot in page.get("/Annots", []) or []:
        obj = annot.get_object()
        if obj.get("/Subtype") != "/Widget":
            continue
        rect = [float(v) for v in obj["/Rect"]]
        ftype = inherited(obj, "/FT")
        states = []
        ap = obj.get("/AP")
        if ap and "/N" in ap.get_object():
            n = ap["/N"].get_object()
            if hasattr(n, "keys"):
                states = [str(k) for k in n.keys() if str(k) != "/Off"]
        tip = inherited(obj, "/TU") or ""
        rows.append((page_num, -rect[3], rect[0], str(ftype), full_name(obj), states, str(tip)))

rows.sort()
print(f"{len(rows)} widgets\n")
for page_num, ny, x, ftype, name, states, tip in rows:
    print(f"p{page_num}  y={-ny:6.0f} x={x:6.0f}  {ftype:4}  {name}  {states or ''}  {tip}")