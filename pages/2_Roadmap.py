import theme
import streamlit as st, pandas as pd
st.set_page_config(page_title="Roadmap", page_icon="🗺️", layout="wide")
theme.apply()
theme.hero("From Demo to Production", "What this prototype proves, and what comes next once it runs on real company data.")
st.dataframe(pd.DataFrame([
 {"Phase": "1. Pilot on real data", "What happens": "Load 20-30 past quotations and recent LPOs; match item names and the PDF template", "Outcome": "Measure how close drafts are to what was actually sent", "Duration": "2-3 weeks"},
 {"Phase": "2. Estimator workflow", "What happens": "Logins, manager approval, version history, saved quotes in a database", "Outcome": "Used daily by the estimating team with an audit trail", "Duration": "3-4 weeks"},
 {"Phase": "3. Drawings to quantities", "What happens": "Read PDF/DWG plans to extract areas and counts automatically", "Outcome": "Quote starts from the client's design, not a typed brief", "Duration": "4-6 weeks"},
 {"Phase": "4. System integration", "What happens": "Connect ERP / accounting for LPOs, suppliers and project handover", "Outcome": "Procurement prices update the rate card automatically", "Duration": "3-5 weeks"},
]), hide_index=True)
st.subheader("In this demo vs in production")
st.dataframe(pd.DataFrame([
 {"Area": "Data", "Demo": "Synthetic quotes and LPOs", "Production": "Their quotations, rate card and LPOs"},
 {"Area": "Hosting", "Demo": "Public sample link", "Production": "Private, inside their environment with logins"},
 {"Area": "Input", "Demo": "Typed brief", "Production": "Brief plus drawings"},
 {"Area": "Pricing", "Demo": "Rule-based, explainable", "Production": "Same rules, tuned on their history and tested for accuracy"},
 {"Area": "Output", "Demo": "Generic PDF and Excel", "Production": "Their exact template and terms"},
]), hide_index=True)
st.info("Success measure for the pilot: the percentage of quotation lines and the total price the system gets within an agreed tolerance of the real quote, and the time an estimator needs to finalise a draft.")
