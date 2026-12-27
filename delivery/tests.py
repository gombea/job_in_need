from unittest.mock import patch

from django.test import TestCase
from django.urls import reverse

from .chatbot import detect_intent
from .models import Customer, JobNotification


class ChatbotTests(TestCase):
    def setUp(self):
        self.seeker = Customer.objects.create(
            username="seeker",
            password="password",
            email="seeker@example.com",
            mobile="1234567890",
            address="Test",
        )
        self.admin = Customer.objects.create(
            username="admin",
            password="password",
            email="admin@example.com",
            mobile="1234567890",
            address="Test",
        )
        JobNotification.objects.create(
            job_title="Python Developer",
            company_name="Example Co",
            job_description="Build Python applications",
            job_role="Python Developer",
            required_skills="Python, SQL",
            experience_required="5",
            job_location="Bengaluru",
            employment_type="Full-Time",
            salary_package="4 LPA",
            number_of_openings=2,
            job_status="Active",
        )

    def authenticate(self, role="seeker"):
        session = self.client.session
        session["authenticated"] = True
        session["user_username"] = role
        session["user_role"] = role
        session.save()

    def test_general_learning_questions_are_not_unsupported(self):
        self.assertEqual(detect_intent("Hello"), "greeting")
        self.assertEqual(detect_intent("Explain Python in simple English with an example"), "general")
        self.assertEqual(detect_intent("What is a variable in Python?"), "general")
        self.assertEqual(detect_intent("Explain Django"), "general")

    @patch("delivery.chatbot.call_ollama", return_value="A variable stores a value.")
    def test_general_question_is_answered_by_ollama(self, ollama):
        self.authenticate("seeker")
        response = self.client.post(reverse("chatbot"), {"message": "What is a variable in Python?"})
        data = response.json()
        self.assertEqual(response.status_code, 200)
        self.assertEqual(data["reply"], "A variable stores a value.")
        ollama.assert_called_once()

    @patch("delivery.chatbot.call_ollama", return_value=None)
    def test_seeker_can_search_jobs_with_database_fallback(self, _):
        self.authenticate("seeker")
        response = self.client.post(reverse("chatbot"), {"message": "Find Python jobs"})
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertIn("Python Developer", data["reply"] + str(data["jobs"]))
        self.assertEqual(data["jobs"][0]["title"], "Python Developer")

    @patch("delivery.chatbot.call_ollama", return_value=None)
    def test_all_available_jobs_does_not_treat_generic_words_as_filters(self, _):
        self.authenticate("seeker")
        response = self.client.post(reverse("chatbot"), {"message": "Show me all available jobs"})
        data = response.json()
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(data["jobs"]), 1)

    @patch("delivery.chatbot.call_ollama", return_value=None)
    def test_numeric_entry_level_experience_is_included_for_freshers(self, _):
        JobNotification.objects.create(
            job_title="Data Scientist",
            company_name="EY",
            job_description="Analyze data",
            job_role="Data Scientist",
            required_skills="Python, SQL",
            experience_required="0-1",
            job_location="Hyderabad",
            employment_type="Full-Time",
            salary_package="5 LPA",
            number_of_openings=1,
            job_status="Active",
        )
        self.authenticate("seeker")
        response = self.client.post(reverse("chatbot"), {"message": "Show jobs for freshers"})
        data = response.json()
        self.assertEqual(response.status_code, 200)
        self.assertIn("Data Scientist", [job["title"] for job in data["jobs"]])
        self.assertNotIn("Python Developer", [job["title"] for job in data["jobs"]])

    def test_seeker_cannot_access_admin_statistics(self):
        self.authenticate("seeker")
        response = self.client.post(reverse("chatbot"), {"message": "How many active jobs are available?"})
        self.assertEqual(response.status_code, 200)
        self.assertIn("only to authenticated admins", response.json()["reply"])

    @patch("delivery.chatbot.call_ollama", return_value=None)
    def test_admin_can_read_active_job_statistics(self, _):
        self.authenticate("admin")
        response = self.client.post(reverse("chatbot"), {"message": "How many active jobs are available?"})
        self.assertEqual(response.status_code, 200)
        self.assertIn("1 active jobs", response.json()["reply"])

    def test_unauthenticated_request_is_rejected(self):
        response = self.client.post(reverse("chatbot"), {"message": "Find Python jobs"})
        self.assertEqual(response.status_code, 401)

    def test_public_pages_render_and_preserve_auth_form_fields(self):
        landing = self.client.get(reverse("index"))
        signin = self.client.get(reverse("open_signin"))
        signup = self.client.get(reverse("open_signup"))

        self.assertEqual(landing.status_code, 200)
        self.assertEqual(signin.status_code, 200)
        self.assertEqual(signup.status_code, 200)
        self.assertContains(signin, 'name="username"', html=False)
        self.assertContains(signin, 'name="password"', html=False)
        for field in ("username", "password", "email", "mobile", "address"):
            self.assertContains(signup, 'name="' + field + '"', html=False)

    def test_existing_admin_and_seeker_login_and_registration_still_work(self):
        admin = Customer.objects.create(
            username="admin", password="admin-pass", email="admin@example.com",
            mobile="1234567890", address="Admin address",
        )
        seeker = Customer.objects.create(
            username="existing-seeker", password="seeker-pass", email="seeker@example.com",
            mobile="1234567891", address="Seeker address",
        )

        admin_response = self.client.post(reverse("signin"), {"username": admin.username, "password": "admin-pass"})
        seeker_response = self.client.post(reverse("signin"), {"username": seeker.username, "password": "seeker-pass"})
        self.assertEqual(admin_response.status_code, 200)
        self.assertEqual(seeker_response.status_code, 200)

        registration = self.client.post(reverse("signup"), {
            "username": "new-seeker",
            "password": "new-pass",
            "email": "new@example.com",
            "mobile": "1234567892",
            "address": "New address",
            "skills": "Python, SQL",
        })
        self.assertRedirects(registration, reverse("open_signin"))
        self.assertTrue(Customer.objects.filter(username="new-seeker").exists())

    def test_analytics_dashboard_renders_with_database_data(self):
        self.authenticate("seeker")
        response = self.client.get(reverse("analytics", args=["seeker"]))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Career Analytics")
        self.assertContains(response, "Total Available Jobs")
        self.assertContains(response, "Python Developer")

    def test_salary_parser_handles_supported_formats_safely(self):
        from .views import parse_salary_annual

        self.assertEqual(parse_salary_annual("4 LPA"), 400000)
        self.assertEqual(parse_salary_annual("50,000 per month"), 600000)
        self.assertIsNone(parse_salary_annual("Competitive"))
