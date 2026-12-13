import streamlit as st

from streamlit_common import JobNotification, job_form_error, job_form_values, page_heading, setup_page, signed_in_customer, top_navigation

setup_page("Post a job")
customer = signed_in_customer(require_admin=True)
top_navigation(customer, admin=True)
page_heading("Post a new job", "Share a complete opportunity with job seekers.")
submitted, values = job_form_values()
if submitted:
    error = job_form_error(values)
    if error:
        st.error(error)
    elif JobNotification.objects.filter(company_name__iexact=values["company_name"]).exists():
        st.error("A job from this company already exists. Edit the existing posting instead.")
    else:
        values["posted_by"] = customer
        JobNotification.objects.create(**values)
        st.session_state.job_saved_notice = "Job published successfully."
        st.rerun()

if st.session_state.get("job_saved_notice"):
    st.success(st.session_state.job_saved_notice)
    if st.button("View all jobs", type="primary"):
        st.session_state.pop("job_saved_notice", None)
        st.switch_page("pages/manage_jobs.py")
