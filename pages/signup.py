import re

import streamlit as st

from streamlit_common import Customer, page_heading, setup_page

setup_page("Create account")

left, form_column, right = st.columns([0.6, 1.5, 0.6])
with form_column:
    page_heading("Create your account", "A few details, then you can start exploring jobs.")
    with st.form("signup_form"):
        username = st.text_input("Username *", placeholder="Choose a username")
        password = st.text_input("Password *", type="password", placeholder="6–20 characters")
        email = st.text_input("Email address *", placeholder="you@example.com")
        mobile = st.text_input("Mobile number *", placeholder="10-digit number")
        address = st.text_area("Address *", placeholder="Your address", height=90)
        submitted = st.form_submit_button("Create account", type="primary", use_container_width=True)

    if submitted:
        st.session_state.signup_success = False
        username = username.strip()
        email = email.strip()
        mobile = mobile.strip()
        address = address.strip()
        if not all((username, password, email, mobile, address)):
            st.error("Please complete all fields.")
        elif len(username) > 20 or len(password) > 20 or len(email) > 20 or len(mobile) > 10 or len(address) > 50:
            st.error("Please keep each entry within the field limits shown by the form.")
        elif len(password) < 6:
            st.error("Password must contain at least 6 characters.")
        elif not re.fullmatch(r"[0-9]{10}", mobile):
            st.error("Enter a valid 10-digit mobile number.")
        elif not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email):
            st.error("Enter a valid email address.")
        elif Customer.objects.filter(username=username).exists():
            st.error("That username is already in use. Please choose another.")
        else:
            Customer.objects.create(
                username=username,
                password=password,
                email=email,
                mobile=mobile,
                address=address,
            )
            st.session_state.signup_username = username
            st.session_state.signup_success = True

    if st.session_state.get("signup_success"):
        st.success("Account created. You can now sign in.")
        if st.button("Continue to sign in", type="primary", use_container_width=True):
            st.session_state.signup_success = False
            st.switch_page("pages/signin.py")
    st.caption("Already have an account?")
    if st.button("Sign in", use_container_width=True):
        st.switch_page("pages/signin.py")
    if st.button("Back to home", use_container_width=True):
        st.switch_page("landingpage.py")
