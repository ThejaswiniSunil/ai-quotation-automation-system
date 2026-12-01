import streamlit as st, pandas as pd
import engine as E

st.set_page_config(page_title="Auto Quotation", page_icon="🏗️", layout="wide")
st.title("🏗️ Automatic Quotation System")
st.caption("Retrieves similar past quotations, adapts the BOQ, prices from the current rate card, and flags risks.")

@st.cache_data
def hist(): return E.generate_history()
H = hist()

with st.sidebar:
    st.header("Pricing controls")
    margin = st.slider("Margin %", 0, 40, 15) / 100
    disc = st.slider("Discount %", 0, 20, 0) / 100
    st.metric("Past quotations in memory", len(H))
    st.caption("Demo runs on synthetic history. Replace generate_history() with their real quotations.")

EX = "Premium office fit-out, 320 sqm. Gypsum ceiling, vinyl flooring, glass partitions, reception counter, pantry, LED lighting and signage."
brief = st.text_area("Client brief", EX, height=110)
client = st.text_input("Client name", "ABC Trading LLC")

if st.button("⚡ Generate quotation", type="primary"):
    spec, how = E.parse_brief(brief); st.session_state.update(spec=spec, how=how, client=client)
    df, top = E.build_quote(spec, H); st.session_state.update(df=df, top=top)

if "df" in st.session_state:
    spec, df, top = st.session_state.spec, st.session_state.df, st.session_state.top
    st.subheader("1. Understood brief"); st.caption(f"Extracted by: {st.session_state.how}")
    c = st.columns(4)
    spec["type"] = c[0].selectbox("Type", list(E.TYPES), list(E.TYPES).index(spec["type"]))
    spec["finish"] = c[1].selectbox("Finish", list(E.FINISH), list(E.FINISH).index(spec["finish"]))
    spec["area"] = c[2].number_input("Area (sqm)", 10, 5000, int(spec["area"]))
    c[3].write("**Scope detected**"); c[3].write(", ".join(spec["scope"]) or "none, using closest past quote")
    if st.button("🔄 Re-run with edited brief"):
        st.session_state.df, st.session_state.top = E.build_quote(spec, H); st.rerun()

    st.subheader("2. Most similar past quotations")
    st.dataframe(pd.DataFrame([{"Quote": h["id"], "Match": f"{s:.0%}", "Type": h["type"], "Finish": h["finish"],
                                "Area": h["area"], "Date": h["date"], "Subtotal AED": f"{h['subtotal']:,.0f}"} for s, h in top]),
                 hide_index=True, use_container_width=True)
    st.caption(f"Base quote: **{top[0][1]['id']}** ({top[0][0]:.0%} match). Quantities scaled by area; rates refreshed from the current rate card.")

    st.subheader("3. Draft quotation (editable)")
    ed = st.data_editor(df, hide_index=True, use_container_width=True,
                        disabled=["Code", "Category", "Description", "Unit", "Amount", "Status", "Prev Qty", "Prev Rate"])
    ed["Amount"] = (ed["Qty"] * ed["Rate"]).round(2)
    tot = E.totals(ed, margin, disc)
    left, right = st.columns([2, 1])
    with left:
        st.markdown("**AI review**")
        for f in E.flags(ed, spec, H, tot) or ["✅ No issues found"]: st.write(f)
        n = (ed.Status != "Same").sum(); st.info(f"{len(ed) - n} of {len(ed)} lines identical to the closest past quote; {n} adapted or new.")
    with right:
        for k, v in tot.items(): st.metric(k, f"{v:,.0f}") if k.startswith("TOTAL") else st.write(f"{k}: **{v:,.0f}**")
    fn = f"Quotation_{st.session_state.client.replace(' ', '_')}"
    d1, d2 = st.columns(2)
    d1.download_button("📄 Download client PDF", E.to_pdf(ed, tot, spec, st.session_state.client), fn + ".pdf", "application/pdf", type="primary")
    d2.download_button("📊 Download Excel BOQ (internal)", E.to_excel(ed, tot, spec, st.session_state.client), fn + ".xlsx")
