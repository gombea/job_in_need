import streamlit as st

from streamlit_common import AppliedJob, JobNotification, SavedJob, page_heading, setup_page, signed_in_customer, top_navigation

setup_page("Job details")
customer = signed_in_customer()
top_navigation(customer)
job_id = st.session_state.get("job_id")
job = JobNotification.objects.filter(pk=job_id).first() if job_id else None
if job is None:
    st.warning("Choose a job from the listings to view its details.")
    if st.button("Browse jobs", type="primary"):
        st.switch_page("pages/seeker_home.py")
    st.stop()

page_heading(job.job_title, f"{job.company_name} · {job.job_location} · {job.employment_type}")
left, right = st.columns([2, 1])
with left:
    st.markdown('<div class="form-card">', unsafe_allow_html=True)
    st.subheader("Role overview")
    st.write(job.job_description)
    st.markdown("**Key skills**")
    st.write(job.required_skills)
    st.markdown("</div>", unsafe_allow_html=True)
with right:
    st.markdown('<div class="form-card">', unsafe_allow_html=True)
    st.markdown(f"**Role:** {job.job_role}")
    st.markdown(f"**Experience:** {job.experience_required}")
    st.markdown(f"**Salary:** {job.salary_package}")
    st.markdown(f"**Openings:** {job.number_of_openings}")
    st.markdown(f"**Deadline:** {job.application_deadline or 'Ongoing'}")
    st.markdown(f"**Status:** {job.job_status}")
    if job.company_logo:
        st.image(job.company_logo, width=160)
    st.markdown("</div>", unsafe_allow_html=True)

applied = AppliedJob.objects.filter(customer=customer, job=job).exists()
saved = SavedJob.objects.filter(customer=customer, job=job).exists()
actions = st.columns(3)
if applied:
    actions[0].button("Already applied", disabled=True, use_container_width=True)
elif actions[0].button("Apply for this job", type="primary", use_container_width=True):
    AppliedJob.objects.get_or_create(customer=customer, job=job)
    st.success("Your application has been recorded.")
    st.rerun()
if saved:
    actions[1].button("Saved", disabled=True, use_container_width=True)
elif actions[1].button("Save job", use_container_width=True):
    SavedJob.objects.get_or_create(customer=customer, job=job)
    st.success("Job saved to your list.")
    st.rerun()
if job.apply_link:
    actions[2].link_button("Company application page ↗", job.apply_link, use_container_width=True)
