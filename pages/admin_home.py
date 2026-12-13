import streamlit as st

from streamlit_common import AppliedJob, JobNotification, page_heading, setup_page, signed_in_customer, top_navigation

setup_page("Hiring dashboard")
customer = signed_in_customer(require_admin=True)
top_navigation(customer, admin=True)
page_heading("Hiring dashboard", "Manage job postings and review candidate activity.")
active_jobs = JobNotification.objects.filter(job_status="Active").count()
first, second, third, fourth = st.columns(4)
first.metric("Total jobs", JobNotification.objects.count())
second.metric("Active jobs", active_jobs)
third.metric("Applications", AppliedJob.objects.count())
fourth.metric("Candidates", AppliedJob.objects.values("customer_id").distinct().count())

st.subheader("Quick actions")
cards = st.columns(3)
if cards[0].button("＋ Post a new job", type="primary", use_container_width=True):
    st.switch_page("pages/add_job.py")
if cards[1].button("Manage posted jobs", use_container_width=True):
    st.switch_page("pages/manage_jobs.py")
if cards[2].button("View candidates", use_container_width=True):
    st.switch_page("pages/view_candidates.py")

st.subheader("Recently posted")
for job in JobNotification.objects.order_by("-posted_date")[:5]:
    with st.container(border=True):
        st.markdown(f"**{job.job_title}** · {job.company_name}")
        st.caption(f"{job.job_location} · {job.employment_type} · {job.job_status}")
