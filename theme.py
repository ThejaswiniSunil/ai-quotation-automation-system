"""Blue Camel look, matched to bluecamel.net: white and airy, navy #2B3456 headings/buttons, orange #E88711 logo, body #404040."""
import os
import streamlit as st

NAVY, ORANGE, TEXT, LIGHT = "#2B3456", "#E88711", "#404040", "#F6F7FA"

def apply():
    st.markdown(f"""<style>
@import url('https://fonts.googleapis.com/css2?family=Outfit:wght@300;400;500;600&display=swap');
.stMarkdown, .stTextInput input, .stTextArea textarea, .stNumberInput input, .stButton button, .stDownloadButton button, .stCaption, .stSelectbox, h1, h2, h3, label {{font-family:'Outfit',sans-serif !important;}}
.block-container {{padding-top:2rem; max-width:1250px;}}
h2, h3 {{color:{NAVY}; font-weight:500;}}
#MainMenu, footer {{visibility:hidden;}}
button[kind="primary"], [data-testid="stBaseButton-primary"] {{background:{NAVY}; border:none; border-radius:3px; text-transform:uppercase; letter-spacing:.03em; padding:.55rem 1.2rem;}}
button[kind="primary"]:hover, [data-testid="stBaseButton-primary"]:hover {{background:{ORANGE}; color:#fff;}}
.stButton button:not([kind="primary"]) {{border-radius:3px; border:1px solid #D9DCE6; color:{NAVY};}}
.stButton button:not([kind="primary"]):hover {{border-color:{ORANGE}; color:{ORANGE};}}
[data-testid="stSidebar"] {{border-right:1px solid #ECEEF4;}}
.bc-top {{display:flex; justify-content:space-between; align-items:center; padding-bottom:14px; border-bottom:1px solid #ECEEF4; margin-bottom:26px;}}
.bc-logo {{font-family:'Outfit',sans-serif; color:{ORANGE}; font-size:40px; font-weight:400; letter-spacing:-.01em; line-height:1;}}
.bc-tag {{color:{TEXT}; font-size:12px; letter-spacing:.14em; text-transform:uppercase;}}
.bc-title {{color:{NAVY}; font-family:'Outfit',sans-serif; font-size:44px; font-weight:500; line-height:1.15; margin:0 0 12px 0; max-width:900px;}}
.bc-sub {{color:{TEXT}; font-family:'Outfit',sans-serif; font-size:18px; font-weight:300; line-height:1.5; max-width:780px; margin-bottom:6px;}}
.bc-bar {{width:56px; height:4px; background:{ORANGE}; margin:18px 0 26px 0; border-radius:2px;}}
</style>""", unsafe_allow_html=True)

def hero(title, sub=""):
    logo = "" if os.path.exists("logo.png") else '<div class="bc-logo">bluecamel</div>'
    if os.path.exists("logo.png"): st.image("logo.png", width=190)
    st.markdown(f'<div class="bc-top">{logo}<div class="bc-tag">Interior Design &amp; Fit Out</div></div>'
                f'<div class="bc-title">{title}</div><div class="bc-sub">{sub}</div><div class="bc-bar"></div>', unsafe_allow_html=True)
