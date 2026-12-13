import streamlit as st

from streamlit_common import JobNotification, job_form_error, job_form_values, page_heading, setup_page, signed_in_customer, top_navigation

setup_page("Edit job")
customer = signed_in_customer(require_admin=True)
top_navigation(customer, admin=True)
job_id = st.session_state.get("job_id")
job = JobNotification.objects.filter(pk=job_id).first() if job_id else None
if job is None:
    st.warning("Select a job from Manage jobs to edit it.")
    if st.button("Manage jobs", type="primary"):
        st.switch_page("pages/manage_jobs.py")
    st.stop()
page_heading("Edit job posting", f"{job.job_title} · {job.company_name}")
submitted, values = job_form_values(job)
if submitted:
    duplicate = JobNotification.objects.filter(company_name__iexact=values["company_name"]).exclude(pk=job.pk).exists()
    error = job_form_error(values)
    if error:
        st.error(error)
    elif duplicate:
        st.error("Another posting already uses this company name.")
    else:
        for field, value in values.items():
            setattr(job, field, value)
        job.save()
        st.session_state.job_saved_notice = "Job updated."
        st.rerun()

if st.session_state.get("job_saved_notice"):
    st.success(st.session_state.job_saved_notice)
    if st.button("Return to manage jobs", type="primary"):
        st.session_state.pop("job_saved_notice", None)
        st.switch_page("pages/manage_jobs.py")
