import streamlit as st

from streamlit_common import Customer, page_heading, setup_page

setup_page("Sign in")

left, form_column, right = st.columns([1, 1.1, 1])
with form_column:
    page_heading("Welcome back", "Sign in to find your next opportunity.")
    st.markdown('<div class="form-card">', unsafe_allow_html=True)
    with st.form("signin_form"):
        username = st.text_input(
            "Username",
            value=st.session_state.get("signup_username", ""),
            placeholder="Your username",
        ).strip()
        password = st.text_input("Password", type="password", placeholder="Your password")
        submitted = st.form_submit_button("Sign in", type="primary", use_container_width=True)
    st.markdown("</div>", unsafe_allow_html=True)

    if submitted:
        if not username or not password:
            st.error("Enter your username and password.")
        else:
            customer = Customer.objects.filter(username=username, password=password).first()
            if customer is None:
                st.error("We couldn't sign you in. Check your details or create an account.")
            else:
                st.session_state.username = customer.username
                st.session_state.pop("signup_username", None)
                st.success("Signed in successfully.")
                st.switch_page(
                    "pages/admin_home.py"
                    if customer.username.lower() == "admin"
                    else "pages/seeker_home.py"
                )

    st.caption("New to Job In Need?")
    if st.button("Create an account", use_container_width=True):
        st.switch_page("pages/signup.py")
    if st.button("Back to home", use_container_width=True):
        st.switch_page("landingpage.py")
