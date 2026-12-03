import django.db.models.deletion
from django.db import migrations, models


def create_options_from_answers(apps, schema_editor):
    Question = apps.get_model("exam", "Question")
    AnswerOption = apps.get_model("exam", "AnswerOption")
    options = []
    for question in Question.objects.all():
        answer = (question.answer or "").strip()
        if answer:
            options.append(
                AnswerOption(question=question, text=question.answer, is_correct=True)
            )
    if options:
        AnswerOption.objects.bulk_create(options)


def remove_options(apps, schema_editor):
    AnswerOption = apps.get_model("exam", "AnswerOption")
    AnswerOption.objects.all().delete()


class Migration(migrations.Migration):

    dependencies = [
        ("exam", "0001_initial"),
    ]

    operations = [
        migrations.CreateModel(
            name="AnswerOption",
            fields=[
                (
                    "id",
                    models.BigAutoField(
                        auto_created=True,
                        primary_key=True,
                        serialize=False,
                        verbose_name="ID",
                    ),
                ),
                ("text", models.TextField(verbose_name="Текст варианта")),
                (
                    "is_correct",
                    models.BooleanField(default=False, verbose_name="Правильный"),
                ),
                (
                    "question",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="options",
                        to="exam.question",
                        verbose_name="Вопрос",
                    ),
                ),
            ],
            options={
                "verbose_name": "Вариант ответа",
                "verbose_name_plural": "Варианты ответа",
                "ordering": ["id"],
            },
        ),
        migrations.RunPython(create_options_from_answers, remove_options),
        migrations.RemoveField(
            model_name="question",
            name="answer",
        ),
    ]
