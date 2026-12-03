from django.contrib.auth.models import User
from django.core.exceptions import ValidationError
from django.test import TestCase
from django.urls import reverse

from .models import Answer, AnswerOption, Question, Subject, TestAttempt


def make_question(subject, text="Вопрос?", correct="Верно", wrong=("Неверно",)):
    question = Question.objects.create(subject=subject, text=text)
    AnswerOption.objects.create(question=question, text=correct, is_correct=True)
    for option_text in wrong:
        AnswerOption.objects.create(question=question, text=option_text)
    return question


class SubjectModelTests(TestCase):
    def test_str_and_counts(self):
        subject = Subject.objects.create(name="Математика")
        make_question(subject)
        self.assertEqual(str(subject), "Математика")
        self.assertEqual(subject.question_count, 1)


class QuestionModelTests(TestCase):
    def test_str_truncated(self):
        subject = Subject.objects.create(name="Физика")
        question = make_question(subject, text="Закон Ома?")
        self.assertEqual(str(question), "Закон Ома?")

    def test_valid_single_correct_option(self):
        subject = Subject.objects.create(name="Химия")
        question = make_question(subject)
        question.clean()

    def test_requires_two_options(self):
        subject = Subject.objects.create(name="Биология")
        question = Question.objects.create(subject=subject, text="Один вариант?")
        AnswerOption.objects.create(question=question, text="Только один", is_correct=True)
        with self.assertRaises(ValidationError):
            question.clean()

    def test_requires_exactly_one_correct(self):
        subject = Subject.objects.create(name="География")
        question = Question.objects.create(subject=subject, text="Два верных?")
        AnswerOption.objects.create(question=question, text="A", is_correct=True)
        AnswerOption.objects.create(question=question, text="B", is_correct=True)
        with self.assertRaises(ValidationError):
            question.clean()

    def test_requires_correct_option(self):
        subject = Subject.objects.create(name="История")
        question = Question.objects.create(subject=subject, text="Нет верного?")
        AnswerOption.objects.create(question=question, text="A")
        AnswerOption.objects.create(question=question, text="B")
        with self.assertRaises(ValidationError):
            question.clean()


class SubjectListViewTests(TestCase):
    def test_anonymous_sees_list(self):
        Subject.objects.create(name="Литература")
        response = self.client.get(reverse("subject_list"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Литература")

    def test_add_subject_requires_login(self):
        response = self.client.get(reverse("subject_add"))
        self.assertEqual(response.status_code, 302)
        self.assertIn(reverse("login"), response.url)


class RegisterViewTests(TestCase):
    def test_register_logs_in_user(self):
        response = self.client.post(
            reverse("register"),
            {
                "username": "newbie",
                "email": "n@example.com",
                "password1": "supersecret123",
                "password2": "supersecret123",
            },
        )
        self.assertEqual(response.status_code, 302)
        self.assertTrue(self.client.session.get("_auth_user_id") is not None)


class TestFlowTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user("student", password="pass12345")
        self.client.force_login(self.user)
        self.subject = Subject.objects.create(name="Информатика")
        self.q1 = make_question(self.subject, text="Вопрос 1", correct="Верно 1", wrong=("Нет 1",))
        self.q2 = make_question(self.subject, text="Вопрос 2", correct="Верно 2", wrong=("Нет 2",))

    def _option(self, question, correct):
        return question.options.get(is_correct=correct)

    def test_test_requires_login(self):
        self.client.logout()
        response = self.client.get(reverse("test_start", args=[self.subject.pk]))
        self.assertEqual(response.status_code, 302)
        self.assertIn(reverse("login"), response.url)

    def test_start_sets_session_and_redirects(self):
        response = self.client.post(
            reverse("test_start", args=[self.subject.pk]), {"count": "2"}
        )
        self.assertRedirects(response, reverse("test_take", args=[self.subject.pk]))
        self.assertEqual(len(self.client.session["test_question_ids"]), 2)

    def test_count_not_greater_than_available(self):
        response = self.client.post(
            reverse("test_start", args=[self.subject.pk]), {"count": "99"}
        )
        self.assertRedirects(response, reverse("test_take", args=[self.subject.pk]))
        self.assertEqual(len(self.client.session["test_question_ids"]), 2)

    def test_submit_all_correct(self):
        self.client.post(reverse("test_start", args=[self.subject.pk]), {"count": "2"})
        response = self.client.post(
            reverse("test_take", args=[self.subject.pk]),
            {
                f"question_{self.q1.id}": self._option(self.q1, True).id,
                f"question_{self.q2.id}": self._option(self.q2, True).id,
            },
        )
        attempt = TestAttempt.objects.get()
        self.assertRedirects(response, reverse("test_result", args=[attempt.pk]))
        self.assertEqual(attempt.correct_count, 2)
        self.assertEqual(attempt.total_questions, 2)
        self.assertEqual(attempt.percent, 100)
        self.assertEqual(Answer.objects.filter(attempt=attempt).count(), 2)

    def test_submit_partially_correct(self):
        self.client.post(reverse("test_start", args=[self.subject.pk]), {"count": "2"})
        self.client.post(
            reverse("test_take", args=[self.subject.pk]),
            {
                f"question_{self.q1.id}": self._option(self.q1, True).id,
                f"question_{self.q2.id}": self._option(self.q2, False).id,
            },
        )
        attempt = TestAttempt.objects.get()
        self.assertEqual(attempt.correct_count, 1)
        self.assertEqual(attempt.percent, 50)

    def test_cannot_submit_without_all_answers(self):
        self.client.post(reverse("test_start", args=[self.subject.pk]), {"count": "2"})
        response = self.client.post(
            reverse("test_take", args=[self.subject.pk]),
            {f"question_{self.q1.id}": self._option(self.q1, True).id},
        )
        self.assertEqual(response.status_code, 200)
        self.assertFalse(TestAttempt.objects.exists())

    def test_result_shows_correct_and_selected(self):
        self.client.post(reverse("test_start", args=[self.subject.pk]), {"count": "2"})
        self.client.post(
            reverse("test_take", args=[self.subject.pk]),
            {
                f"question_{self.q1.id}": self._option(self.q1, False).id,
                f"question_{self.q2.id}": self._option(self.q2, True).id,
            },
        )
        attempt = TestAttempt.objects.get()
        response = self.client.get(reverse("test_result", args=[attempt.pk]))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Верно 1")
        self.assertContains(response, "Нет 1")

    def test_result_forbidden_for_other_user(self):
        self.client.post(reverse("test_start", args=[self.subject.pk]), {"count": "2"})
        self.client.post(
            reverse("test_take", args=[self.subject.pk]),
            {
                f"question_{self.q1.id}": self._option(self.q1, True).id,
                f"question_{self.q2.id}": self._option(self.q2, True).id,
            },
        )
        attempt = TestAttempt.objects.get()
        other = User.objects.create_user("other", password="pass12345")
        self.client.force_login(other)
        response = self.client.get(reverse("test_result", args=[attempt.pk]))
        self.assertContains(response, "Нет доступа")


class StatsViewTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user("stat", password="pass12345")
        self.client.force_login(self.user)
        self.subject = Subject.objects.create(name="Астрономия")
        TestAttempt.objects.create(
            user=self.user, subject=self.subject, total_questions=10, correct_count=7
        )
        TestAttempt.objects.create(
            user=self.user, subject=self.subject, total_questions=10, correct_count=9
        )

    def test_stats_shows_average_and_best(self):
        response = self.client.get(reverse("stats"))
        self.assertEqual(response.status_code, 200)
        row = next(r for r in response.context["rows"] if r["subject"] == self.subject)
        self.assertEqual(row["attempt_count"], 2)
        self.assertEqual(row["avg_percent"], 80)
        self.assertEqual(row["best_percent"], 90)
