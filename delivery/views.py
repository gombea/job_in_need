from django.shortcuts import render, redirect, get_object_or_404
from django.http import HttpResponse, JsonResponse
from django.contrib.auth.hashers import check_password, make_password
from django.db import DatabaseError, IntegrityError, transaction
from .models import Customer, JobNotification, SavedJob, AppliedJob
from django.db.models import Q
from .chatbot import chatbot_response
import re
from collections import Counter, defaultdict
import json
import logging

logger = logging.getLogger(__name__)


def parse_salary_annual(value):
    """Convert common salary strings to an annual INR estimate, or None."""
    if not value:
        return None
    text = str(value).lower().replace(',', '')
    numbers = [float(n) for n in re.findall(r'\d+(?:\.\d+)?', text)]
    if not numbers:
        return None
    amount = sum(numbers) / len(numbers)

    if 'lpa' in text or 'lakh' in text or 'lac' in text:
        return amount * 100000
    if 'month' in text or re.search(r'\bpm\b|\b/m\b|per month', text):
        if 'k' in text:
            return amount * 1000 * 12
        return amount * 12
    if re.search(r'\b(c?tc)\b', text):
        return amount
    if 'k' in text:
        return amount * 1000 * 12
    if amount >= 10000:
        return amount
    if amount > 0:
        return amount * 100000
    return None


def split_skills(value):
    if not value:
        return []
    parts = re.split(r'[,\n;/|]+', str(value))
    return list(dict.fromkeys(p.strip() for p in parts if p.strip()))


def analytics(request, username):
    customer = get_object_or_404(Customer, username=username)
    if not request.session.get("authenticated") or request.session.get("user_username") != username:
        return redirect('open_signin')

    available = [job for job in JobNotification.objects.all() if (job.job_status or '').lower() != 'closed']

    employment = request.GET.get('employment', '').strip()
    role = request.GET.get('role', '').strip()
    company = request.GET.get('company', '').strip()
    location = request.GET.get('location', '').strip()
    salary_range = request.GET.get('salary_range', '').strip()

    def in_salary_range(job):
        if not salary_range:
            return True
        annual = parse_salary_annual(job.salary_package)
        if annual is None:
            return salary_range == 'unknown'
        lakhs = annual / 100000
        ranges = {
            'under-3': lakhs < 3,
            '3-6': 3 <= lakhs < 6,
            '6-10': 6 <= lakhs < 10,
            '10-plus': lakhs >= 10,
        }
        return ranges.get(salary_range, True)

    filtered = [
        job for job in available
        if (not employment or job.employment_type == employment)
        and (not role or job.job_role == role)
        and (not company or job.company_name == company)
        and (not location or job.job_location == location)
        and in_salary_range(job)
    ]

    applied_entries = AppliedJob.objects.filter(customer=customer).select_related('job').order_by('-applied_at')
    saved_entries = SavedJob.objects.filter(customer=customer).select_related('job').order_by('-saved_at')

    salaries = [(job, parse_salary_annual(job.salary_package)) for job in filtered]
    valid_salaries = [(job, value) for job, value in salaries if value is not None]
    salary_values = [value for _, value in valid_salaries]
    average_salary = sum(salary_values) / len(salary_values) if salary_values else None
    minimum_salary = min(salary_values) if salary_values else None
    maximum_salary = max(salary_values) if salary_values else None

    def count_by(attr):
        counts = Counter(getattr(job, attr) or 'Not specified' for job in filtered)
        return dict(sorted(counts.items(), key=lambda item: (-item[1], item[0])))

    employment_counts = Counter(job.employment_type or 'Not specified' for job in filtered)
    role_counts = count_by('job_role')
    company_counts = count_by('company_name')
    location_counts = count_by('job_location')

    salary_bins = {'< 3 LPA': 0, '3-6 LPA': 0, '6-10 LPA': 0, '10+ LPA': 0}
    for _, annual in valid_salaries:
        lakhs = annual / 100000
        if lakhs < 3:
            salary_bins['< 3 LPA'] += 1
        elif lakhs < 6:
            salary_bins['3-6 LPA'] += 1
        elif lakhs < 10:
            salary_bins['6-10 LPA'] += 1
        else:
            salary_bins['10+ LPA'] += 1

    company_salary = defaultdict(list)
    role_salary = defaultdict(list)
    for job, annual in valid_salaries:
        company_salary[job.company_name].append(annual)
        role_salary[job.job_role].append(annual)

    def averages(values):
        return {key: sum(items) / len(items) for key, items in values.items()}

    top_companies = sorted(
        ((company, sum(values) / len(values)) for company, values in company_salary.items()),
        key=lambda item: item[1],
        reverse=True,
    )[:10]

    top_jobs = sorted(valid_salaries, key=lambda item: item[1], reverse=True)[:5]

    user_skills = split_skills(customer.skills)
    if not user_skills:
        for entry in list(applied_entries) + list(saved_entries):
            user_skills.extend(split_skills(entry.job.required_skills))
        user_skills = list(dict.fromkeys(user_skills))
    user_skill_keys = {skill.casefold() for skill in user_skills}

    recommendations = []
    for job in filtered:
        required = split_skills(job.required_skills)
        required_keys = {skill.casefold() for skill in required}
        matched = sorted(user_skill_keys & required_keys)
        match_percentage = round((len(matched) / len(required_keys)) * 100) if required_keys else 0
        recommendations.append({
            'job': job,
            'match_percentage': match_percentage,
            'matched_skills': matched,
        })
    recommendations.sort(key=lambda item: item['match_percentage'], reverse=True)

    matching_skill_count = sum(
        1 for job in filtered
        if user_skill_keys & {skill.casefold() for skill in split_skills(job.required_skills)}
    )

    chart_data = {
        'employment': {'labels': list(employment_counts.keys()), 'values': list(employment_counts.values())},
        'roles': {'labels': list(role_counts.keys()), 'values': list(role_counts.values())},
        'companies': {'labels': list(company_counts.keys()), 'values': list(company_counts.values())},
        'salaryBins': {'labels': list(salary_bins.keys()), 'values': list(salary_bins.values())},
        'topCompanies': {'labels': [name for name, _ in top_companies], 'values': [round(value / 100000, 2) for _, value in top_companies]},
        'locations': {'labels': list(location_counts.keys()), 'values': list(location_counts.values())},
        'salaryRoles': {'labels': list(sorted(role_salary.keys())), 'values': [round(averages(role_salary)[key] / 100000, 2) for key in sorted(role_salary.keys())]},
        'salaryCompanies': {'labels': list(sorted(company_salary.keys())), 'values': [round(averages(company_salary)[key] / 100000, 2) for key in sorted(company_salary.keys())]},
    }

    def format_lpa(value):
        return round(value / 100000, 2) if value is not None else None

    context = {
        'customer': customer,
        'username': username,
        'jobs': filtered,
        'recommendations': recommendations[:12],
        'available_count': len(filtered),
        'applied_count': applied_entries.count(),
        'saved_count': saved_entries.count(),
        'matching_skill_count': matching_skill_count,
        'average_salary': format_lpa(average_salary),
        'minimum_salary': format_lpa(minimum_salary),
        'maximum_salary': format_lpa(maximum_salary),
        'top_jobs': top_jobs,
        'top_companies_salary': top_companies,
        'employment_options': ['Full-Time', 'Part-Time', 'Internship'],
        'role_options': sorted({job.job_role for job in available if job.job_role}),
        'company_options': sorted({job.company_name for job in available if job.company_name}),
        'location_options': sorted({job.job_location for job in available if job.job_location}),
        'filters': {'employment': employment, 'role': role, 'company': company, 'location': location, 'salary_range': salary_range},
        'recent_applied': applied_entries[:8],
        'recent_saved': saved_entries[:8],
        'recent_posted': sorted(filtered, key=lambda job: job.posted_date, reverse=True)[:8],
        'chart_data': chart_data,
        'user_skills': user_skills,
    }
    return render(request, 'delivery/analytics_dashboard.html', context)



# Create your views here.
def index(request):
    #return HttpResponse("Welcome To job in need")
    return render(request, 'delivery/index.html')

def open_signup(request):
    #return HttpResponse("This is signup page")
    return render(request, 'delivery/signup.html')
    

def signup(request):
    if request.method == 'POST':
        username = (request.POST.get('username') or '').strip()
        password = request.POST.get('password') or ''
        email = (request.POST.get('email') or '').strip()
        mobile = (request.POST.get('mobile') or '').strip()
        address = (request.POST.get('address') or '').strip()
        skills = (request.POST.get('skills') or '').strip()

        # Check whether username already exists
        if Customer.objects.filter(username=username).exists():
            return HttpResponse("Duplicate username!")

        try:
            with transaction.atomic():
                Customer.objects.create(
                    username=username,
                    password=make_password(password),
                    email=email,
                    mobile=mobile,
                    address=address,
                    skills=skills
                )
        except (IntegrityError, DatabaseError) as exc:
            logger.exception("Customer signup failed for username %s", username)
            return HttpResponse("Unable to create account. Please check your details and try again.", status=400)

        return redirect('open_signin')

    return render(request, 'delivery/signup.html')


def open_signin(request):
    return render(request, 'delivery/signin.html')



def signin(request):

    if request.method == "POST":

        username = request.POST.get('username')
        password = request.POST.get('password') or ''

        customer = Customer.objects.filter(username=username).first()
        if customer:
            password_matches = check_password(password, customer.password)

            # Upgrade existing records that were stored by the legacy plaintext implementation.
            if not password_matches and customer.password == password:
                password_matches = True
                customer.password = make_password(password)
                customer.save(update_fields=['password'])

            if password_matches:
                request.session["authenticated"] = True
                request.session["user_username"] = customer.username
                request.session["user_role"] = "admin" if customer.username.lower() == "admin" else "seeker"

                if username.lower() == 'admin':
                    return render(
                        request,
                        'delivery/admin_home.html'
                    )

                else:
                    # Fetch all job notifications
                    jobList = JobNotification.objects.all()

                    context = {
                        "jobList": jobList,
                        "username": username
                    }

                    return render(
                        request,
                        'delivery/job_sekker_home.html',
                        context
                    )

        return HttpResponse("Please signup before signin")

    return render(request, 'delivery/signin.html')



def signout(request):
    request.session.flush()
    return redirect('open_signin')




def open_add_job(request):
    return render(request, 'delivery/add_job.html')
    
def add_job(request):
    if request.method == 'POST':
        job_title = request.POST.get('job_title')
        company_name = request.POST.get('company_name')
        job_description = request.POST.get('job_description')
        job_role = request.POST.get('job_role')
        required_skills = request.POST.get('required_skills')
        experience_required = request.POST.get('experience_required')
        job_location = request.POST.get('job_location')
        employment_type = request.POST.get('employment_type')
        salary_package = request.POST.get('salary_package')
        number_of_openings = request.POST.get('number_of_openings')
        application_deadline = request.POST.get('application_deadline')
        job_status = request.POST.get('job_status')
        apply_link = request.POST.get('apply_link')
        company_logo = request.POST.get('company_logo')

        try:
            JobNotification.objects.get(company_name=company_name)
            return HttpResponse("Duplicate company name!")

        except JobNotification.DoesNotExist:
            # Create a new JobNotification instance
            job_notification = JobNotification.objects.create(
                job_title=job_title,
                company_name=company_name,
                job_description=job_description,
                job_role=job_role,
                required_skills=required_skills,
                experience_required=experience_required,
                job_location=job_location,
                employment_type=employment_type,
                salary_package=salary_package,
                number_of_openings=number_of_openings,
                application_deadline=application_deadline,
                job_status=job_status,
                apply_link=apply_link,
                company_logo=company_logo
            )

        return HttpResponse("Job notification added successfully!")

    return render(request, 'delivery/add_job.html')

def admin_home(request):
    return render(request,'delivery/admin_home.html')

def show_job(request):
    jobs = JobNotification.objects.all()
    return render(request, 'delivery/show_job.html', {
        'jobList': jobs
    })

def open_update_job(request, job_id):
    try:
        job = JobNotification.objects.get(id=job_id)
        return render(request, 'delivery/update_job.html', {'job': job})
    except JobNotification.DoesNotExist:
        return HttpResponse("Job not found.")

def update_job(request, job_id):
    try:
        job = JobNotification.objects.get(id=job_id)

        if request.method == 'POST':
            job.job_title = request.POST.get('job_title')
            job.company_name = request.POST.get('company_name')
            job.job_description = request.POST.get('job_description')
            job.job_role = request.POST.get('job_role')
            job.required_skills = request.POST.get('required_skills')
            job.experience_required = request.POST.get('experience_required')
            job.job_location = request.POST.get('job_location')
            job.employment_type = request.POST.get('employment_type')
            job.salary_package = request.POST.get('salary_package')
            job.number_of_openings = request.POST.get('number_of_openings')
            job.application_deadline = request.POST.get('application_deadline')
            job.apply_link = request.POST.get('apply_link')

            # Save the updated job notification
            job.save()

            return HttpResponse("Job notification updated successfully!")

        else:
            return render(request, 'delivery/show_job.html', {'job': job})

    except JobNotification.DoesNotExist:
        return HttpResponse("Job not found.")


def delete_job(request, job_id):
    try:
        job = JobNotification.objects.get(id=job_id)
        job.delete()
        return redirect('show_job')
    except JobNotification.DoesNotExist:
        return HttpResponse("Job not found")


def view_manage(request, job_id):
    job = get_object_or_404(JobNotification, id=job_id)

    return render(request, 'delivery/view_manage.html', {
        'job': job
    })


def job_details(request, job_id, username):

    job = get_object_or_404(JobNotification, id=job_id)

    context = {
        'job': job,
        'username': username
    }

    return render(
        request,
        'delivery/view_details.html',
        context
    )

def save_job(request, job_id, username):
    job = get_object_or_404(JobNotification, id=job_id)
    customer = get_object_or_404(Customer, username=username)

    # get_or_create = save only if not already saved (no duplicates)
    SavedJob.objects.get_or_create(
        customer=customer,
        job=job
    )

    return redirect('saved_jobs', username=username)

def saved_jobs(request, username):
    customer = get_object_or_404(Customer,username=username)
    saved_entries = SavedJob.objects.filter(
        customer=customer
    ).select_related('job')

    saved_job_list = [
        entry.job for entry in saved_entries
    ]

    context = {
        'username': username,
        'saved_entries': saved_entries,
        'savedJobList': saved_job_list
    }

    return render(
        request,
        'delivery/saved_jobs.html',
        context
    )


def remove_saved_job(request, job_id, username):
    customer = get_object_or_404(Customer, username=username)

    SavedJob.objects.filter(
        customer=customer,
        job_id=job_id
    ).delete()

    return redirect('saved_jobs', username=username)


def apply_all_saved_jobs(request, username):
    # Placeholder for now - we can build the real logic later
    return redirect('saved_jobs', username=username)

def apply_job(request, job_id, username):

    customer = get_object_or_404(
        Customer,
        username=username
    )

    job = get_object_or_404(
        JobNotification,
        id=job_id
    )

    if AppliedJob.objects.filter(
        customer=customer,
        job=job
    ).exists():

        return HttpResponse(
            "You have already applied for this job."
        )

    AppliedJob.objects.create(
        customer=customer,
        job=job
    )

    return redirect(
        'job_seeker_home',
        username=username
    )
def application_history(request, username):

    customer = get_object_or_404(
        Customer,
        username=username
    )

    # Get all applications submitted by this customer
    applied_jobs = AppliedJob.objects.filter(
        customer=customer
    ).select_related(
        'customer',
        'job'
    ).order_by('-applied_at')

    context = {
        'applied_jobs': applied_jobs,
        'username': username,
        'is_admin_view': False
    }

    return render(
        request,
        'delivery/applications.html',
        context
    )

def job_seeker_home(request, username):

    customer = get_object_or_404(
        Customer,
        username=username
    )

    jobList = JobNotification.objects.all()

    return render(
        request,
        'delivery/job_sekker_home.html',
        {
            'jobList': jobList,
            'username': username
        }
    )


def view_candidate(request):

    # Get all candidate applications
    applications = AppliedJob.objects.select_related(
        'customer',
        'job'
    ).order_by('-applied_at')

    # Search candidates by name, email or job title
    search_query = request.GET.get('search', '').strip()

    if search_query:
        applications = applications.filter(
            Q(customer__username__icontains=search_query) |
            Q(customer__email__icontains=search_query) |
            Q(job__job_title__icontains=search_query) |
            Q(job__company_name__icontains=search_query)
        )

    context = {
        'applications': applications,
        'total_applications': applications.count(),
        'search_query': search_query
    }

    return render(
        request,
        'delivery/view_candidate.html',
        context
    )


def chatbot(request):
    if not request.session.get("authenticated"):
        return JsonResponse({"error": "Please sign in to use the chatbot."}, status=401)
    if request.method != "POST":
        return JsonResponse({"error": "POST request required."}, status=405)

    message = request.POST.get("message", "").strip()
    response = chatbot_response(
        message,
        request.session.get("user_role"),
        request.session.get("user_username"),
        request.session.get("chatbot_job_ids", []),
    )
    request.session["chatbot_job_ids"] = [job["id"] for job in response.get("jobs", [])]
    return JsonResponse(response)
