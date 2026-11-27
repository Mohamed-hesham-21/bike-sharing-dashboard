from pathlib import Path

import streamlit as st

from config.my_info import PROFILE as P
from utils.utils import footer, profile_links, sidebar_profile

sidebar_profile()

st.title("👤 About")

photo = Path(__file__).parent.parent / P["photo"] if P.get("photo") else None
left, right = st.columns([1, 3], vertical_alignment="center")
with left:
    if photo and photo.exists():
        st.image(str(photo), width=180)
    else:
        st.markdown("<div style='font-size:96px;text-align:center'>🚲</div>", unsafe_allow_html=True)
with right:
    st.header(P["name"])
    if P.get("role"):
        st.markdown(f"**{P['role']}**")
    if P.get("bio"):
        st.write(P["bio"])

links = profile_links()
if links:
    for c, (label, url) in zip(st.columns(max(len(links), 4)), links):
        c.link_button(label, url, width="stretch")

academic = [("University", P.get("university")), ("Course", P.get("course")), ("Instructor", P.get("instructor"))]
academic = [(k, v) for k, v in academic if v]
if academic:
    st.subheader("Academic context")
    for k, v in academic:
        st.markdown(f"- **{k}:** {v}")

if P.get("skills"):
    st.subheader("Skills used")
    st.markdown(" ".join(f"`{s}`" for s in P["skills"]))

st.subheader("About this project")
st.markdown("""
**Question:** what drives bike-sharing demand in Washington, D.C.?

**Data:** the UCI *Bike Sharing Dataset* (Capital Bikeshare), 17,379 hourly records from 2011 to 2012, with weather and calendar fields.

**Approach**
1. Audited the data for missing hours, sensor faults and mislabelled seasons.
2. Explored hourly, weekly, seasonal and weather patterns for casual and registered riders.
3. Tested the patterns statistically (see the **Formulas** page).
4. Built this interactive dashboard so anyone can filter and explore the results.

**Pages**
- **Dashboard:** KPIs, filters, charts and conclusions.
- **Formulas:** every method as a formula with its live value from the data.
- **About:** who built this and why.
""")

footer()
