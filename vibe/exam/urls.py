from django.urls import path

from . import views

urlpatterns = [
    path("", views.SubjectListView.as_view(), name="subject_list"),
    path("stats/", views.StatsView.as_view(), name="stats"),
    path("subjects/add/", views.SubjectCreateView.as_view(), name="subject_add"),
    path("subjects/<int:pk>/", views.SubjectDetailView.as_view(), name="subject_detail"),
    path("subjects/<int:pk>/edit/", views.SubjectUpdateView.as_view(), name="subject_edit"),
    path("subjects/<int:pk>/delete/", views.SubjectDeleteView.as_view(), name="subject_delete"),
    path("subjects/<int:pk>/questions/add/", views.QuestionCreateView.as_view(), name="question_add"),
    path("questions/<int:pk>/edit/", views.QuestionUpdateView.as_view(), name="question_edit"),
    path("questions/<int:pk>/delete/", views.QuestionDeleteView.as_view(), name="question_delete"),
    path("subjects/<int:pk>/test/", views.TestStartView.as_view(), name="test_start"),
    path("subjects/<int:pk>/test/take/", views.TestTakeView.as_view(), name="test_take"),
    path("attempts/<int:pk>/", views.TestResultView.as_view(), name="test_result"),
]
