import base64
import streamlit as st, pandas as pd
import engine as E

st.set_page_config(page_title="Auto Quotation", page_icon="🏗️", layout="wide")
import theme; theme.apply()
theme.hero("Automatic Quotation System", "Draft quotations from your own history: similar past projects, adapted quantities, supplier-based pricing and a client-ready PDF.")

@st.cache_data
def hist(): return E.generate_history()
H = hist()

with st.sidebar:
    st.header("Pricing controls")
    margin = st.slider("Margin %", 0, 40, 15) / 100
    disc = st.slider("Discount %", 0, 20, 0) / 100
    price_mode = st.selectbox("Material pricing", ["Rate card", "Latest supplier price", "Average (12m)", "Lowest (12m)"], help="Supplier options use the LPO data on the Procurement page")
    st.metric("Past quotations in memory", len(H))
    with st.expander("⏱️ Time & cost saved (enter their numbers)"):
        qpw = st.number_input("Quotations sent per week", 1, 200, 10)
        hrs = st.number_input("Hours per quotation today", 0.5, 40.0, 3.0, 0.5)
        mins = st.number_input("Minutes to review a system draft", 5, 300, 30, 5)
        rate_h = st.number_input("Estimator cost per hour (AED)", 20, 1000, 150, 10)
        saved = max(0.0, hrs - mins / 60) * qpw
        st.markdown(f"**{saved:,.0f} hours saved per week**  \n**{saved * 48:,.0f} hours per year**  \n**AED {saved * 48 * rate_h:,.0f} per year**")
        st.caption("Estimate from the numbers above, over 48 working weeks. Not a guarantee.")
    st.caption("Demo runs on synthetic history. Replace generate_history() with their real quotations.")

def get_rates():
    if price_mode == "Rate card": return None
    if "lpos" not in st.session_state: st.session_state.lpos = E.generate_lpos()
    return E.proc_rates(st.session_state.lpos, price_mode)

BRIEFS = {
 "Corporate office, Media City (400 sqm)": "Premium corporate office fit-out in Media City, 400 sqm. Gypsum ceiling, vinyl flooring, glass partitions, reception counter, pantry, LED lighting, power and data points and signage.",
 "Boutique retail, mall unit (150 sqm)": "Luxury boutique retail fit-out in a mall, 150 sqm. Porcelain flooring, feature wall paneling, aluminium shopfront glazing, reception counter, LED lighting, signage and fire sprinkler modification.",
 "Cafe / F&B outlet (180 sqm)": "Premium cafe fit-out, 180 sqm. Gypsum ceiling, porcelain tiles, kitchen joinery, plumbing fixtures, LED lighting, HVAC ducting, furniture and signage.",
 "Hotel VIP lounge (250 sqm)": "Luxury hotel VIP lounge fit-out, 250 sqm. Timber flooring, feature wall paneling, gypsum ceiling, reception counter, furniture, LED lighting, AC ducting and signage.",
 "Luxury villa (450 sqm)": "Luxury villa interior, 450 sqm. Porcelain and timber flooring, feature wall paneling, built-in wardrobes, kitchen joinery, bathroom fixtures, LED lighting, AC ducting and furniture.",
}
def _pick(): st.session_state.brief = BRIEFS[st.session_state.demo]
if "brief" not in st.session_state: st.session_state.brief = BRIEFS["Corporate office, Media City (400 sqm)"]
st.selectbox("Load an example brief", list(BRIEFS), key="demo", on_change=_pick)
brief = st.text_area("Client brief (paste or type)", key="brief", height=110)
client = st.text_input("Client name", "ABC Trading LLC")

if st.button("⚡ Generate quotation", type="primary"):
    spec, how = E.parse_brief(brief); st.session_state.update(spec=spec, how=how, client=client)
    df, top = E.build_quote(spec, H, get_rates()); st.session_state.update(df=df, top=top)

if "df" in st.session_state:
    spec, df, top = st.session_state.spec, st.session_state.df, st.session_state.top
    st.subheader("1. Understood brief"); st.caption(f"Extracted by: {st.session_state.how}")
    c = st.columns(4)
    spec["type"] = c[0].selectbox("Type", list(E.TYPES), list(E.TYPES).index(spec["type"]))
    spec["finish"] = c[1].selectbox("Finish", list(E.FINISH), list(E.FINISH).index(spec["finish"]))
    spec["area"] = c[2].number_input("Area (sqm)", 10, 5000, int(spec["area"]))
    c[3].write("**Scope detected**"); c[3].write(", ".join(spec["scope"]) or "none, using closest past quote")
    if st.button("🔄 Re-run with edited brief"):
        st.session_state.df, st.session_state.top = E.build_quote(spec, H, get_rates()); st.rerun()

    st.subheader("2. Most similar past quotations")
    st.dataframe(pd.DataFrame([{"Quote": h["id"], "Match": f"{s:.0%}", "Type": h["type"], "Finish": h["finish"],
                                "Area": h["area"], "Date": h["date"], "Subtotal AED": f"{h['subtotal']:,.0f}"} for s, h in top]),
                 hide_index=True)
    st.caption(f"Base quote: **{top[0][1]['id']}** ({top[0][0]:.0%} match). Quantities scaled by area; rates from: {price_mode}.")

    st.subheader("3. Draft quotation (editable)")
    ed = st.data_editor(df, hide_index=True,
                        disabled=["Code", "Category", "Description", "Unit", "Amount", "Status", "Prev Qty", "Prev Rate"])
    ed["Amount"] = (ed["Qty"] * ed["Rate"]).round(2)
    tot = E.totals(ed, margin, disc)
    left, right = st.columns([2, 1])
    with left:
        st.markdown("**AI review**")
        for f in E.flags(ed, spec, H, tot) or ["✅ No issues found"]: st.write(f)
        n = (ed.Status != "Same").sum(); st.info(f"{len(ed) - n} of {len(ed)} lines identical to the closest past quote; {n} adapted or new.")
    with right:
        for k, v in tot.items():
            st.markdown(f"### {k}: {v:,.0f}" if k.startswith("TOTAL") else f"{k}: **{v:,.0f}**")
    client = st.session_state.client; fn = f"Quotation_{client.replace(' ', '_')}"
    pdf = E.to_pdf(ed, tot, spec, client); xl = E.to_excel(ed, tot, spec, client)
    st.subheader("4. Review, download & send")
    d1, d2 = st.columns(2)
    d1.download_button("📄 Download client PDF", pdf, fn + ".pdf", "application/pdf", type="primary")
    d2.download_button("📊 Download Excel BOQ (internal)", xl, fn + ".xlsx")
    with st.expander("👁️ Preview client PDF"):
        b64 = base64.b64encode(pdf).decode()
        try: st.pdf(pdf, height=680)
        except Exception: st.markdown(f'<iframe src="data:application/pdf;base64,{b64}" width="100%" height="680" style="border:0"></iframe>', unsafe_allow_html=True)
        st.caption("If the preview is blank in your browser, use the Download button.")
    with st.expander("✉️ Send to client by email"):
        to = st.text_input("Client email", placeholder="client@company.com")
        subj = st.text_input("Subject", f"Quotation - {spec['type']} fit-out - {client}")
        body = st.text_area("Message", f"Dear {client},\n\nPlease find attached our quotation for your {spec['type'].lower()} fit-out project.\n\nKindly let us know if you have any questions.\n\nBest regards,\n{E.COMPANY.get('short', 'Blue Camel')} {E.COMPANY.get('tagline', 'Interior Design & Fit Out')}", height=160)
        with_xl = st.checkbox("Also attach Excel BOQ", False)
        if st.button("📤 Send quotation"):
            try: cfg = dict(st.secrets["smtp"])
            except Exception: cfg = None
            files = [(fn + ".pdf", pdf, "application/pdf")] + ([(fn + ".xlsx", xl, "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")] if with_xl else [])
            if not to: st.warning("Enter the client's email address.")
            elif not cfg: st.info(f"Demo mode: no mail server is connected, so nothing was sent. In production this sends to {to} from the company mailbox with the PDF attached.")
            else:
                try: E.send_email(to, subj, body, files, cfg); st.success(f"Sent to {to}")
                except Exception as e: st.error(f"Email failed: {e}")
