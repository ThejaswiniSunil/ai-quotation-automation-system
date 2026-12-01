import streamlit as st, pandas as pd
import theme, docs_engine as D

st.set_page_config(page_title="Ask Documents", page_icon="📚", layout="wide")
theme.apply()
theme.hero("Ask the Company Documents", "Manuals, procedures, receipts and policies in one place. Every person only gets answers from what their role is allowed to see.")

role = st.sidebar.selectbox("Signed in as", D.ROLES, index=0)
st.sidebar.caption("Demo sign-in. In production the role comes from the company login (Microsoft 365 / Google) and the document permissions.")
trace = st.sidebar.toggle("Show access-control trace", True)
vis = D.accessible(role)
st.sidebar.markdown(f"**{len(vis)} of {len(D.DOCS)} documents** visible to the {role} role")
st.sidebar.caption("All documents here are sample content.")

st.subheader(f"Ask as: {role}")
q = st.text_input("Your question", key="q", placeholder="e.g. What approval is needed for a quote above AED 500,000?")
cols = st.columns(len(D.EXAMPLES[role]))
for i, (c, e) in enumerate(zip(cols, D.EXAMPLES[role])):
    c.button(e, key=f"ex{role}{i}", on_click=lambda e=e: st.session_state.update(q=e))

if q:
    hits, n_vis, n_hid = D.search(q, role)
    ans, how = D.answer(q, hits, role)
    if trace: st.caption(f"🔒 Searched {n_vis} of {n_vis + n_hid} documents. {n_hid} restricted documents were excluded before searching.")
    with st.container(border=True):
        if ans:
            st.markdown(ans); st.caption(how)
        else:
            st.markdown(f"I couldn't find that in the documents available to the **{role}** role. If you need it, please ask your manager for access.")
    if ans:
        st.markdown("**Sources**")
        for s, c in hits[:2]:
            with st.expander(f"📄 {c['title']}  ·  {c['type']}"):
                st.markdown(f"> {c['text']}"); st.caption("Visible to: " + ", ".join(sorted(c["roles"])))

with st.expander(f"Documents the {role} role can access"):
    st.dataframe(pd.DataFrame([{"Document": d[0], "Type": d[1]} for d in vis]), hide_index=True)
