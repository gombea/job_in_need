import streamlit as st

from streamlit_common import JobNotification, page_heading, setup_page, signed_in_customer, top_navigation

setup_page("Manage jobs")
customer = signed_in_customer(require_admin=True)
top_navigation(customer, admin=True)
jobs = JobNotification.objects.all().order_by("-posted_date")
page_heading("Manage job postings", f"{jobs.count()} job notification{'s' if jobs.count() != 1 else ''}")
for job in jobs:
    with st.container(border=True):
        details, operations = st.columns([3, 1])
        with details:
            st.subheader(f"{job.job_title} · {job.company_name}")
            st.write(f"{job.job_role} · {job.job_location} · {job.employment_type}")
            st.caption(f"{job.experience_required} · {job.number_of_openings} openings · {job.salary_package} · {job.job_status}")
        with operations:
            if st.button("Edit", key=f"edit_{job.pk}", use_container_width=True):
                st.session_state.job_id = job.pk
                st.switch_page("pages/update_job.py")
            if st.button("Applications", key=f"manage_{job.pk}", use_container_width=True):
                st.session_state.job_id = job.pk
                st.switch_page("pages/view_manage.py")
            if st.button("Delete", key=f"delete_{job.pk}", use_container_width=True):
                st.session_state.delete_job_id = job.pk
                st.rerun()
        if st.session_state.get("delete_job_id") == job.pk:
            st.warning(f"Delete “{job.job_title}” and its saved/application records?")
            confirm, cancel = st.columns(2)
            if confirm.button("Confirm delete", key=f"confirm_delete_{job.pk}", type="primary"):
                job.delete()
                st.session_state.pop("delete_job_id", None)
                st.rerun()
            if cancel.button("Cancel", key=f"cancel_delete_{job.pk}"):
                st.session_state.pop("delete_job_id", None)
                st.rerun()
if not jobs.exists():
    st.info("No jobs have been posted yet.")
    if st.button("Post your first job", type="primary"):
        st.switch_page("pages/add_job.py")
