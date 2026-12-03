from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models


class Subject(models.Model):
    name = models.CharField("Наименование", max_length=200, unique=True)
    description = models.TextField("Описание", blank=True)
    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        verbose_name="Владелец",
        null=True,
        blank=True,
        on_delete=models.CASCADE,
        related_name="subjects",
    )
    created_at = models.DateTimeField("Создано", auto_now_add=True)

    class Meta:
        verbose_name = "Предмет"
        verbose_name_plural = "Предметы"
        ordering = ["name"]

    def __str__(self):
        return self.name

    @property
    def question_count(self):
        return self.questions.count()

    def stats_for(self, user):
        """Статистика (всего вопросов, изучено) для пользователя."""
        total = self.questions.count()
        if user is None or not user.is_authenticated:
            return total, 0
        learned = (
            Progress.objects.filter(user=user, known=True, question__subject=self)
            .values("question_id")
            .distinct()
            .count()
        )
        return total, learned


class Question(models.Model):
    subject = models.ForeignKey(
        Subject, verbose_name="Предмет", on_delete=models.CASCADE, related_name="questions"
    )
    text = models.TextField("Вопрос")
    created_at = models.DateTimeField("Создано", auto_now_add=True)

    class Meta:
        verbose_name = "Вопрос"
        verbose_name_plural = "Вопросы"
        ordering = ["id"]

    def __str__(self):
        return self.text[:80]

    def clean(self):
        super().clean()
        options = list(self.options.all())
        if not options:
            raise ValidationError("У вопроса должно быть не менее 2 вариантов ответа.")
        if len(options) < 2 or len(options) > 6:
            raise ValidationError("У вопроса должно быть от 2 до 6 вариантов ответа.")
        correct_count = sum(1 for opt in options if opt.is_correct)
        if correct_count != 1:
            raise ValidationError("Должен быть ровно один правильный вариант ответа.")


class AnswerOption(models.Model):
    question = models.ForeignKey(
        Question, verbose_name="Вопрос", on_delete=models.CASCADE, related_name="options"
    )
    text = models.TextField("Текст варианта")
    is_correct = models.BooleanField("Правильный", default=False)

    class Meta:
        verbose_name = "Вариант ответа"
        verbose_name_plural = "Варианты ответа"
        ordering = ["id"]

    def __str__(self):
        return self.text[:80]


class Progress(models.Model):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        verbose_name="Пользователь",
        on_delete=models.CASCADE,
        related_name="progress",
    )
    question = models.ForeignKey(
        Question, verbose_name="Вопрос", on_delete=models.CASCADE, related_name="progress"
    )
    known = models.BooleanField("Знаю", default=False)
    updated_at = models.DateTimeField("Обновлён", auto_now=True)

    class Meta:
        verbose_name = "Прогресс"
        verbose_name_plural = "Прогресс"
        constraints = [
            models.UniqueConstraint(
                fields=["user", "question"], name="unique_progress_user_question"
            )
        ]

    def __str__(self):
        return f"{self.user} — {self.question_id}: {'знаю' if self.known else 'не знаю'}"


class TestAttempt(models.Model):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        verbose_name="Пользователь",
        on_delete=models.CASCADE,
        related_name="test_attempts",
    )
    subject = models.ForeignKey(
        Subject, verbose_name="Предмет", on_delete=models.CASCADE, related_name="test_attempts"
    )
    date = models.DateTimeField("Дата", auto_now_add=True)
    total_questions = models.PositiveIntegerField("Количество вопросов")
    correct_count = models.PositiveIntegerField("Количество правильных")

    class Meta:
        verbose_name = "Попытка теста"
        verbose_name_plural = "Попытки теста"
        ordering = ["-date"]

    def __str__(self):
        return f"Тест {self.subject} — {self.user} ({self.date})"

    @property
    def percent(self):
        if self.total_questions == 0:
            return 0
        return int(self.correct_count * 100 / self.total_questions)


class Answer(models.Model):
    attempt = models.ForeignKey(
        TestAttempt, verbose_name="Попытка", on_delete=models.CASCADE, related_name="answers"
    )
    question = models.ForeignKey(
        Question, verbose_name="Вопрос", on_delete=models.CASCADE
    )
    selected_option = models.ForeignKey(
        AnswerOption, verbose_name="Выбранный вариант", on_delete=models.CASCADE
    )

    class Meta:
        verbose_name = "Ответ на вопрос"
        verbose_name_plural = "Ответы на вопросы"
        ordering = ["id"]
