import streamlit as st
from django.db.models import Q

from streamlit_common import JobNotification, page_heading, render_job_card, setup_page, signed_in_customer, top_navigation

setup_page("Browse jobs")
customer = signed_in_customer()
top_navigation(customer)
page_heading("Find your next role", f"Welcome, {customer.username}. Search opportunities that fit your goals.")

with st.form("job_search"):
    first, second, third = st.columns(3)
    query = first.text_input("Title or company", placeholder="e.g. Python developer")
    location = second.text_input("Location", placeholder="e.g. Bengaluru or Remote")
    skills = third.text_input("Skills", placeholder="e.g. Django, SQL")
    fourth, fifth = st.columns(2)
    experience = fourth.text_input("Experience", placeholder="e.g. Fresher, 3+ years")
    employment_type = fifth.selectbox("Employment type", ["All types", "Full-Time", "Part-Time", "Internship"])
    submitted = st.form_submit_button("Search jobs", type="primary")

jobs = JobNotification.objects.all().order_by("-posted_date")
if query.strip():
    jobs = jobs.filter(Q(job_title__icontains=query.strip()) | Q(company_name__icontains=query.strip()))
if location.strip():
    jobs = jobs.filter(job_location__icontains=location.strip())
if skills.strip():
    jobs = jobs.filter(required_skills__icontains=skills.strip())
if experience.strip():
    jobs = jobs.filter(experience_required__icontains=experience.strip())
if employment_type != "All types":
    jobs = jobs.filter(employment_type=employment_type)

st.subheader(f"{jobs.count()} job opportunities")
for job in jobs:
    render_job_card(job, key_prefix="browse")
if not jobs.exists():
    st.info("No jobs match those filters yet. Try changing your search.")
