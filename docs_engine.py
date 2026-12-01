"""Role-aware document search. Permission filter runs BEFORE retrieval, so restricted text never reaches the answer step."""
import os, re, math
ROLES = ["Estimator", "Procurement", "Site Engineer", "Designer", "Finance", "Director"]
ALL = "All staff"
DOCS = [  # (title, type, visible to, paragraphs): SAMPLE CONTENT for the demo
 ("Quotation Approval Matrix", "Policy", {"Estimator", "Finance", "Director"}, [
  "Quotations up to AED 100,000 can be issued by the senior estimator after a second-person check.",
  "Quotations between AED 100,000 and AED 500,000 require approval from the Commercial Manager before issue.",
  "Quotations above AED 500,000 require Director sign-off and a finance review of the payment terms."]),
 ("Margin & Pricing Policy", "Policy", {"Estimator", "Director"}, [
  "The minimum gross margin on any fit-out quotation is 12%. Retail and hospitality projects with tight programmes should be priced at 15% or above.",
  "Discounts above 5% need Director approval. Provisional sums must be clearly marked and excluded from the margin calculation."]),
 ("LPO & Purchasing Procedure", "Procedure", {"Procurement", "Finance", "Director"}, [
  "A Local Purchase Order (LPO) must be issued and signed before any material is delivered to site. Purchases above AED 25,000 require at least three supplier quotations.",
  "Urgent purchases may use a verbal order only with Commercial Manager approval, and the LPO must follow within 24 hours."]),
 ("Supplier Payment Terms", "Policy", {"Procurement", "Finance", "Director"}, [
  "Standard supplier payment terms are 60 days from the invoice date. Early payment discounts above 2% should be reported to Finance.",
  "Approved suppliers are reviewed every 12 months for price, delivery and quality."]),
 ("Invoice INV-8841, Emirates Gypsum Trading", "Receipt", {"Procurement", "Finance", "Director"}, [
  "Invoice INV-8841 dated 14 October 2026 from Emirates Gypsum Trading: 300 sqm gypsum board and framing at AED 61.50 per sqm. Total AED 18,450 excluding VAT. Project: Media City office."]),
 ("Invoice INV-2207, Dubai Timber House", "Receipt", {"Procurement", "Finance", "Director"}, [
  "Invoice INV-2207 dated 2 November 2026 from Dubai Timber House: 12 solid-core timber doors at AED 1,320 each. Total AED 15,840 excluding VAT. Project: boutique retail unit."]),
 ("Fire-Stopping Method Statement", "Method statement", {"Site Engineer", "Director"}, [
  "Fire-stopping must be installed wherever services penetrate fire-rated walls, floors or ceilings. Use only approved intumescent sealant or fire-rated collars that match the rating of the element.",
  "Seal the opening, install the system to the manufacturer's depth, photograph each penetration before the ceiling is closed, and record it on the fire-stopping log."]),
 ("Gypsum Partition Installation Guide", "Manual", {"Site Engineer", "Designer", "Director"}, [
  "Fix the floor and ceiling tracks first, then install studs at 600 mm centres. Double-skin partitions use two layers of 12.5 mm board with staggered joints.",
  "Insulation and services must be inspected before the second side is boarded. Joints are taped and finished to the level in the finish schedule."]),
 ("Hot Work Permit Procedure", "Safety", {ALL}, [
  "Hot work such as cutting or welding requires a signed permit before starting. A fire watch must remain on site for 30 minutes after the work finishes."]),
 ("Material Approval Submittals", "Procedure", {"Designer", "Site Engineer", "Estimator", "Director"}, [
  "No finish material may be ordered until the client or consultant has approved the sample board. Submit samples with product data sheets and allow five working days for approval."]),
 ("Handover & Defects Liability", "Procedure", {"Site Engineer", "Finance", "Director"}, [
  "Handover requires a closed snag list, as-built drawings, O&M manuals and warranties. The defects liability period is 12 months from the handover date.",
  "Ten percent retention is released after the defects liability period ends."]),
 ("Landlord & Authority Approvals", "Procedure", {"Site Engineer", "Designer", "Director"}, [
  "Before starting a fit-out, obtain the landlord's no-objection certificate and approved drawings. MEP changes may also need authority approval, so allow time in the programme."]),
 ("Finish Catalogue: Paints & Boards", "Catalogue", {"Designer", "Estimator", "Procurement", "Director"}, [
  "Matt emulsion in 120 colours is supplied by Colour Palace Trading. Lead time is three days for stocked colours and two weeks for custom tints."]),
 ("Project Cost Report: Media City Office", "Finance report", {"Finance", "Director"}, [
  "Budget AED 610,000, committed cost AED 538,000, forecast margin 14.2%. The main overrun is MEP, 6% above budget because of additional ducting."]),
 ("Annual Leave & HR Handbook", "HR", {ALL}, [
  "Employees receive 30 calendar days of annual leave per year. Leave requests should be submitted at least two weeks in advance through the line manager."]),
 ("Staff Compensation Bands", "HR (confidential)", {"Director"}, [
  "Senior estimator band is AED 14,000 to 18,000 per month. Site engineer band is AED 11,000 to 15,000 per month. Salary bands are reviewed each January."]),
]
EXAMPLES = {
 "Estimator": ["What approval is needed for a quote above AED 500,000?", "What is the minimum margin?"],
 "Procurement": ["How many quotations for a purchase above AED 25,000?", "How much was the Emirates Gypsum invoice?"],
 "Site Engineer": ["How do I install fire-stopping?", "How long is the defects liability period?"],
 "Designer": ["How long does material approval take?", "Lead time for custom paint colours?"],
 "Finance": ["What is the forecast margin on Media City?", "What are the supplier payment terms?"],
 "Director": ["What are the salary bands?", "Where is the Media City cost overrun?"],
}
STOP = set("a an the is are was were of to for in on at and or how what which who do does did i we you it be by with from this that can my our".split())
def tok(t): return [w[:-1] if len(w) > 3 and w.endswith("s") else w for w in re.findall(r"[a-z0-9]+", t.lower()) if w not in STOP]
CH = [{"title": d[0], "type": d[1], "roles": d[2], "text": p} for d in DOCS for p in d[3]]
DF = {}
for c in CH:
    c["tf"] = {}
    for w in tok(c["text"] + " " + c["title"]): c["tf"][w] = c["tf"].get(w, 0) + 1
    for w in c["tf"]: DF[w] = DF.get(w, 0) + 1
def _w(c, w): return (1 + math.log(c["tf"][w])) * math.log(1 + len(CH) / DF[w])
def can(role, roles): return ALL in roles or role in roles
def accessible(role): return [d for d in DOCS if can(role, d[2])]

def search(q, role, k=3):
    """Filter by role first, then rank. Returns (hits, n_visible_docs, n_excluded_docs)."""
    qt = [w for w in tok(q) if w in DF]; hits = []
    for c in CH:
        if not can(role, c["roles"]): continue
        norm = math.sqrt(sum(_w(c, w) ** 2 for w in c["tf"]))
        s = sum(_w(c, w) for w in set(qt) if w in c["tf"]) / norm if norm else 0
        if s > 0: hits.append((round(s, 3), c))
    hits = sorted(hits, key=lambda x: -x[0])[:k]
    return hits, len(accessible(role)), len(DOCS) - len(accessible(role))

def answer(q, hits, role):
    if not hits or hits[0][0] < 0.25: return None, "none"
    if os.getenv("ANTHROPIC_API_KEY"):
        try:
            import anthropic
            src = "\n".join(f"[{i}] ({c['title']}) {c['text']}" for i, (_, c) in enumerate(hits, 1))
            m = anthropic.Anthropic().messages.create(model="claude-sonnet-5-5", max_tokens=400,
                system="You are the internal knowledge assistant of an interior design and fit-out company. Answer ONLY from the numbered sources. Cite sources like [1]. If they do not answer the question, say you could not find it. Be concise.",
                messages=[{"role": "user", "content": f"Sources:\n{src}\n\nQuestion from a {role}: {q}"}])
            return m.content[0].text, "AI-written answer"
        except Exception: pass
    top = hits[0][1]["title"]; ps = sorted((c for _, c in hits if c["title"] == top), key=CH.index)
    txt = ps[0]["text"] if len(ps) == 1 else "\n".join("- " + c["text"] for c in ps)
    return txt, "Matching passages (connect an API key for written answers)"
