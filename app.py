import streamlit as st

st.set_page_config(page_title="Capital Bikeshare Explorer", page_icon="🚲", layout="wide")

pages = [
    st.Page("views/dashboard.py", title="Dashboard", icon="📊", default=True),
    st.Page("views/formulas.py", title="Formulas", icon="🧮"),
    st.Page("views/about.py", title="About", icon="👤"),
]
st.navigation(pages).run()
