import json
import logging
import os
import re
import urllib.request
import socket
from datetime import timedelta
from urllib.error import HTTPError, URLError

from django.db import DatabaseError
from django.db.models import Q
from django.utils import timezone
from .models import AppliedJob, JobNotification


logger = logging.getLogger(__name__)


STOP_WORDS = {
    "a", "an", "and", "are", "for", "in", "of", "on", "show", "me", "find",
    "the", "to", "with", "any", "jobs", "job", "vacancies", "openings",
}


def extract_terms(text):
    words = re.findall(r"[A-Za-z][A-Za-z0-9+#.-]*", text)
    terms = [word for word in words if word.lower() not in STOP_WORDS]
    return terms


def detect_intent(message):
    text = message.lower()
    greeting = re.compile(r"^(hello|hi|hey|good\s+(morning|afternoon|evening))\b")
    if greeting.search(text):
        return "greeting"

    admin_words = ("active jobs", "closed jobs", "expiring", "admin", "statistics",
                   "how many", "recently added", "vacancies available")
    if any(word in text for word in admin_words):
        return "admin_stats"
    if "application history" in text or "applications i" in text or "track my applications" in text:
        return "application_history"
    if "already applied" in text or "have i applied" in text:
        return "already_applied"
    if "how can i apply" in text or "how to apply" in text:
        return "apply_help"
    if "save" in text or "saved job" in text:
        return "save_help"
    if "remove" in text:
        return "remove_saved_help"
    if any(word in text for word in ("skills", "experience", "salary", "company", "location", "deadline")):
        return "job_info"
    if any(word in text for word in ("this job", "that job", "those jobs", "previous jobs", "first job", "second job")):
        return "job_info"
    if "python developer" in text or "django developer" in text or "flutter developer" in text:
        return "job_search"
    if "difference" in text or "how should" in text or "career" in text or "prepare" in text:
        return "career"
    if any(word in text for word in ("find", "show", "search", "looking", "remote", "fresher")):
        return "job_search"
    general_topics = (
        "python", "django", "sql", "database", "programming", "coding",
        "variable", "function", "class", "loop", "javascript", "java",
        "html", "css", "react", "typescript", "node", "git", "api",
    )
    definition_words = (
        "what is", "what are", "explain", "definition", "example",
        "difference between", "how does", "how do", "how to",
        "tutorial", "learn ",
    )
    if any(topic in text for topic in general_topics) or any(word in text for word in definition_words):
        return "general"
    return "unsupported"


def job_search(message):
    text = message.lower()
    qs = JobNotification.objects.filter(job_status__iexact="Active")
    terms = extract_terms(message)
    all_jobs_request = (
        "all available" in text
        or "all jobs" in text
        or ("available jobs" in text and not any(word in text for word in ("python", "django", "sql", "location", "remote")))
    )

    for term in terms:
        if all_jobs_request and term.lower() in ("all", "available"):
            continue
        if term.lower() in ("bengaluru", "bangalore", "mumbai", "delhi", "hyderabad", "pune", "chennai",
                            "banglore", "remote", "india", "all", "available"):
            continue
        if term.lower() in ("python", "django", "flutter", "sql", "java", "developer", "freshers", "fresher"):
            continue
        qs = qs.filter(
            Q(job_title__icontains=term)
            | Q(job_role__icontains=term)
            | Q(company_name__icontains=term)
        )

    role_hints = ("python", "django", "flutter", "sql", "java")
    for role in role_hints:
        if role in text:
            qs = qs.filter(
                Q(job_title__icontains=role) | Q(job_role__icontains=role)
                | Q(required_skills__icontains=role)
                | Q(job_description__icontains=role)
            )

    location_aliases = (
        ("bengaluru", ("bengaluru", "bangalore", "banglore")),
        ("bangalore", ("bengaluru", "bangalore", "banglore")),
        ("hyderabad", ("hyderabad", "hydrabad")),
        ("mumbai", ("mumbai",)),
        ("delhi", ("delhi",)),
        ("pune", ("pune",)),
        ("chennai", ("chennai",)),
    )
    for _, aliases in location_aliases:
        if any(alias in text for alias in aliases):
            for alias in aliases:
                location_match = qs.filter(job_location__icontains=alias)
                if location_match.exists():
                    qs = location_match
                    break
            break
    for location in ("bengaluru", "bangalore", "mumbai", "delhi", "hyderabad", "pune", "chennai"):
        if location in text:
            break
    if "remote" in text:
        qs = qs.filter(job_location__icontains="remote")
    if "fresher" in text or "freshers" in text:
        qs = freshers_queryset(qs)

    match = re.search(r"above\s*(?:₹|rs\.?\s*)?(\d+(?:\.\d+)?)", text)
    if match:
        minimum = float(match.group(1))
        ids = []
        for job in qs:
            salary_match = re.search(r"\d+(?:\.\d+)?", job.salary_package)
            if salary_match:
                try:
                    if float(salary_match.group()) >= minimum:
                        ids.append(job.id)
                except ValueError:
                    pass
        qs = qs.filter(id__in=ids)
    return qs.order_by("-posted_date")[:10]


def freshers_queryset(queryset):
    freshers = []
    for job in queryset:
        value = (job.experience_required or "").strip().lower()
        normalized = value.replace("years", "").replace("year", "").replace(" ", "")
        # Treat explicit fresher/entry-level values and 0-1 year ranges as fresher.
        if "fresh" in value or "entry" in value:
            freshers.append(job.id)
            continue
        if normalized in {"0", "0+", "0-", "0-1", "1", "1+"}:
            freshers.append(job.id)
    return queryset.filter(id__in=freshers)


def serialize_jobs(jobs):
    return [
        {
            "id": job.id,
            "title": job.job_title,
            "company": job.company_name,
            "location": job.job_location,
            "role": job.job_role,
            "skills": job.required_skills,
            "experience": job.experience_required,
            "salary": job.salary_package,
            "openings": job.number_of_openings,
            "employment_type": job.employment_type,
            "deadline": str(job.application_deadline) if job.application_deadline else None,
            "apply_link": job.apply_link,
        }
        for job in jobs
    ]


def call_ollama(message, context):
    endpoint = os.getenv("OLLAMA_ENDPOINT", "http://localhost:11434/api/generate")
    model = os.getenv("OLLAMA_MODEL", "qwen2.5:1.5b")
    if context.get("scope") == "general_knowledge":
        prompt = (
            "You are a helpful programming tutor. Answer the user's question clearly and "
            "concisely. For general programming questions, use your knowledge; do not invent "
            "job listings or application records.\n\n"
            f"User: {message}\nAssistant:"
        )
    else:
        prompt = (
            "You are a helpful Job In Need assistant. Answer using only the supplied application "
            "context. Never invent jobs or facts. If context is insufficient, say so clearly.\n\n"
            f"Context:\n{json.dumps(context, ensure_ascii=False)}\n\nUser: {message}\nAssistant:"
        )
    payload = json.dumps({"model": model, "prompt": prompt, "stream": False}).encode("utf-8")
    request = urllib.request.Request(
        endpoint,
        data=payload,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=120) as response:
            data = json.loads(response.read().decode("utf-8"))
        if not isinstance(data, dict) or not isinstance(data.get("response"), str):
            logger.error("Ollama returned an invalid response from %s: %r", endpoint, data)
            return None
        answer = data["response"].strip()
        if not answer:
            logger.error("Ollama returned an empty response from %s", endpoint)
            return None
        return answer
    except HTTPError as exc:
        logger.exception("Ollama HTTP error %s from %s", exc.code, endpoint)
        return None
    except (URLError, TimeoutError, socket.timeout) as exc:
        logger.exception("Ollama connection or timeout error for %s: %s", endpoint, exc)
        return None
    except (json.JSONDecodeError, UnicodeDecodeError) as exc:
        logger.exception("Ollama returned invalid JSON or text from %s: %s", endpoint, exc)
        return None
    except OSError as exc:
        logger.exception("Ollama request failed for %s: %s", endpoint, exc)
        return None


def chatbot_response(message, role, username, previous_job_ids=None):
    message = message.strip()
    if not message:
        return {"reply": "Please enter a question.", "jobs": []}

    intent = detect_intent(message)

    if intent in ("admin_stats",) and role != "admin":
        return {"reply": "That information is available only to authenticated admins.", "jobs": []}

    if intent == "job_search":
        try:
            jobs = list(job_search(message))
        except DatabaseError:
            return {"reply": "The job database is currently unavailable. Please try again later.", "jobs": []}
        if not jobs:
            return {"reply": "No active jobs match those criteria in the current database.", "jobs": []}
        context = {"jobs": serialize_jobs(jobs)}
        reply = call_ollama(message, context)
        return {"reply": reply or "Here are the matching active jobs:", "jobs": context["jobs"]}

    if intent == "application_history":
        applications = AppliedJob.objects.filter(customer__username=username).select_related("job").order_by("-applied_at")
        items = [{"title": item.job.job_title, "company": item.job.company_name, "applied_at": str(item.applied_at)} for item in applications]
        context = {"applications": items}
        reply = call_ollama(message, context)
        return {"reply": reply or ("You have no applications yet." if not items else "Here is your application history:"), "jobs": []}

    if intent == "already_applied":
        applications = AppliedJob.objects.filter(customer__username=username).select_related("job")
        message_lower = message.lower()
        matches = [item for item in applications if any(
            term in message_lower
            for term in (item.job.job_title.lower(), item.job.company_name.lower())
            if term
        )]
        if matches:
            return {"reply": "Yes, you have applied for one of the matching jobs in your application history.", "jobs": []}
        if applications.exists():
            return {"reply": "I could not find that job in your application history. Please include the exact job title or company.", "jobs": []}
        return {"reply": "You have not applied for any jobs yet.", "jobs": []}

    if intent == "admin_stats" and role == "admin":
        now = timezone.now()
        active = JobNotification.objects.filter(job_status__iexact="Active").count()
        closed = JobNotification.objects.filter(job_status__iexact="Closed").count()
        expiring = JobNotification.objects.filter(
            job_status__iexact="Active",
            application_deadline__lte=(now.date() + timedelta(days=7)),
            application_deadline__gte=now.date(),
        ).count()
        context = {"active_jobs": active, "closed_jobs": closed, "jobs_expiring_within_7_days": expiring,
                   "total_openings": sum(JobNotification.objects.filter(job_status__iexact="Active").values_list("number_of_openings", flat=True))}
        reply = call_ollama(message, context)
        return {"reply": reply or f"There are {active} active jobs and {closed} closed jobs.", "jobs": []}

    controlled = {
        "apply_help": "To apply, open the job details and use the Apply Now action. The assistant will not submit an application automatically.",
        "save_help": "Open a job and use the Save button. You can review saved jobs from the Saved Jobs page.",
        "remove_saved_help": "Open Saved Jobs and use Remove on the job you want to remove.",
    }
    if intent in controlled:
        return {"reply": controlled[intent], "jobs": []}

    if intent == "greeting":
        return {"reply": "Hello! I can help with job search, application guidance, application history, or programming questions.", "jobs": []}

    if intent == "career":
        reply = call_ollama(message, {"type": "career_guidance", "application_jobs": False})
        return {"reply": reply or "I can help with career guidance, but the local language model is unavailable. Please configure Ollama or try again later.", "jobs": []}

    if intent == "job_info":
        jobs = []
        if previous_job_ids:
            previous = JobNotification.objects.filter(id__in=previous_job_ids)
            text = message.lower()
            named = [job for job in previous if (job.job_title or "").lower() in text or (job.company_name or "").lower() in text]
            if named:
                jobs = named
            elif any(word in text for word in ("this", "that", "these", "those", "previous", "first", "second", "it")):
                jobs = list(previous.order_by("-posted_date")[:1])
            elif any(word in text for word in ("skills", "experience", "salary", "company", "location", "deadline")):
                jobs = list(previous.order_by("-posted_date")[:1])
        if not jobs:
            jobs = list(job_search(message))
        if not jobs:
            return {"reply": "Please name or describe the job you want details about, and I will search the live database.", "jobs": []}
        context = {"jobs": serialize_jobs(jobs)}
        reply = call_ollama(message, context)
        return {"reply": reply or "I found these matching jobs:", "jobs": context["jobs"]}

    if intent == "general":
        reply = call_ollama(message, {"scope": "general_knowledge"})
        return {
            "reply": reply or "The local language model is unavailable or did not return a response. Please make sure Ollama is running and try again.",
            "jobs": [],
        }

    return {"reply": "I can help with job search, job details, application guidance and application history. Please rephrase your question.", "jobs": []}
