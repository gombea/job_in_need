import streamlit as st

st.set_page_config(
    page_title="Job In Need",
    page_icon="💼",
    layout="wide",
    initial_sidebar_state="collapsed"
)

# ---------- CSS ----------
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700;800&family=Playfair+Display:wght@500;600;700&display=swap');
.stApp, .stApp p, .stApp h1, .stApp h2, .stApp h3, .stButton button {font-family:'DM Sans',sans-serif;}
.stApp {background:#F2F5FF; color:#14213D;}
header[data-testid="stHeader"] {background:transparent;}
.block-container {max-width:1150px; padding-top:3rem;}

.brand {font-size:24px; font-weight:800; color:#14213D; margin-bottom:18px;}
.brand b {background:#FFC53D; padding:2px 8px; border-radius:6px;}

.hero {background:#2F46D8; border-radius:28px; padding:60px 52px;
       display:grid; grid-template-columns:1.4fr 1fr; gap:40px; align-items:center;}
.hero h1 {color:#fff; font-size:60px; line-height:1.05; font-weight:800; padding:0; margin:0 0 20px;}
.hero p {color:#E3E8FF; font-size:18px; line-height:1.7; max-width:480px; margin:0;}

.ticket {background:#fff; border-radius:14px; padding:16px 20px; margin:14px 0;
         border-left:10px solid #FFC53D; color:#14213D;}
.ticket strong {display:block; font-size:17px;}
.ticket small {color:#5B6580; font-size:13px;}
.t1 {transform:rotate(-3deg);}
.t2 {transform:rotate(2deg); margin-left:28px;}
.t3 {transform:rotate(-1deg);}
.sample {color:#E3E8FF; font-size:12px; text-align:right;}

.stButton > button {height:52px; border-radius:30px; font-weight:700; border:2px solid #14213D;}
.stButton > button[kind="primary"] {background:#14213D; color:#fff;}
.stButton > button[kind="secondary"] {background:#fff; color:#14213D;}
.stButton > button:hover {background:#FFC53D; color:#14213D; border-color:#FFC53D;}
.stButton > button:focus-visible {outline:3px solid #2F46D8; outline-offset:3px;}

.title {font-size:34px; font-weight:800; margin:60px 0 12px;}
.row {display:grid; grid-template-columns:1fr 1.5fr; gap:24px;
      padding:26px 0; border-top:2px solid #D5DCF5;}
.row strong {font-size:21px;}
.row span {color:#4B5570; font-size:16px; line-height:1.7;}

.banner {background:#FFC53D; border-radius:24px; padding:40px; margin-top:40px; text-align:center;}
.banner strong {display:block; font-size:30px; font-weight:800;}
.footer {text-align:center; color:#5B6580; font-size:13px; padding:32px 0 8px;}

@media (max-width:768px) {
  .hero {grid-template-columns:1fr; padding:36px 24px;}
  .hero h1 {font-size:40px;}
  .row {grid-template-columns:1fr; gap:6px;}
}
</style>
""", unsafe_allow_html=True)

# ---------- BRAND + HERO ----------
st.markdown("""
<div class="brand">Job <b>In</b> Need</div>
<div class="hero">
<div>
<h1>Your next job is waiting for you.</h1>
<p>Create your account, explore openings that match your skills and take the next step in your career.</p>
</div>
<div>
<div class="ticket t1"><strong>Software Developer</strong><small>Bangalore, full time</small></div>
<div class="ticket t2"><strong>UI Designer</strong><small>Remote, internship</small></div>
<div class="ticket t3"><strong>Test Engineer</strong><small>Hybrid, full time</small></div>
<div class="sample">Sample roles</div>
</div>
</div>
""", unsafe_allow_html=True)

# ---------- BUTTONS (same page URLs) ----------
st.write("")
col1, col2, col3 = st.columns([1.2, 1.2, 2.6])

with col1:
    if st.button("Create account", type="primary", use_container_width=True):
        st.switch_page("pages/signup.py")

with col2:
    if st.button("Sign in", type="secondary", use_container_width=True):
        st.switch_page("pages/signin.py")

# ---------- FEATURES, BANNER, FOOTER ----------
st.markdown("""
<div class="title">What you can do here</div>
<div class="row"><strong>Explore opportunities</strong><span>Discover job openings that match your interests, qualifications and skills.</span></div>
<div class="row"><strong>Build your future</strong><span>Take meaningful steps towards your professional goals and career growth.</span></div>
<div class="row"><strong>Connect with employers</strong><span>Find companies looking for talented people.</span></div>
<div class="banner"><strong>Your next opportunity awaits.</strong>Start exploring today and make your career goals a reality.</div>
<div class="footer">© 2026 Job In Need. All rights reserved.</div>
""", unsafe_allow_html=True)