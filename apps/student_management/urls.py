from django.urls import path
from . import views

app_name = 'students'

urlpatterns = [
    path('dashboard/', views.dashboard, name='dashboard'),
    path('list/', views.student_list, name='student_list'),  
    path('create/', views.student_create, name='student_create'),
    path('<uuid:pk>/', views.student_detail, name='student_detail'),
    path('<uuid:pk>/edit/', views.student_edit, name='student_edit'),
    path('<uuid:pk>/delete/', views.student_delete, name='student_delete'),
    
    # Groups
    path('groups/', views.group_list, name='group_list'),
    path('groups/create/', views.group_create, name='group_create'),
    path('groups/<int:pk>/', views.group_detail, name='group_detail'),
    
    # Attendance
    path('attendance/<int:group_id>/take/', views.attendance_take, name='attendance_take'),
    path('attendance/<int:group_id>/history/', views.attendance_history, name='attendance_history'),
    path('attendance/update-ajax/', views.attendance_update_ajax, name='attendance_update_ajax'),
    path('attendance/group-feedback-ajax/', views.group_feedback_update_ajax, name='group_feedback_update_ajax'),
    path('attendance/payment-toggle-ajax/', views.payment_toggle_ajax, name='payment_toggle_ajax'),
    
    # Payments
    path('payments/', views.payment_list, name='payment_list'),
    path('payments/create/', views.payment_create, name='payment_create'),
    path('payments/<int:pk>/edit/', views.payment_edit, name='payment_edit'),
    
    # Feedback
    path('feedback/', views.feedback_list, name='feedback_list'),
    path('feedback/create/', views.feedback_create, name='feedback_create'),
    
    # Achievements
    path('students/<uuid:student_id>/achievement/add/', views.achievement_create, name='achievement_create'),
    path('achievements/<int:pk>/delete/', views.achievement_delete, name='achievement_delete'),

    # Admin Teacher Management
    path('teachers/', views.teacher_list, name='teacher_list'),
    path('teachers/<int:pk>/', views.teacher_detail, name='teacher_detail'),
]