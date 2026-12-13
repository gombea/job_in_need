import streamlit as st

from streamlit_common import AppliedJob, SavedJob, page_heading, render_job_card, setup_page, signed_in_customer, top_navigation

setup_page("Saved jobs")
customer = signed_in_customer()
top_navigation(customer)
entries = list(SavedJob.objects.filter(customer=customer).select_related("job").order_by("-saved_at"))
page_heading("Your saved jobs", f"{len(entries)} opportunity{'ies' if len(entries) != 1 else ''} saved for later.")
if entries:
    if st.button("Apply to all saved jobs not yet applied", type="primary"):
        count = 0
        for entry in entries:
            _, created = AppliedJob.objects.get_or_create(customer=customer, job=entry.job)
            count += int(created)
        st.success(f"Recorded {count} new application{'s' if count != 1 else ''}.")
        st.rerun()
for entry in entries:
    job = entry.job
    render_job_card(job, show_actions=False, key_prefix="saved")
    buttons = st.columns([1, 1, 4])
    if buttons[0].button("View details", key=f"saved_details_{job.pk}"):
        st.session_state.job_id = job.pk
        st.switch_page("pages/job_details.py")
    if buttons[1].button("Remove", key=f"remove_saved_{job.pk}"):
        entry.delete()
        st.rerun()
    if job.apply_link:
        buttons[2].link_button("Company application page ↗", job.apply_link)
if not entries:
    st.info("You haven't saved any jobs yet. Browse jobs and select Save to keep them here.")
