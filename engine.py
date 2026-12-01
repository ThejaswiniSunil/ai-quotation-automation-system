"""Auto-quotation engine: parse brief -> retrieve similar past quotes -> adapt BOQ -> price -> flag."""
import io, os, re, json, random, datetime as dt
import pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment

# code: (description, unit, base rate AED, qty per sqm (None = 1 lump), category, keywords)
CAT = {
 "PRE-PRL": ("Preliminaries, approvals & site setup", "sqm", 22, 1.0, "Preliminaries", ["approval"]),
 "CEI-GYP": ("Gypsum false ceiling with paint finish", "sqm", 135, 0.9, "Ceiling", ["ceiling", "gypsum"]),
 "FLR-POR": ("Porcelain tile flooring", "sqm", 160, 0.7, "Flooring", ["porcelain", "tile"]),
 "FLR-VIN": ("Vinyl / LVT flooring", "sqm", 95, 0.5, "Flooring", ["vinyl", "lvt"]),
 "FLR-WOD": ("Engineered timber flooring", "sqm", 260, 0.35, "Flooring", ["timber floor", "parquet", "wooden floor"]),
 "WAL-PNT": ("Emulsion paint to walls", "sqm", 28, 2.6, "Finishes", ["paint"]),
 "WAL-PAN": ("Timber veneer wall paneling", "sqm", 420, 0.25, "Finishes", ["paneling", "veneer", "feature wall"]),
 "PAR-GYP": ("Gypsum partition, double skin", "sqm", 145, 0.5, "Partitions", ["partition"]),
 "PAR-GLS": ("Tempered glass partition 12mm", "sqm", 520, 0.1, "Partitions", ["glass"]),
 "ALU-GLZ": ("Aluminium & glazing works (shopfront / doors)", "sqm", 650, 0.06, "Glass & Aluminium", ["aluminium", "aluminum", "glazing", "shopfront", "storefront"]),
 "DOR-WOD": ("Solid-core timber door with ironmongery", "nos", 2400, 0.03, "Doors", ["door"]),
 "JOI-WRD": ("Built-in wardrobe", "lm", 1800, 0.03, "Joinery", ["wardrobe"]),
 "JOI-CTR": ("Reception / service counter", "ls", 9500, None, "Joinery", ["reception", "counter"]),
 "JOI-KIT": ("Kitchen / pantry joinery", "lm", 2200, 0.02, "Joinery", ["pantry", "kitchen"]),
 "ELE-LGT": ("LED lighting supply & install", "nos", 185, 0.35, "MEP", ["lighting", "led"]),
 "ELE-PWR": ("Power & data points", "nos", 150, 0.3, "MEP", ["power", "electrical", "data point"]),
 "HVC-DUC": ("AC ducting & diffusers modification", "sqm", 120, 0.8, "MEP", ["hvac", "ducting", " ac "]),
 "FIR-SPR": ("Fire sprinkler / alarm modification", "sqm", 45, 0.8, "MEP", ["fire", "sprinkler"]),
 "PLM-FIX": ("Plumbing & sanitary fixtures", "set", 3800, 0.01, "MEP", ["toilet", "plumbing", "sanitary", "bathroom"]),
 "FUR-LSE": ("Loose furniture package", "sqm", 350, 0.6, "FF&E", ["furniture"]),
 "SIG-SGN": ("Signage", "ls", 4500, None, "Signage", ["signage"]),
 "CLN-FIN": ("Final cleaning & handover", "sqm", 6, 1.0, "Preliminaries", ["cleaning"]),
}
CORE = ["PRE-PRL", "CLN-FIN", "CEI-GYP", "WAL-PNT", "ELE-LGT", "ELE-PWR"]
TYPES = {
 "Office": CORE + ["FLR-VIN", "PAR-GYP", "PAR-GLS", "DOR-WOD", "HVC-DUC", "FIR-SPR", "JOI-CTR", "JOI-KIT", "SIG-SGN", "FUR-LSE"],
 "Hospitality": CORE + ["FLR-POR", "FLR-WOD", "WAL-PAN", "ALU-GLZ", "HVC-DUC", "FIR-SPR", "PLM-FIX", "JOI-CTR", "FUR-LSE", "SIG-SGN"],
 "Retail": CORE + ["FLR-POR", "WAL-PAN", "ALU-GLZ", "HVC-DUC", "FIR-SPR", "JOI-CTR", "SIG-SGN"],
 "Restaurant": CORE + ["FLR-POR", "WAL-PAN", "HVC-DUC", "FIR-SPR", "PLM-FIX", "JOI-KIT", "JOI-CTR", "SIG-SGN", "FUR-LSE"],
 "Villa": CORE + ["FLR-POR", "FLR-WOD", "WAL-PAN", "DOR-WOD", "JOI-WRD", "JOI-KIT", "HVC-DUC", "PLM-FIX", "FUR-LSE"],
 "Clinic": CORE + ["FLR-VIN", "PAR-GYP", "DOR-WOD", "HVC-DUC", "FIR-SPR", "PLM-FIX", "JOI-CTR"],
}
FINISH = {"Standard": 1.0, "Premium": 1.25, "Luxury": 1.6}
OVERHEAD, VAT = 0.08, 0.05

def default_qty(code, area):
    f = CAT[code][3]
    return 1 if f is None else max(1, round(f * area))

def generate_history(n=40, seed=7):
    rnd, out = random.Random(seed), []
    for i in range(n):
        t = rnd.choice(list(TYPES)); fin = rnd.choice(list(FINISH)); area = rnd.randint(60, 600)
        age = rnd.randint(1, 30); drift = 1 - 0.004 * age  # older quotes used older (lower) rates
        lines = []
        for c in TYPES[t]:
            if c not in CORE[:2] and rnd.random() > 0.88: continue
            q = max(1, round(default_qty(c, area) * rnd.uniform(0.9, 1.1)))
            r = round(CAT[c][2] * FINISH[fin] * drift * rnd.uniform(0.97, 1.03), 2)
            lines.append({"code": c, "qty": q, "rate": r})
        sub = sum(l["qty"] * l["rate"] for l in lines)
        out.append({"id": f"Q-{2400 + i}", "client": f"Client {i + 1:02d}", "type": t, "finish": fin, "area": area,
                    "date": (dt.date(2026, 11, 30) - dt.timedelta(days=age * 20)).isoformat(),
                    "lines": lines, "subtotal": round(sub, 2)})
    return out

def parse_brief(text):
    """LLM extraction if ANTHROPIC_API_KEY is set; otherwise rule-based fallback."""
    if os.getenv("ANTHROPIC_API_KEY"):
        try:
            import anthropic
            msg = anthropic.Anthropic().messages.create(
                model="claude-sonnet-5-5", max_tokens=600,
                system="Extract a fit-out brief. Return ONLY JSON: {\"type\": one of %s, \"finish\": one of %s, "
                       "\"area\": number in sqm, \"scope\": list of codes from %s}" % (list(TYPES), list(FINISH), list(CAT)),
                messages=[{"role": "user", "content": text}])
            d = json.loads(re.sub(r"```json|```", "", msg.content[0].text).strip())
            if d.get("type") in TYPES and d.get("finish") in FINISH: return d, "LLM"
        except Exception:
            pass
    t = text.lower(); spec = {"type": "Office", "finish": "Standard", "area": 150, "scope": []}
    for k, kws in {"Hospitality": ["hotel", "lounge", "hospitality"], "Retail": ["retail", "shop", "store", "boutique", "showroom", "mall"], "Restaurant": ["restaurant", "cafe", "café", "diner", "f&b"],
                   "Villa": ["villa", "home", "apartment", "residential"], "Clinic": ["clinic", "dental", "medical"],
                   "Office": ["office", "workspace"]}.items():
        if any(w in t for w in kws): spec["type"] = k; break
    for k, kws in {"Luxury": ["luxury", "high-end", "high end"], "Premium": ["premium", "upscale"]}.items():
        if any(w in t for w in kws): spec["finish"] = k; break
    m = re.search(r"(\d[\d,\.]*)\s*(sqm|sq\.?\s*m|m2|sqft|sq\.?\s*ft|square)", t)
    if m:
        a = float(m.group(1).replace(",", "")); spec["area"] = round(a / 10.764) if "f" in m.group(2) else round(a)
    spec["scope"] = [c for c, v in CAT.items() if any(k in f" {t} " for k in v[5])]
    return spec, "Rules"

def similar(spec, history, k=3):
    res = []
    for h in history:
        hs, ss = {l["code"] for l in h["lines"]}, set(spec["scope"])
        s = 0.40 * (h["type"] == spec["type"]) + 0.20 * (h["finish"] == spec["finish"]) \
            + 0.25 * (1 - min(1, abs(h["area"] - spec["area"]) / max(h["area"], spec["area"]))) \
            + 0.15 * (len(hs & ss) / len(ss) if ss else 0.5)
        res.append((round(s, 3), h))
    return sorted(res, key=lambda x: -x[0])[:k]

def build_quote(spec, history, rates=None):
    top = similar(spec, history); base = top[0][1]; ratio = spec["area"] / base["area"]; prev = {l["code"]: l for l in base["lines"]}
    codes = list(prev) + [c for c in spec["scope"] if c not in prev]; lines = []
    for c in codes:
        d, unit, br, _, cat, _ = CAT[c]; rate = round((rates or {}).get(c, br) * FINISH[spec["finish"]], 2)
        if c in prev:
            qty = max(1, round(prev[c]["qty"] * (ratio if CAT[c][3] is not None else 1)))
            pq, pr = prev[c]["qty"], prev[c]["rate"]
            status = "Same" if qty == pq and abs(rate - pr) / pr < 0.03 else ("Rate changed" if qty == pq else "Qty adjusted")
        else:
            qty, pq, pr, status = default_qty(c, spec["area"]), None, None, "New item"
        lines.append({"Code": c, "Category": cat, "Description": d, "Unit": unit, "Qty": qty, "Rate": rate,
                      "Amount": round(qty * rate, 2), "Status": status, "Prev Qty": pq, "Prev Rate": pr})
    return pd.DataFrame(lines), top

def totals(df, margin=0.15, discount=0.0):
    sub = float(df["Amount"].sum()); oh = sub * OVERHEAD; mg = (sub + oh) * margin
    pre = sub + oh + mg; disc = pre * discount; net = pre - disc; vat = net * VAT
    return {"Subtotal": sub, f"Overhead ({OVERHEAD:.0%})": oh, f"Margin ({margin:.0%})": mg,
            f"Discount ({discount:.0%})": -disc, "Total before VAT": net, "VAT (5%)": vat, "TOTAL (AED)": net + vat}

def flags(df, spec, history, tot):
    out = []; same = [h for h in history if h["type"] == spec["type"]]; have = set(df["Code"])
    for c in {l["code"] for h in same for l in h["lines"]} - have:
        if sum(any(l["code"] == c for l in h["lines"]) for h in same) / len(same) >= 0.7:
            out.append(f"⚠️ Missing scope: {CAT[c][0]} appears in most past {spec['type']} quotes")
    if same:
        avg = sum(h["subtotal"] / h["area"] for h in same) / len(same); mine = tot["Subtotal"] / spec["area"]
        if abs(mine / avg - 1) > 0.3:
            out.append(f"⚠️ AED {mine:,.0f}/sqm vs historical avg {avg:,.0f}/sqm for {spec['type']} projects")
    for _, r in df[df.Status == "New item"].iterrows():
        out.append(f"🆕 {r.Description} not in closest past quote; quantity estimated, please verify")
    return out

def to_excel(df, tot, spec, client="Client"):
    wb = Workbook(); ws = wb.active; ws.title = "Quotation"
    ws["A1"] = "QUOTATION"; ws["A1"].font = Font(bold=True, size=16)
    ws["A2"] = f"{client} | {spec['type']} fit-out | {spec['finish']} | {spec['area']} sqm | {dt.date(2026, 11, 30)}"
    cols = ["Code", "Description", "Unit", "Qty", "Rate", "Amount"]
    for j, c in enumerate(cols, 1):
        x = ws.cell(4, j, c); x.font = Font(bold=True, color="FFFFFF"); x.fill = PatternFill("solid", fgColor="1F3A5F")
    for i, (_, r) in enumerate(df.iterrows(), 5):
        for j, c in enumerate(cols, 1): ws.cell(i, j, r[c])
    row = len(df) + 6
    for k, v in tot.items():
        ws.cell(row, 5, k).font = Font(bold=True); ws.cell(row, 6, round(v, 2)); row += 1
    for col, w in zip("ABCDEF", [11, 46, 8, 8, 12, 14]): ws.column_dimensions[col].width = w
    b = io.BytesIO(); wb.save(b); return b.getvalue()

# ---------- Branded PDF ----------
COMPANY = {"name": "BLUE CAMEL", "short": "Blue Camel", "tagline": "Interior Design & Fit Out",
           "address": "Umm Hurrair 2, R338 Building, Oud Metha Offices, 4th Floor, Office 421 &amp; 422, P.O. Box 102728, Dubai, UAE",
           "contact": "Tel: +971 4 324 8008 | Fax: +971 4 324 5885 | bluecamel.net", "color": "#1F3A5F"}  # add logo.png next to app.py to show their logo
TERMS = ["Validity: 30 days from the date of this quotation.",
         "Payment: 50% advance, 40% progress billing, 10% on handover.",
         "Exclusions: authority/landlord fees and NOC charges, furniture not listed, and any variation not stated above.",
         "Prices are in AED and exclude VAT unless shown. Quantities are subject to final measurement on site.",
         "Programme will be confirmed after design sign-off and material approval."]

def to_pdf(df, tot, spec, client="Client"):
    from reportlab.lib.pagesizes import A4
    from reportlab.lib import colors
    from reportlab.lib.units import mm
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
    brand = colors.HexColor(COMPANY["color"]); ss = getSampleStyleSheet()
    sm = ParagraphStyle("sm", parent=ss["Normal"], fontSize=8, leading=10)
    h = ParagraphStyle("h", parent=ss["Normal"], fontSize=20, textColor=brand, fontName="Helvetica-Bold")
    today = dt.date(2026, 11, 30); qno = f"BC-Q-{today:%Y%m%d}-{abs(hash(client)) % 900 + 100}"
    buf = io.BytesIO(); doc = SimpleDocTemplate(buf, pagesize=A4, leftMargin=15*mm, rightMargin=15*mm, topMargin=12*mm, bottomMargin=15*mm)
    left = Paragraph(COMPANY["name"], h)
    if os.path.exists("logo.png"):
        from reportlab.lib.utils import ImageReader
        from reportlab.platypus import Image
        iw, ih = ImageReader("logo.png").getSize(); left = Image("logo.png", width=50*mm, height=50*mm*ih/iw)
    el = [Table([[left, Paragraph(f"<b>QUOTATION</b><br/>No: {qno}<br/>Date: {today:%d %b %Y}<br/>Valid until: {today + dt.timedelta(days=30):%d %b %Y}", sm)],
                 [Paragraph(f"{COMPANY['tagline']}<br/>{COMPANY['address']}<br/>{COMPANY['contact']}", sm), ""]],
                colWidths=[110*mm, 70*mm], style=[("VALIGN", (0, 0), (-1, -1), "TOP"), ("LINEBELOW", (0, -1), (-1, -1), 1.5, brand)]),
          Spacer(1, 6*mm),
          Paragraph(f"<b>To:</b> {client}<br/><b>Project:</b> {spec['type']} fit-out, {spec['finish']} finish, approx. {spec['area']} sqm", ss["Normal"]),
          Spacer(1, 5*mm)]
    rows = [["#", "Description", "Unit", "Qty", "Rate (AED)", "Amount (AED)"]]
    for i, (_, r) in enumerate(df.iterrows(), 1):
        rows.append([i, Paragraph(r["Description"], sm), r["Unit"], f"{r['Qty']:,.0f}", f"{r['Rate']:,.2f}", f"{r['Amount']:,.2f}"])
    t = Table(rows, colWidths=[8*mm, 78*mm, 14*mm, 16*mm, 30*mm, 34*mm], repeatRows=1)
    t.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, 0), brand), ("TEXTCOLOR", (0, 0), (-1, 0), colors.white), ("FONTSIZE", (0, 0), (-1, -1), 8),
                           ("ALIGN", (3, 0), (-1, -1), "RIGHT"), ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                           ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F2F5F9")]), ("GRID", (0, 0), (-1, -1), 0.25, colors.lightgrey)]))
    el += [t, Spacer(1, 4*mm)]
    # client-facing totals: overhead and margin are folded into one "Project subtotal" line
    shown = tot["Total before VAT"]; vat = tot["VAT (5%)"]; disc = [v for k, v in tot.items() if k.startswith("Discount")][0]
    lines = [["Project subtotal", f"{shown - disc:,.2f}"]] + ([["Discount", f"{disc:,.2f}"]] if disc else []) + \
            [["Total before VAT", f"{shown:,.2f}"], ["VAT (5%)", f"{vat:,.2f}"], ["TOTAL (AED)", f"{tot['TOTAL (AED)']:,.2f}"]]
    tt = Table(lines, colWidths=[40*mm, 34*mm], hAlign="RIGHT")
    tt.setStyle(TableStyle([("FONTSIZE", (0, 0), (-1, -1), 9), ("ALIGN", (1, 0), (1, -1), "RIGHT"), ("FONTNAME", (0, -1), (-1, -1), "Helvetica-Bold"),
                            ("BACKGROUND", (0, -1), (-1, -1), brand), ("TEXTCOLOR", (0, -1), (-1, -1), colors.white)]))
    el += [tt, Spacer(1, 8*mm), Paragraph("<b>Terms &amp; Conditions</b>", ss["Normal"])]
    el += [Paragraph(f"{i}. {x}", sm) for i, x in enumerate(TERMS, 1)]
    el += [Spacer(1, 14*mm), Table([[f"For {COMPANY['short']}", "Accepted by client"], ["\n\n______________________", "\n\n______________________"], ["Name / Signature / Stamp", "Name / Signature / Date"]],
                                   colWidths=[90*mm, 90*mm], style=[("FONTSIZE", (0, 0), (-1, -1), 8)])]
    doc.build(el); return buf.getvalue()

def send_email(to, subject, body, attachments, cfg):
    """attachments: [(filename, bytes, 'application/pdf'), ...]; cfg: host, port, user, password"""
    import smtplib
    from email.message import EmailMessage
    m = EmailMessage(); m["From"] = cfg["user"]; m["To"] = to; m["Subject"] = subject; m.set_content(body)
    for name, data, mime in attachments:
        a, b = mime.split("/"); m.add_attachment(data, maintype=a, subtype=b, filename=name)
    with smtplib.SMTP(cfg["host"], int(cfg.get("port", 587))) as s:
        s.starttls(); s.login(cfg["user"], cfg["password"]); s.send_message(m)

# ---------- Procurement (LPO) intelligence ----------
MAT_SHARE = 0.55  # material cost is ~55% of the installed rate in the rate card
MATERIALS = {  # code: (material, suppliers)
 "CEI-GYP": ("Gypsum board & framing", ["Emirates Gypsum Trading", "Gulf Building Materials", "Metro Paints & Boards"]),
 "PAR-GYP": ("Partition boards & studs", ["Emirates Gypsum Trading", "Gulf Building Materials"]),
 "FLR-POR": ("Porcelain tiles", ["Al Noor Tiles LLC", "Gulf Building Materials", "Stone House Trading"]),
 "FLR-VIN": ("Vinyl / LVT planks", ["Al Noor Tiles LLC", "Floorline FZE"]),
 "FLR-WOD": ("Engineered timber flooring", ["Dubai Timber House", "Floorline FZE"]),
 "WAL-PNT": ("Emulsion paint", ["Metro Paints & Boards", "Gulf Building Materials", "Colour Palace Trading"]),
 "WAL-PAN": ("Timber veneer panels", ["Dubai Timber House", "Stone House Trading"]),
 "PAR-GLS": ("Tempered glass 12mm", ["Prime Glass FZE", "Al Safa Glass"]),
 "DOR-WOD": ("Solid-core timber doors", ["Dubai Timber House", "Prime Doors LLC"]),
 "ELE-LGT": ("LED fittings", ["Sparks Electrical Supplies", "Falcon Lighting"]),
 "ELE-PWR": ("Wiring devices & cables", ["Sparks Electrical Supplies", "Falcon Lighting"]),
 "HVC-DUC": ("Ducting & diffusers", ["Falcon HVAC Supplies", "Cool Air Trading"]),
}

def generate_lpos(n=140, seed=11):
    rnd = random.Random(seed); today = dt.date(2026, 11, 30)
    trend = {c: rnd.uniform(-0.002, 0.013) for c in MATERIALS}
    fac = {(c, s): rnd.uniform(0.92, 1.10) for c, (_, ss) in MATERIALS.items() for s in ss}
    by_sup = {}
    for c, (_, ss) in MATERIALS.items():
        for s in ss: by_sup.setdefault(s, []).append(c)
    rows = []
    for age in sorted((rnd.randint(0, 540) for _ in range(n)), reverse=True):
        d = today - dt.timedelta(days=age); mo = (540 - age) / 30; sup = rnd.choice(list(by_sup)); no = f"LPO-{3100 + len(rows) // 2}"
        for c in rnd.sample(by_sup[sup], min(len(by_sup[sup]), rnd.randint(1, 3))):
            p = CAT[c][2] * MAT_SHARE * fac[(c, sup)] * (1 + trend[c] * mo) * rnd.uniform(0.98, 1.02)
            rows.append({"lpo_no": no, "date": d.isoformat(), "supplier": sup, "code": c, "material": MATERIALS[c][0],
                         "unit": CAT[c][1], "qty": rnd.randint(40, 800), "unit_price": round(p, 2)})
    return pd.DataFrame(rows)

def price_summary(df, months=12):
    d = df.copy(); d["date"] = pd.to_datetime(d["date"]); d = d[d["date"] >= pd.Timestamp("2026-11-30") - pd.DateOffset(months=months)]; out = []
    for c, g in d.groupby("code"):
        g = g.sort_values("date"); last, lo, hi = g.iloc[-1], g.loc[g.unit_price.idxmin()], g.loc[g.unit_price.idxmax()]
        prior = g.iloc[:-1].unit_price.mean() if len(g) > 1 else last.unit_price
        out.append({"Code": c, "Material": last.material, "Unit": last.unit, "Latest": round(last.unit_price, 2), "Latest supplier": last.supplier,
                    "Last bought": last.date.date(), "Lowest": round(lo.unit_price, 2), "Lowest supplier": lo.supplier,
                    "Highest": round(hi.unit_price, 2), "Highest supplier": hi.supplier, "Average": round(g.unit_price.mean(), 2),
                    "Suppliers": g.supplier.nunique(), "vs avg %": round((last.unit_price / prior - 1) * 100, 1)})
    return pd.DataFrame(out)

def proc_rates(df, mode):
    """Quote base rate per code from supplier prices: material price / material share of installed rate."""
    col = {"Latest supplier price": "Latest", "Average (12m)": "Average", "Lowest (12m)": "Lowest"}[mode]
    return {r["Code"]: round(r[col] / MAT_SHARE, 2) for _, r in price_summary(df).iterrows()}

def match_code(name):
    w = set(re.findall(r"[a-z0-9]+", name.lower())); best, sc = "OTHER", 0
    for c, (m, _) in MATERIALS.items():
        s = len(w & set(re.findall(r"[a-z0-9]+", (m + " " + CAT[c][0]).lower())))
        if s > sc: best, sc = c, s
    return best

SAMPLE_LPO = {"lpo_no": "LPO-3999", "date": "2026-11-28", "supplier": "Emirates Gypsum Trading",
              "lines": [{"material": "Gypsum board 12.5mm & framing", "unit": "sqm", "qty": 300, "unit_price": 61.5},
                        {"material": "Partition boards and studs", "unit": "sqm", "qty": 150, "unit_price": 66.0}]}

def extract_lpo(data=None, filename="", sample=False):
    """Read an LPO (PDF / image / Excel / CSV) with Claude; sample=True simulates the extraction."""
    if sample: d = SAMPLE_LPO
    else:
        import anthropic, base64
        ext = filename.lower().rsplit(".", 1)[-1]; b64 = base64.b64encode(data).decode()
        if ext == "pdf": block = {"type": "document", "source": {"type": "base64", "media_type": "application/pdf", "data": b64}}
        elif ext in ("png", "jpg", "jpeg"): block = {"type": "image", "source": {"type": "base64", "media_type": "image/" + ("jpeg" if ext == "jpg" else ext), "data": b64}}
        else: block = {"type": "text", "text": (pd.read_excel(io.BytesIO(data)) if ext.startswith("xls") else pd.read_csv(io.BytesIO(data))).to_csv(index=False)}
        msg = anthropic.Anthropic().messages.create(model="claude-sonnet-5-5", max_tokens=1500, messages=[{"role": "user", "content": [block, {"type": "text",
              "text": 'Extract this purchase order. Return ONLY JSON: {"lpo_no": str, "date": "YYYY-MM-DD", "supplier": str, "lines": [{"material": str, "unit": str, "qty": number, "unit_price": number}]}'}]}])
        d = json.loads(re.sub(r"```json|```", "", msg.content[0].text).strip())
    return pd.DataFrame([{"lpo_no": d["lpo_no"], "date": d["date"], "supplier": d["supplier"], "code": match_code(l["material"]), "material": l["material"],
                          "unit": l["unit"], "qty": l["qty"], "unit_price": l["unit_price"]} for l in d["lines"]])
