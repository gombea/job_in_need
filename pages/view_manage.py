import streamlit as st

from streamlit_common import AppliedJob, JobNotification, page_heading, setup_page, signed_in_customer, top_navigation

setup_page("Job applicants")
customer = signed_in_customer(require_admin=True)
top_navigation(customer, admin=True)
job_id = st.session_state.get("job_id")
job = JobNotification.objects.filter(pk=job_id).first() if job_id else None
if job is None:
    st.warning("Select a job from Manage jobs to view its applicants.")
    if st.button("Manage jobs", type="primary"):
        st.switch_page("pages/manage_jobs.py")
    st.stop()
page_heading("Job applicants", f"{job.job_title} · {job.company_name}")
applications = AppliedJob.objects.filter(job=job).select_related("customer").order_by("-applied_at")
st.caption(f"{applications.count()} application(s)")
for application in applications:
    candidate = application.customer
    with st.container(border=True):
        st.markdown(f"**{candidate.username}** · {candidate.email}")
        st.write(f"{candidate.mobile} · {candidate.address}")
        st.caption(f"Applied {application.applied_at.strftime('%b %d, %Y at %I:%M %p')}")
if not applications.exists():
    st.info("No applications received for this job yet.")
