from django.test import TestCase
from .models import HRInterview
class HRInterviewModelTest(TestCase):
    def test_status_choices_are_defined(self):
        self.assertEqual(HRInterview.Status.SCHEDULED, "scheduled")
        self.assertEqual(HRInterview.Decision.NEXT_ROUND, "next_round")
