import os
import sys
import html
from pathlib import Path
from datetime import date
from urllib.parse import urlparse

import streamlit as st

PROJECT_DIR = Path(__file__).resolve().parent
if str(PROJECT_DIR) not in sys.path:
    sys.path.insert(0, str(PROJECT_DIR))

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "Job_i_need.settings")

import django

django.setup()

from delivery.models import AppliedJob, Customer, JobNotification, SavedJob


def setup_page(title):
    st.set_page_config(
        page_title=f"{title} | Job In Need",
        page_icon="💼",
        layout="wide",
        initial_sidebar_state="collapsed",
    )
    st.markdown(
        """
        <style>
        @import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700;800&family=Playfair+Display:wght@600;700&display=swap');
        .stApp { background: #f5f7fb; color: #17233c; }
        .stApp, .stApp p, .stApp label, .stApp input, .stApp textarea,
        .stApp button, .stApp select { font-family: 'DM Sans', sans-serif; }
        header[data-testid="stHeader"] { background: transparent; }
        .block-container { max-width: 1120px; padding-top: 2rem; padding-bottom: 3rem; }
        .brand { color: #17233c; font-size: 22px; font-weight: 800; margin: 0 0 22px; }
        .brand span { background: #f6c453; border-radius: 6px; padding: 2px 7px; }
        .eyebrow { color: #52617a; font-size: 12px; font-weight: 700; letter-spacing: .12em; text-transform: uppercase; }
        .page-title { color: #17233c; font-family: 'Playfair Display', serif; font-size: 38px; font-weight: 700; margin: 3px 0 5px; }
        .muted { color: #65728a; }
        div.stButton > button, div.stFormSubmitButton > button, a[data-testid="stLinkButton"] {
            border-radius: 10px; min-height: 43px; font-weight: 700;
        }
        div.stButton > button[kind="primary"], div.stFormSubmitButton > button[kind="primary"] {
            background: #263d75; border-color: #263d75; color: #fff;
        }
        div.stButton > button:hover, div.stFormSubmitButton > button:hover {
            border-color: #e7b53c; color: #17233c; background: #f6c453;
        }
        div[data-testid="stTextInput"] input, div[data-testid="stTextArea"] textarea,
        div[data-testid="stNumberInput"] input, div[data-testid="stDateInput"] input {
            border-radius: 9px;
        }
        div[data-testid="stForm"] {
            background: #fff; border: 1px solid #e6eaf1; border-radius: 16px; padding: 22px;
        }
        div[data-testid="stMetric"] {
            background: #fff; border: 1px solid #e6eaf1; border-radius: 14px; padding: 16px;
        }
        .job-card {
            background: #fff; border: 1px solid #e6eaf1; border-radius: 16px;
            padding: 20px; margin: 12px 0;
        }
        .job-card h3 { margin: 0 0 4px; color: #17233c; font-size: 21px; }
        .job-meta { color: #64718a; font-size: 14px; line-height: 1.8; }
        .status-pill { display: inline-block; border-radius: 20px; padding: 4px 10px;
            background: #e7f5eb; color: #267345; font-size: 12px; font-weight: 700; }
        .status-closed { background: #fff0ed; color: #a44235; }
        .form-card { background: #fff; border: 1px solid #e6eaf1; border-radius: 16px; padding: 22px; }
        @media (max-width: 700px) {
            .block-container { padding: 1.25rem 1rem 2rem; }
            .page-title { font-size: 30px; }
        }
        </style>
        """,
        unsafe_allow_html=True,
    )
    st.markdown('<div class="brand">Job <span>In</span> Need</div>', unsafe_allow_html=True)


def page_heading(title, subtitle=""):
    st.markdown(
        f'<div class="eyebrow">Job In Need</div><div class="page-title">{html.escape(title)}</div>',
        unsafe_allow_html=True,
    )
    if subtitle:
        st.markdown(f'<p class="muted">{html.escape(subtitle)}</p>', unsafe_allow_html=True)


def signed_in_customer(require_admin=False):
    username = st.session_state.get("username")
    if not username:
        st.warning("Please sign in to continue.")
        if st.button("Go to sign in", type="primary"):
            st.switch_page("pages/signin.py")
        st.stop()
    try:
        customer = Customer.objects.get(username=username)
    except Customer.DoesNotExist:
        st.session_state.pop("username", None)
        st.error("Your account could not be found. Please sign in again.")
        if st.button("Sign in"):
            st.switch_page("pages/signin.py")
        st.stop()
    is_admin = customer.username.lower() == "admin"
    if require_admin and not is_admin:
        st.error("This page is available to the administrator only.")
        if st.button("Browse jobs"):
            st.switch_page("pages/seeker_home.py")
        st.stop()
    return customer


def top_navigation(customer, admin=False):
    labels = (
        [("Dashboard", "pages/admin_home.py"), ("Manage jobs", "pages/manage_jobs.py"),
         ("Candidates", "pages/view_candidates.py")]
        if admin else
        [("Browse jobs", "pages/seeker_home.py"), ("Saved jobs", "pages/saved_jobs.py"),
         ("Applications", "pages/applications.py")]
    )
    columns = st.columns(len(labels) + 1)
    for column, (label, destination) in zip(columns, labels):
        if column.button(label, use_container_width=True):
            st.switch_page(destination)
    if columns[-1].button("Sign out", use_container_width=True):
        st.session_state.pop("username", None)
        st.session_state.pop("job_id", None)
        st.switch_page("pages/signin.py")


def render_job_card(job, show_actions=True, key_prefix="job"):
    status_class = "status-pill" if job.job_status == "Active" else "status-pill status-closed"
    st.markdown(
        f"""
        <div class="job-card">
          <div class="{status_class}">{html.escape(job.job_status)}</div>
          <h3>{html.escape(job.job_title)}</h3>
          <div class="job-meta"><strong>{html.escape(job.company_name)}</strong> · {html.escape(job.job_location)} · {html.escape(job.employment_type)}<br>
          {html.escape(job.job_role)} · {html.escape(job.experience_required)} · {html.escape(job.salary_package)}<br>
          Skills: {html.escape(job.required_skills)}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )
    if show_actions:
        columns = st.columns([1, 1, 1, 4])
        if columns[0].button("Details", key=f"{key_prefix}_details_{job.pk}"):
            st.session_state.job_id = job.pk
            st.switch_page("pages/job_details.py")
        if columns[1].button("Save", key=f"{key_prefix}_save_{job.pk}"):
            customer = signed_in_customer()
            SavedJob.objects.get_or_create(customer=customer, job=job)
            st.success("Job saved.")
        if columns[2].button("Apply", key=f"{key_prefix}_apply_{job.pk}"):
            customer = signed_in_customer()
            _, created = AppliedJob.objects.get_or_create(customer=customer, job=job)
            if created:
                st.success("Your application has been recorded.")
            else:
                st.info("You have already applied for this job.")
        if job.apply_link:
            columns[3].link_button("Company application page ↗", job.apply_link)


def job_form_values(job=None):
    existing = job
    with st.form("job_form"):
        first, second = st.columns(2)
        job_title = first.text_input("Job title *", value=existing.job_title if existing else "")
        company_name = second.text_input("Company name *", value=existing.company_name if existing else "")
        job_role = first.text_input("Job role *", value=existing.job_role if existing else "")
        employment_type = second.selectbox(
            "Employment type",
            ["Full-Time", "Part-Time", "Internship"],
            index=["Full-Time", "Part-Time", "Internship"].index(existing.employment_type)
            if existing and existing.employment_type in ["Full-Time", "Part-Time", "Internship"] else 0,
        )
        experience = first.text_input("Experience required *", value=existing.experience_required if existing else "")
        location = second.text_input("Location *", value=existing.job_location if existing else "")
        salary = first.text_input("Salary / package *", value=existing.salary_package if existing else "")
        openings = second.number_input(
            "Number of openings", min_value=1, step=1,
            value=existing.number_of_openings if existing else 1,
        )
        has_deadline = st.checkbox(
            "Set an application deadline",
            value=bool(existing and existing.application_deadline),
        )
        deadline = (
            st.date_input(
                "Application deadline",
                value=existing.application_deadline if existing and existing.application_deadline else date.today(),
            )
            if has_deadline
            else None
        )
        status = first.selectbox(
            "Job status",
            ["Active", "Closed"],
            index=["Active", "Closed"].index(existing.job_status)
            if existing and existing.job_status in ["Active", "Closed"] else 0,
        )
        skills = second.text_input("Required skills *", value=existing.required_skills if existing else "")
        apply_link = first.text_input("Apply link", value=existing.apply_link if existing else "")
        company_logo = second.text_input("Company logo URL", value=existing.company_logo if existing else "")
        description = st.text_area("Job description *", value=existing.job_description if existing else "", height=150)
        submitted = st.form_submit_button("Save job" if existing else "Publish job", type="primary", use_container_width=True)
    values = {
        "job_title": job_title.strip(),
        "company_name": company_name.strip(),
        "job_role": job_role.strip(),
        "employment_type": employment_type,
        "experience_required": experience.strip(),
        "job_location": location.strip(),
        "salary_package": salary.strip(),
        "number_of_openings": openings,
        "application_deadline": deadline,
        "job_status": status,
        "required_skills": skills.strip(),
        "apply_link": apply_link.strip(),
        "company_logo": company_logo.strip(),
        "job_description": description.strip(),
    }
    return submitted, values


def job_form_error(values):
    required_fields = (
        "job_title",
        "company_name",
        "job_role",
        "experience_required",
        "job_location",
        "salary_package",
        "required_skills",
        "job_description",
    )
    if any(not values[field] for field in required_fields):
        return "Complete all required fields before saving."

    field_limits = {
        "job_title": 200,
        "company_name": 200,
        "job_role": 150,
        "required_skills": 300,
        "experience_required": 100,
        "job_location": 150,
        "salary_package": 100,
    }
    for field, limit in field_limits.items():
        if len(values[field]) > limit:
            return f"{field.replace('_', ' ').capitalize()} must be {limit} characters or fewer."

    for field in ("apply_link", "company_logo"):
        value = values[field]
        if value:
            parsed_url = urlparse(value)
            if parsed_url.scheme not in ("http", "https") or not parsed_url.netloc:
                return f"Enter a valid http or https URL for {field.replace('_', ' ')}."
            if field == "company_logo" and len(value) > 500:
                return "Company logo URL must be 500 characters or fewer."
    return None
