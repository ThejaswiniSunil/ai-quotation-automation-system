import os
import theme
import streamlit as st, pandas as pd
import engine as E

st.set_page_config(page_title="Procurement", page_icon="🧾", layout="wide")
theme.apply()
theme.hero("Procurement Intelligence", "Supplier prices collected from LPOs: latest, lowest, highest and trend per material. These prices can drive the quotation rates.")
if "lpos" not in st.session_state: st.session_state.lpos = E.generate_lpos()
L = st.session_state.lpos
months = st.sidebar.slider("Look-back (months)", 3, 18, 12)
st.sidebar.caption("Demo uses synthetic LPOs. Upload real ones below.")
S = E.price_summary(L, months)

k = st.columns(4)
for col, (lab, val) in zip(k, [("LPOs on file", L.lpo_no.nunique()), ("Suppliers", L.supplier.nunique()), ("Materials tracked", len(S)),
                               ("Biggest rise vs avg", f"{S['vs avg %'].max():+.1f}%")]):
    col.markdown(f"**{lab}**\n\n### {val}")

st.subheader("Price alerts")
alerts = S[S["vs avg %"] > 8].sort_values("vs avg %", ascending=False)
for _, r in alerts.iterrows():
    st.write(f"⚠️ **{r.Material}**: latest price {r.Latest:,.2f}/{r.Unit} from {r['Latest supplier']} is {r['vs avg %']:+.1f}% above your average. Lowest recently: {r.Lowest:,.2f} ({r['Lowest supplier']}).")
if alerts.empty: st.write("✅ No unusual price increases in this period.")

st.subheader("Price summary by material")
st.dataframe(S.drop(columns=["Code"]), hide_index=True)

st.subheader("Supplier comparison")
names = dict(zip(S.Code, S.Material)); pick = st.selectbox("Material", S.Code, format_func=names.get)
g = L[(L.code == pick) & (pd.to_datetime(L.date) >= pd.Timestamp("2026-11-30") - pd.DateOffset(months=months))].copy(); g["date"] = pd.to_datetime(g["date"])
t = g.sort_values("date").groupby("supplier").agg(Orders=("lpo_no", "nunique"), Last_price=("unit_price", "last"), Last_order=("date", "max"),
                                                  Average=("unit_price", "mean"), Lowest=("unit_price", "min"), Highest=("unit_price", "max")).sort_values("Last_price").round(2)
t["Last_order"] = t["Last_order"].dt.date; t.insert(0, "Rank", ["🏆 Cheapest"] + [""] * (len(t) - 1))
st.dataframe(t)
if len(t) > 1: st.info(f"Buying from {t.index[0]} instead of {t.index[-1]} would save about {(1 - t.Last_price.iloc[0] / t.Last_price.iloc[-1]):.0%} per unit at current prices.")
st.line_chart(g.pivot_table(index="date", columns="supplier", values="unit_price").sort_index().ffill())

st.subheader("Add a new LPO")
live = bool(os.getenv("ANTHROPIC_API_KEY"))
up = st.file_uploader("Upload LPO (PDF, image, Excel or CSV)", type=["pdf", "png", "jpg", "jpeg", "xlsx", "csv"])
c1, c2 = st.columns(2)
new = None
if up and c1.button("🔍 Extract with AI", disabled=not live): 
    try: new = E.extract_lpo(up.getvalue(), up.name)
    except Exception as e: st.error(f"Extraction failed: {e}")
if not live: st.caption("Live extraction needs an ANTHROPIC_API_KEY. You can still try the demo with a sample LPO.")
if c2.button("📎 Use sample LPO (simulated extraction)"): new = E.extract_lpo(sample=True)
if new is not None: st.session_state.pending = new
if "pending" in st.session_state:
    st.write("**Extracted lines, please check:**"); st.dataframe(st.session_state.pending, hide_index=True)
    if st.button("✅ Add to procurement database"):
        st.session_state.lpos = pd.concat([L, st.session_state.pending], ignore_index=True); del st.session_state["pending"]; st.rerun()
st.download_button("⬇️ Download all LPO data (CSV)", L.to_csv(index=False), "lpo_data.csv")
