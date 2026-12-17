from django.shortcuts import render, redirect, get_object_or_404
from django.http import HttpResponse
from .models import Customer, JobNotification, SavedJob, AppliedJob
from django.db.models import Q



# Create your views here.
def index(request):
    #return HttpResponse("Welcome To job in need")
    return render(request, 'delivery/index.html')

def open_signup(request):
    #return HttpResponse("This is signup page")
    return render(request, 'delivery/signup.html')
    

def signup(request):
    if request.method == 'POST':
        username = request.POST.get('username').strip()
        password = request.POST.get('password')
        email = request.POST.get('email')
        mobile = request.POST.get('mobile')
        address = request.POST.get('address')

        # Check whether username already exists
        if Customer.objects.filter(username=username).exists():
            return HttpResponse("Duplicate username!")

        else:
            Customer.objects.create(
                username=username,
                password=password,
                email=email,
                mobile=mobile,
                address=address
            )

            return render(request,'delivery/signin.html')

    return render(request, 'delivery/signup.html')


def open_signin(request):
    return render(request, 'delivery/signin.html')



def signin(request):

    if request.method == "POST":

        username = request.POST.get('username')
        password = request.POST.get('password')

        try:
            Customer.objects.get(
                username=username,
                password=password
            )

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

        except Customer.DoesNotExist:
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
