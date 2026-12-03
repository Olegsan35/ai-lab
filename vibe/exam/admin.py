from django.contrib import admin

from .models import Answer, AnswerOption, Progress, Question, Subject, TestAttempt


class AnswerOptionInline(admin.TabularInline):
    model = AnswerOption
    extra = 2
    min_num = 2
    max_num = 6


class QuestionInline(admin.TabularInline):
    model = Question
    extra = 1
    show_change_link = True


@admin.register(Subject)
class SubjectAdmin(admin.ModelAdmin):
    list_display = ("name", "owner", "question_count", "created_at")
    search_fields = ("name",)
    inlines = [QuestionInline]


@admin.register(Question)
class QuestionAdmin(admin.ModelAdmin):
    list_display = ("subject", "short_text", "created_at")
    list_filter = ("subject",)
    search_fields = ("text",)
    inlines = [AnswerOptionInline]

    @admin.display(description="Вопрос")
    def short_text(self, obj):
        return obj.text[:60]


@admin.register(Progress)
class ProgressAdmin(admin.ModelAdmin):
    list_display = ("user", "question", "known", "updated_at")
    list_filter = ("known", "question__subject")
    search_fields = ("user__username", "question__text")


class AnswerInline(admin.TabularInline):
    model = Answer
    extra = 0
    readonly_fields = ("question", "selected_option")


@admin.register(TestAttempt)
class TestAttemptAdmin(admin.ModelAdmin):
    list_display = ("user", "subject", "date", "total_questions", "correct_count", "percent")
    list_filter = ("subject",)
    search_fields = ("user__username", "subject__name")
    inlines = [AnswerInline]

    @admin.display(description="Процент")
    def percent(self, obj):
        return f"{obj.percent}%"
