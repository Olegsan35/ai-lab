import random

from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib.auth.views import redirect_to_login
from django.db.models import Count, Q
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse, reverse_lazy
from django.views.generic import (
    CreateView,
    DeleteView,
    DetailView,
    FormView,
    ListView,
    TemplateView,
    UpdateView,
)

from .forms import AnswerOptionFormSet, QuestionForm, RegisterForm, SubjectForm
from .models import Answer, AnswerOption, Progress, Question, Subject, TestAttempt


DEFAULT_QUESTION_COUNT = 10


class RegisterView(CreateView):
    form_class = RegisterForm
    template_name = "registration/register.html"
    success_url = reverse_lazy("subject_list")

    def dispatch(self, request, *args, **kwargs):
        if request.user.is_authenticated:
            return redirect("subject_list")
        return super().dispatch(request, *args, **kwargs)

    def form_valid(self, form):
        response = super().form_valid(form)
        login(self.request, self.object)
        messages.success(self.request, "Регистрация прошла успешно. Добро пожаловать!")
        return response


class SubjectListView(ListView):
    model = Subject
    template_name = "exam/subject_list.html"
    context_object_name = "subjects"
    paginate_by = 30

    def get_queryset(self):
        return Subject.objects.all().annotate(num_questions=Count("questions")).order_by("name")


class StatsView(TemplateView):
    template_name = "exam/stats.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        user = self.request.user
        subjects = Subject.objects.all().annotate(num_questions=Count("questions"))
        rows = []
        total_all = 0
        total_learned = 0
        attempts = []
        if user.is_authenticated:
            attempts = (
                TestAttempt.objects.filter(user=user)
                .select_related("subject")
                .order_by("-date")
            )
            attempts_by_subject = {}
            for attempt in attempts:
                attempts_by_subject.setdefault(attempt.subject_id, []).append(attempt)
            for subject in subjects:
                total = subject.num_questions
                learned = (
                    Progress.objects.filter(
                        user=user, known=True, question__subject=subject
                    )
                    .values("question_id")
                    .distinct()
                    .count()
                )
                percent = int(learned * 100 / total) if total else 0
                subject_attempts = attempts_by_subject.get(subject.id, [])
                percents = [a.percent for a in subject_attempts]
                rows.append(
                    {
                        "subject": subject,
                        "total": total,
                        "learned": learned,
                        "percent": percent,
                        "attempt_count": len(subject_attempts),
                        "avg_percent": int(sum(percents) / len(percents)) if percents else None,
                        "best_percent": max(percents) if percents else None,
                    }
                )
                total_all += total
                total_learned += learned
        else:
            for subject in subjects:
                total = subject.num_questions
                rows.append(
                    {
                        "subject": subject,
                        "total": total,
                        "learned": 0,
                        "percent": 0,
                        "attempt_count": 0,
                        "avg_percent": None,
                        "best_percent": None,
                    }
                )
                total_all += total
        context["rows"] = rows
        context["total_all"] = total_all
        context["total_learned"] = total_learned
        context["total_percent"] = int(total_learned * 100 / total_all) if total_all else 0
        context["attempts"] = attempts
        return context


class SubjectOwnerMixin(LoginRequiredMixin):
    """Разрешает редактировать только свои предметы (или общие)."""

    def get_queryset(self):
        qs = super().get_queryset()
        user = self.request.user
        if user.is_superuser:
            return qs
        return qs.filter(Q(owner=user) | Q(owner__isnull=True))


class SubjectDetailView(DetailView):
    model = Subject
    template_name = "exam/subject_detail.html"
    context_object_name = "subject"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        user = self.request.user
        questions = self.object.questions.all()
        context["questions"] = questions
        total = questions.count()
        context["total"] = total
        context["can_edit"] = user.is_authenticated and (
            user.is_superuser
            or self.object.owner_id in (None, user.id)
        )
        return context


class SubjectCreateView(LoginRequiredMixin, CreateView):
    model = Subject
    form_class = SubjectForm
    template_name = "exam/subject_form.html"

    def form_valid(self, form):
        form.instance.owner = self.request.user
        messages.success(self.request, "Предмет создан.")
        return super().form_valid(form)


class SubjectUpdateView(SubjectOwnerMixin, UpdateView):
    model = Subject
    form_class = SubjectForm
    template_name = "exam/subject_form.html"

    def form_valid(self, form):
        messages.success(self.request, "Предмет обновлён.")
        return super().form_valid(form)


class SubjectDeleteView(SubjectOwnerMixin, DeleteView):
    model = Subject
    template_name = "exam/confirm_delete.html"
    success_url = reverse_lazy("subject_list")

    def form_valid(self, form):
        messages.success(self.request, "Предмет удалён.")
        return super().form_valid(form)


class QuestionCreateView(LoginRequiredMixin, CreateView):
    model = Question
    form_class = QuestionForm
    template_name = "exam/question_form.html"

    def dispatch(self, request, *args, **kwargs):
        self.subject = get_object_or_404(Subject, pk=kwargs["pk"])
        return super().dispatch(request, *args, **kwargs)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["subject"] = self.subject
        if self.request.POST:
            context["formset"] = AnswerOptionFormSet(self.request.POST)
        else:
            context["formset"] = AnswerOptionFormSet()
        return context

    def form_valid(self, form):
        context = self.get_context_data()
        formset = context["formset"]
        form.instance.subject = self.subject
        if not formset.is_valid():
            return self.form_invalid(form)
        self.object = form.save()
        formset.instance = self.object
        formset.save()
        self.object.clean()
        messages.success(self.request, "Вопрос добавлен.")
        return redirect(self.get_success_url())

    def get_success_url(self):
        return reverse("subject_detail", args=[self.subject.pk])


class QuestionUpdateView(LoginRequiredMixin, UpdateView):
    model = Question
    form_class = QuestionForm
    template_name = "exam/question_form.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["subject"] = self.object.subject
        if self.request.POST:
            context["formset"] = AnswerOptionFormSet(self.request.POST, instance=self.object)
        else:
            context["formset"] = AnswerOptionFormSet(instance=self.object)
        return context

    def form_valid(self, form):
        context = self.get_context_data()
        formset = context["formset"]
        if not formset.is_valid():
            return self.form_invalid(form)
        self.object = form.save()
        formset.instance = self.object
        formset.save()
        self.object.clean()
        messages.success(self.request, "Вопрос обновлён.")
        return redirect(self.get_success_url())

    def get_success_url(self):
        return reverse("subject_detail", args=[self.object.subject.pk])


class QuestionDeleteView(LoginRequiredMixin, DeleteView):
    model = Question
    template_name = "exam/confirm_delete.html"

    def form_valid(self, form):
        messages.success(self.request, "Вопрос удалён.")
        return super().form_valid(form)

    def get_success_url(self):
        return reverse("subject_detail", args=[self.object.subject.pk])


class TestStartView(FormView):
    template_name = "exam/test_start.html"

    def dispatch(self, request, *args, **kwargs):
        self.subject = get_object_or_404(Subject, pk=kwargs["pk"])
        if not request.user.is_authenticated:
            return redirect_to_login(request.get_full_path())
        return super().dispatch(request, *args, **kwargs)

    def get_available(self):
        return self.subject.questions.count()

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        available = self.get_available()
        context["subject"] = self.subject
        context["available"] = available
        context["default_count"] = min(DEFAULT_QUESTION_COUNT, available)
        return context

    def post(self, request, *args, **kwargs):
        available = self.get_available()
        if available == 0:
            messages.info(request, "В этом предмете пока нет вопросов.")
            return redirect("subject_detail", pk=self.subject.pk)
        try:
            count = int(request.POST.get("count", DEFAULT_QUESTION_COUNT))
        except (TypeError, ValueError):
            count = DEFAULT_QUESTION_COUNT
        count = max(1, min(count, available))
        question_ids = list(
            self.subject.questions.values_list("id", flat=True).order_by("?")[:count]
        )
        request.session["test_question_ids"] = question_ids
        return redirect("test_take", pk=self.subject.pk)


class TestTakeView(TemplateView):
    template_name = "exam/test_take.html"

    def dispatch(self, request, *args, **kwargs):
        self.subject = get_object_or_404(Subject, pk=kwargs["pk"])
        if not request.user.is_authenticated:
            return redirect_to_login(request.get_full_path())
        self.question_ids = request.session.get("test_question_ids")
        if not self.question_ids:
            return redirect("test_start", pk=self.subject.pk)
        return super().dispatch(request, *args, **kwargs)

    def get_questions(self):
        questions = list(
            Question.objects.filter(id__in=self.question_ids, subject=self.subject).prefetch_related(
                "options"
            )
        )
        return questions

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        questions = self.get_questions()
        blocks = []
        for question in questions:
            options = list(question.options.all())
            random.shuffle(options)
            blocks.append({"question": question, "options": options})
        context["subject"] = self.subject
        context["blocks"] = blocks
        return context

    def post(self, request, *args, **kwargs):
        questions = self.get_questions()
        if not questions:
            return redirect("test_start", pk=self.subject.pk)

        answers = []
        missing = []
        for question in questions:
            value = request.POST.get(f"question_{question.id}")
            if not value:
                missing.append(question)
                continue
            try:
                option = question.options.get(pk=int(value))
            except (AnswerOption.DoesNotExist, TypeError, ValueError):
                missing.append(question)
                continue
            answers.append((question, option))

        if missing:
            messages.error(request, "Ответьте на все вопросы, прежде чем завершить тест.")
            context = self.get_context_data()
            return self.render_to_response(context)

        correct_count = sum(1 for question, option in answers if option.is_correct)
        attempt = TestAttempt.objects.create(
            user=request.user,
            subject=self.subject,
            total_questions=len(questions),
            correct_count=correct_count,
        )
        for question, option in answers:
            Answer.objects.create(attempt=attempt, question=question, selected_option=option)

        request.session.pop("test_question_ids", None)
        return redirect("test_result", pk=attempt.pk)


class TestResultView(TemplateView):
    template_name = "exam/test_result.html"

    def dispatch(self, request, *args, **kwargs):
        if not request.user.is_authenticated:
            return redirect_to_login(request.get_full_path())
        return super().dispatch(request, *args, **kwargs)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        attempt = get_object_or_404(
            TestAttempt.objects.select_related("subject"), pk=kwargs["pk"]
        )
        if attempt.user_id != self.request.user.id and not self.request.user.is_superuser:
            context["forbidden"] = True
            return context
        rows = []
        for answer in attempt.answers.select_related("question", "selected_option"):
            correct_option = answer.question.options.filter(is_correct=True).first()
            rows.append(
                {
                    "question": answer.question,
                    "selected": answer.selected_option,
                    "correct": correct_option,
                    "is_correct": answer.selected_option_id == (
                        correct_option.id if correct_option else None
                    ),
                }
            )
        context["attempt"] = attempt
        context["rows"] = rows
        return context
