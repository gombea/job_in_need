import streamlit as st

from streamlit_common import AppliedJob, page_heading, setup_page, signed_in_customer, top_navigation

setup_page("My applications")
customer = signed_in_customer()
top_navigation(customer)
applications = AppliedJob.objects.filter(customer=customer).select_related("job").order_by("-applied_at")
page_heading("Application history", "Keep track of the opportunities you've applied for.")
if not applications.exists():
    st.info("You haven't applied to any jobs yet.")
    if st.button("Browse jobs", type="primary"):
        st.switch_page("pages/seeker_home.py")
else:
    for application in applications:
        job = application.job
        with st.container(border=True):
            st.subheader(job.job_title)
            st.write(f"{job.company_name} · {job.job_role} · {job.job_location}")
            st.caption(f"Applied {application.applied_at.strftime('%b %d, %Y at %I:%M %p')}")
            if st.button("View job", key=f"application_job_{application.pk}"):
                st.session_state.job_id = job.pk
                st.switch_page("pages/job_details.py")
