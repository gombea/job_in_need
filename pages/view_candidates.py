import streamlit as st
from django.db.models import Q

from streamlit_common import AppliedJob, page_heading, setup_page, signed_in_customer, top_navigation

setup_page("Candidates")
customer = signed_in_customer(require_admin=True)
top_navigation(customer, admin=True)
page_heading("Candidate applications", "Search applicants by candidate, email, job title, or company.")

search = st.text_input("Search candidates", placeholder="Name, email, job, or company")
applications = AppliedJob.objects.select_related("customer", "job").order_by("-applied_at")
if search.strip():
    term = search.strip()
    applications = applications.filter(
        Q(customer__username__icontains=term)
        | Q(customer__email__icontains=term)
        | Q(job__job_title__icontains=term)
        | Q(job__company_name__icontains=term)
    )
st.metric("Applications found", applications.count())
for application in applications:
    candidate = application.customer
    job = application.job
    with st.container(border=True):
        left, right = st.columns([3, 2])
        with left:
            st.subheader(candidate.username)
            st.write(f"{candidate.email} · {candidate.mobile}")
            st.caption(candidate.address)
        with right:
            st.markdown(f"**{job.job_title}**")
            st.write(job.company_name)
            st.caption(f"Applied {application.applied_at.strftime('%b %d, %Y at %I:%M %p')}")
if not applications.exists():
    st.info("No candidate applications match your search." if search.strip() else "No applications received yet.")
