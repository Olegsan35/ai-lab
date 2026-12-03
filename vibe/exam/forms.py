from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import User

from .models import AnswerOption, Question, Subject


class RegisterForm(UserCreationForm):
    email = forms.EmailField(label="Email", required=False)

    class Meta:
        model = User
        fields = ("username", "email")


class SubjectForm(forms.ModelForm):
    class Meta:
        model = Subject
        fields = ("name", "description")
        widgets = {
            "name": forms.TextInput(
                attrs={"class": "form-control", "placeholder": "Название предмета"}
            ),
            "description": forms.Textarea(
                attrs={
                    "class": "form-control",
                    "rows": 3,
                    "placeholder": "Краткое описание (необязательно)",
                }
            ),
        }


class QuestionForm(forms.ModelForm):
    class Meta:
        model = Question
        fields = ("text",)
        widgets = {
            "text": forms.Textarea(
                attrs={"class": "form-control", "rows": 3, "placeholder": "Текст вопроса"}
            ),
        }


AnswerOptionFormSet = forms.inlineformset_factory(
    Question,
    AnswerOption,
    fields=("text", "is_correct"),
    extra=2,
    min_num=2,
    max_num=6,
    validate_min=True,
    validate_max=True,
    widgets={
        "text": forms.TextInput(
            attrs={"class": "form-control", "placeholder": "Текст варианта"}
        ),
        "is_correct": forms.CheckboxInput(attrs={"class": "form-check-input"}),
    },
)
