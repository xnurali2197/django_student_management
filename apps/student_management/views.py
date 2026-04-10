from django.shortcuts import get_object_or_404, render, redirect
from django.contrib.auth.models import User
from django.contrib.auth.decorators import login_required
from django.db.models import Q, Count
from django.utils import timezone
from django.contrib import messages
from .forms import StudentForm, GroupForm, PaymentForm, FeedbackForm
from .models import Student, Group, Attendance, Payment, Feedback, Blacklist, TeacherProfile, GroupDailyFeedback
import json
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt

@login_required(login_url='accounts:login')
def dashboard(request):
    """Dashboard view with statistics"""
    if request.user.is_superuser:
        # Admin sees everything
        students = Student.objects.all()
        groups = Group.objects.all()
        teachers_count = User.objects.filter(Q(is_staff=True) | Q(teaching_groups__isnull=False)).distinct().count()
    else:
        # Teacher only sees their own students and groups
        students = Student.objects.filter(teacher=request.user)
        groups = Group.objects.filter(teacher=request.user)
        teachers_count = None

    # Issues: Students with ANY unpaid payments from the filtered set
    students_with_issues_count = students.filter(payments__is_paid=False).distinct().count()
    
    active_students_count = students.filter(enrollment_status='active').count()
    graduated_students_count = students.filter(enrollment_status='graduated').count()
    total_groups_count = groups.count()
    
    recent_students = students.order_by('-created_at')[:5]
    
    context = {
        'total_students': students.count(),
        'active_students': active_students_count,
        'graduated_students': graduated_students_count,
        'total_groups': total_groups_count,
        'recent_students': recent_students,
        'issues_count': students_with_issues_count,
        'teachers_count': teachers_count,
        'is_admin': request.user.is_superuser
    }
    
    return render(request, 'dashboard/dashboard.html', context)

@login_required(login_url='accounts:login')
def student_list(request):
    """Display all students"""
    query = request.GET.get('search')
    filter_status = request.GET.get('status')
    filter_group = request.GET.get('group')
    filter_payment = request.GET.get('payment_status')
    min_age = request.GET.get('min_age')
    max_age = request.GET.get('max_age')
    
    # Show all students in the database as requested
    students = Student.objects.all().order_by('-created_at')
    all_groups = Group.objects.all()
    
    if query:
        students = students.filter(
            Q(first_name__icontains=query) | 
            Q(last_name__icontains=query)
        )
    
    if filter_status:
        students = students.filter(enrollment_status=filter_status)

    if filter_group:
        students = students.filter(groups__id=filter_group)

    if filter_payment == 'unpaid':
        students = students.filter(payments__is_paid=False).distinct()
    elif filter_payment == 'paid':
        # Show students who have payments, but no unpaid ones? 
        # Or just exclude anyone with unpaid stuff.
        students = students.exclude(payments__is_paid=False)

    if min_age:
        try:
            limit_date = timezone.now().date() - timezone.timedelta(days=int(min_age)*365)
            students = students.filter(birth_date__lte=limit_date)
        except ValueError:
            pass

    if max_age:
        try:
            limit_date = timezone.now().date() - timezone.timedelta(days=(int(max_age)+1)*365)
            students = students.filter(birth_date__gte=limit_date)
        except ValueError:
            pass
    
    context = {
        'students': students,
        'search_query': query,
        'filter_status': filter_status,
        'filter_group': int(filter_group) if filter_group else None,
        'filter_payment': filter_payment,
        'min_age': min_age,
        'max_age': max_age,
        'all_groups': all_groups,
    }
    
    return render(request, 'students/list.html', context)

@login_required(login_url='accounts:login')
def student_detail(request, pk):
    """Display detailed information about a specific student"""
    student = get_object_or_404(Student, pk=pk)
    
    context = {
        'student': student,
        'payments': student.payments.all().order_by('-date'),
        'attendance_stats': {
            'present': student.attendance.filter(status='present').count(),
            'absent': student.attendance.filter(status='absent').count(),
        }
    }
    
    return render(request, 'students/detail.html', context)

@login_required(login_url='accounts:login')
def student_create(request):
    """Create a new student"""
    group_id = request.GET.get('group')
    if request.method == 'POST':
        form = StudentForm(request.user, request.POST, request.FILES)
        if form.is_valid():
            student = form.save(commit=False)
            student.teacher = request.user
            student.save()
            form.save_m2m() # Save ManyToMany data (groups)
            
            # Check for teacher profile
            TeacherProfile.objects.get_or_create(user=request.user)
            
            if group_id:
                return redirect('students:group_detail', pk=group_id)
            return redirect('students:student_list')
    else:
        initial = {}
        if group_id:
            initial['groups'] = [group_id]
        form = StudentForm(request.user, initial=initial)

    group_obj = None
    if group_id:
        group_obj = get_object_or_404(Group, pk=group_id)

    context = {
        'form': form,
        'title': 'Add New Student',
        'button_text': 'Add Student',
        'group_obj': group_obj
    }
    
    return render(request, 'students/form.html', context)

@login_required(login_url='accounts:login')
def student_edit(request, pk):
    """Edit existing student"""
    if request.user.is_superuser:
        student = get_object_or_404(Student, pk=pk)
    else:
        student = get_object_or_404(Student, pk=pk, teacher=request.user)

    if request.method == 'POST':
        form = StudentForm(request.user, request.POST, request.FILES, instance=student)
        if form.is_valid():
            form.save()
            return redirect('students:student_detail', pk=student.pk)
    else:
        form = StudentForm(request.user, instance=student)

    context = {
        'form': form,
        'title': 'Update Student',
        'button_text': 'Update Student',
        'student': student
    }

    return render(request, 'students/form.html', context)

@login_required(login_url='accounts:login')
def student_delete(request, pk):
    """Delete a student"""
    if request.user.is_superuser:
        student = get_object_or_404(Student, pk=pk)
    else:
        student = get_object_or_404(Student, pk=pk, teacher=request.user)

    if request.method == 'POST':
        student.delete()
        return redirect('students:student_list')
    
    return redirect('students:student_list')

# --- Group Views ---

@login_required(login_url='accounts:login')
def group_list(request):
    if request.user.is_superuser:
        groups = Group.objects.all().annotate(student_count=Count('students'))
    else:
        groups = Group.objects.filter(teacher=request.user).annotate(student_count=Count('students'))
    return render(request, 'groups/list.html', {'groups': groups})

@login_required(login_url='accounts:login')
def group_create(request):
    if request.user.is_superuser:
         messages.error(request, "Admins cannot create groups.")
         return redirect('students:group_list')

    if request.method == 'POST':
        form = GroupForm(request.POST, request.FILES)
        if form.is_valid():
            group = form.save(commit=False)
            group.teacher = request.user
            group.save()
            return redirect('students:group_list')
    else:
        form = GroupForm()
    
    return render(request, 'groups/form.html', {
        'form': form, 
        'title': 'Create New Group',
        'button_text': 'Create Group'
    })

@login_required(login_url='accounts:login')
def group_detail(request, pk):
    if request.user.is_superuser:
        group = get_object_or_404(Group, pk=pk)
    else:
        group = get_object_or_404(Group, pk=pk, teacher=request.user)
    
    students = group.students.all()
    
    # Get today's attendance status
    today = timezone.now().date()
    for student in students:
        att = Attendance.objects.filter(student=student, group=group, date=today).first()
        student.today_attendance = att.status if att else None

    # Identify students with issues (Unpaid payments)
    students_with_issues = students.annotate(
        unpaid_count=Count('payments', filter=Q(payments__is_paid=False))
    ).filter(unpaid_count__gt=0)
    
    # Identify blacklisted students
    blacklisted_student_ids = group.blacklisted_students.values_list('student_id', flat=True)
    
    return render(request, 'groups/detail.html', {
        'group': group, 
        'students': students,
        'students_with_issues': students_with_issues,
        'blacklisted_student_ids': blacklisted_student_ids,
        'today': today
    })

# --- Attendance Views ---

@login_required(login_url='accounts:login')
def attendance_take(request, group_id):
    """View to take attendance for a specific group"""
    if request.user.is_superuser:
        group = get_object_or_404(Group, pk=group_id)
    else:
        group = get_object_or_404(Group, pk=group_id, teacher=request.user)
        
    date_str = request.GET.get('date', timezone.now().strftime('%Y-%m-%d'))
    date = timezone.datetime.strptime(date_str, '%Y-%m-%d').date()
    
    students = group.students.all()
    
    if request.method == 'POST':
        date_str = request.POST.get('date')
        date = timezone.datetime.strptime(date_str, '%Y-%m-%d').date()
        
        for student in students:
            status = request.POST.get(f'status_{student.id}')
            feedback = request.POST.get(f'feedback_{student.id}', '')
            if status:
                # Update or create attendance record
                Attendance.objects.update_or_create(
                    student=student,
                    group=group,
                    date=date,
                    defaults={
                        'status': status,
                        'feedback': feedback
                    }
                )
        
        # Save Group Feedback
        group_feedback_text = request.POST.get('group_feedback', '')
        if group_feedback_text:
            GroupDailyFeedback.objects.update_or_create(
                group=group,
                date=date,
                defaults={'feedback': group_feedback_text}
            )
        
        messages.success(request, f"Attendance and feedback for {group.name} on {date} saved successfully.")
        return redirect('students:attendance_history', group_id=group.id)
    
    context = {
        'group': group,
        'students': students,
        'date': date
    }
    return render(request, 'attendance/take.html', context)

@login_required(login_url='accounts:login')
def attendance_history(request, group_id):
    """View to see attendance history in a monthly matrix format"""
    if request.user.is_superuser:
        group = get_object_or_404(Group, pk=group_id)
    else:
        group = get_object_or_404(Group, pk=group_id, teacher=request.user)
    
    students = group.students.all()
    
    # Get selected month and year
    now = timezone.now()
    month_val = int(request.GET.get('month', now.month))
    year_val = int(request.GET.get('year', now.year))
    
    selected_month_date = timezone.datetime(year_val, month_val, 1).date()
    
    # Generate navigation list (last 12 months)
    navigation_months = []
    temp_date = now.date().replace(day=1)
    for _ in range(12):
        navigation_months.append({
            'date': temp_date,
            'is_active': temp_date.month == month_val and temp_date.year == year_val
        })
        # Move back
        if temp_date.month == 1:
            temp_date = temp_date.replace(year=temp_date.year - 1, month=12)
        else:
            temp_date = temp_date.replace(month=temp_date.month - 1)
    
    # Calculate days in the selected month based on group schedule
    import calendar
    _, last_day = calendar.monthrange(year_val, month_val)
    
    days_map = {
        'everyday': [0, 1, 2, 3, 4, 5], # Mon-Sat
        'odd': [0, 2, 4], # Mon, Wed, Fri (0=Mon, 2=Wed, 4=Fri in python)
        'even': [1, 3, 5], # Tue, Thu, Sat
    }
    allowed_weekdays = days_map.get(group.schedule_type, [0, 1, 2, 3, 4, 5, 6])
    
    dates = []
    for day in range(1, last_day + 1):
        d = timezone.datetime(year_val, month_val, day).date()
        if d.weekday() in allowed_weekdays:
            dates.append(d)
            
    # Prepare matrix data
    matrix = []
    for student in students:
        student_row = {'student': student, 'records': []}
        for d in dates:
            att = Attendance.objects.filter(student=student, group=group, date=d).first()
            if att:
                status_display = "1" if att.status == 'present' else "0"
                status_class = "text-success fw-bold" if att.status == 'present' else "text-danger fw-bold"
            else:
                status_display = "-"
                status_class = "text-muted"
            
            student_row['records'].append({
                'date': d,
                'status': status_display,
                'is_present': att.status == 'present' if att else False,
                'is_absent': att.status == 'absent' if att else False,
                'is_paid': att.is_paid if att else False,
                'feedback': att.feedback if att else "",
                'attendance_id': att.id if att else None,
                'class': status_class
            })
        matrix.append(student_row)
            
    # Daily Group Feedbacks
    daily_feedbacks = {f.date: f.feedback for f in GroupDailyFeedback.objects.filter(group=group, date__in=dates)}
    dates_with_feedback = []
    for d in dates:
        dates_with_feedback.append({
            'date': d,
            'group_feedback': daily_feedbacks.get(d, ""),
            'is_today': d == now.date()
        })

    context = {
        'group': group,
        'selected_month': selected_month_date,
        'navigation_months': navigation_months,
        'dates': dates_with_feedback,
        'matrix': matrix,
        'is_today_in_month': now.month == month_val and now.year == year_val,
        'today': now.date()
    }
    return render(request, 'attendance/history.html', context)

@login_required(login_url='accounts:login')
def attendance_update_ajax(request):
    if request.method == 'POST':
        data = json.loads(request.body)
        student_id = data.get('student_id')
        group_id = data.get('group_id')
        date = data.get('date')
        status = data.get('status')
        feedback = data.get('feedback')
        
        student = get_object_or_404(Student, id=student_id)
        group = get_object_or_404(Group, id=group_id)
        
        defaults = {}
        if status:
            defaults['status'] = status
        if feedback is not None:
            defaults['feedback'] = feedback

        Attendance.objects.update_or_create(
            student=student,
            group=group,
            date=date,
            defaults=defaults
        )
        return JsonResponse({'status': 'success'})
    return JsonResponse({'status': 'error'}, status=400)

@login_required(login_url='accounts:login')
def group_feedback_update_ajax(request):
    if request.method == 'POST':
        data = json.loads(request.body)
        group_id = data.get('group_id')
        date = data.get('date')
        feedback = data.get('feedback')
        
        group = get_object_or_404(Group, id=group_id)
        
        GroupDailyFeedback.objects.update_or_create(
            group=group,
            date=date,
            defaults={'feedback': feedback}
        )
        return JsonResponse({'status': 'success'})
    return JsonResponse({'status': 'error'}, status=400)

@login_required(login_url='accounts:login')
def payment_toggle_ajax(request):
    if request.method == 'POST':
        data = json.loads(request.body)
        student_id = data.get('student_id')
        group_id = data.get('group_id')
        date = data.get('date')
        
        student = get_object_or_404(Student, id=student_id)
        group = get_object_or_404(Group, id=group_id)
        
        att, created = Attendance.objects.get_or_create(
            student=student,
            group=group,
            date=date,
            defaults={'status': 'absent'}
        )
        att.is_paid = not att.is_paid
        att.save()
        return JsonResponse({'status': 'success', 'is_paid': att.is_paid})
    return JsonResponse({'status': 'error'}, status=400)

# --- Payment Views ---

@login_required(login_url='accounts:login')
def payment_list(request):
    """List all payments with filtering"""
    query = request.GET.get('search')
    filter_status = request.GET.get('status')
    
    if request.user.is_superuser:
        payments = Payment.objects.all().order_by('-date')
    else:
        payments = Payment.objects.filter(student__teacher=request.user).order_by('-date')
    
    if query:
        payments = payments.filter(
            Q(student__first_name__icontains=query) | 
            Q(student__last_name__icontains=query)
        )
    
    if filter_status == 'paid':
        payments = payments.filter(is_paid=True)
    elif filter_status == 'unpaid':
        payments = payments.filter(is_paid=False)
        
    context = {
        'payments': payments,
        'search_query': query,
        'filter_status': filter_status
    }
    return render(request, 'payments/list.html', context)

@login_required(login_url='accounts:login')
def payment_create(request):
    """Record a new payment"""
    if request.method == 'POST':
        form = PaymentForm(request.user, request.POST)
        if form.is_valid():
            payment = form.save()
            messages.success(request, "Payment recorded successfully.")
            return redirect('students:payment_list')
    else:
        form = PaymentForm(request.user)
    
    return render(request, 'payments/form.html', {
        'form': form,
        'title': 'Record New Payment'
    })

@login_required(login_url='accounts:login')
def payment_edit(request, pk):
    """Edit existing payment"""
    if request.user.is_superuser:
        payment = get_object_or_404(Payment, pk=pk)
    else:
        payment = get_object_or_404(Payment, pk=pk, student__teacher=request.user)
    
    if request.method == 'POST':
        form = PaymentForm(request.user, request.POST, instance=payment)
        if form.is_valid():
            form.save()
            messages.success(request, "Payment updated successfully.")
            return redirect('students:payment_list')
    else:
        form = PaymentForm(request.user, instance=payment)
    
    return render(request, 'payments/form.html', {
        'form': form,
        'title': 'Edit Payment'
    })

# --- Feedback Views ---

@login_required(login_url='accounts:login')
def feedback_list(request):
    """List all feedback given by the teacher"""
    query = request.GET.get('search')
    
    if request.user.is_superuser:
        feedbacks = Feedback.objects.all().order_by('-created_at')
    else:
        feedbacks = Feedback.objects.filter(teacher=request.user).order_by('-created_at')
    
    if query:
        feedbacks = feedbacks.filter(
            Q(student__first_name__icontains=query) | 
            Q(student__last_name__icontains=query) |
            Q(title__icontains=query) |
            Q(content__icontains=query)
        )
        
    context = {
        'feedbacks': feedbacks,
        'search_query': query
    }
    return render(request, 'feedback/list.html', context)

@login_required(login_url='accounts:login')
def feedback_create(request):
    """Create new feedback"""
    if request.method == 'POST':
        form = FeedbackForm(request.user, request.POST)
        if form.is_valid():
            feedback = form.save(commit=False)
            feedback.teacher = request.user
            feedback.save()
            messages.success(request, "Feedback sent successfully.")
            return redirect('students:feedback_list')
    else:
        is_weekly = request.GET.get('weekly') == 'true'
        initial = {}
        if is_weekly:
            initial = {'is_weekly': True, 'title': 'Weekly Progress Feedback'}
        form = FeedbackForm(request.user, initial=initial)
    
    return render(request, 'feedback/form.html', {
        'form': form,
        'title': 'New Feedback'
    })

# --- Achievement Views ---



from .forms import AchievementForm

from .models import Achievement



@login_required(login_url='accounts:login')

def achievement_create(request, student_id):

    """Add achievement to a student"""

    if request.user.is_superuser:

        student = get_object_or_404(Student, pk=student_id)

    else:

        student = get_object_or_404(Student, pk=student_id, teacher=request.user)

        

    if request.method == 'POST':

        form = AchievementForm(request.POST, request.FILES)

        if form.is_valid():

            achievement = form.save(commit=False)

            achievement.student = student

            achievement.save()

            messages.success(request, f"Achievement added for {student.first_name}!")

            return redirect('students:student_detail', pk=student.pk)

    else:

        form = AchievementForm()

        

    return render(request, 'students/achievement_form.html', {

        'form': form,

        'student': student,

        'title': 'Add Achievement'

    })



@login_required(login_url='accounts:login')

def achievement_delete(request, pk):

    """Delete achievement"""

    if request.user.is_superuser:

        achievement = get_object_or_404(Achievement, pk=pk)

    else:

        achievement = get_object_or_404(Achievement, pk=pk, student__teacher=request.user)

        

    student_pk = achievement.student.pk

    if request.method == 'POST':

        achievement.delete()

        messages.success(request, "Achievement deleted.")

        

    return redirect('students:student_detail', pk=student_pk)


# --- Admin Teacher Management Views ---

@login_required(login_url='accounts:login')
def teacher_list(request):
    """Admin view to see all teachers and their stats"""
    if not request.user.is_superuser:
        messages.error(request, "Access denied. Admins only.")
        return redirect('students:dashboard')
    
    # Get all teachers (staff members or users with groups)
    teachers = User.objects.filter(
        Q(is_staff=True) | Q(teaching_groups__isnull=False)
    ).distinct().annotate(
        group_count=Count('teaching_groups', distinct=True),
        student_count=Count('students', distinct=True)
    ).order_by('first_name')
    
    context = {
        'teachers': teachers,
        'title': 'Teachers Management'
    }
    return render(request, 'teachers/list.html', context)

@login_required(login_url='accounts:login')
def teacher_detail(request, pk):
    """Admin view to see teacher profile and their groups"""
    if not request.user.is_superuser:
        messages.error(request, "Access denied. Admins only.")
        return redirect('students:dashboard')
    
    teacher = get_object_or_404(User, pk=pk)
    groups = teacher.teaching_groups.all().annotate(student_count=Count('students'))
    
    context = {
        'teacher': teacher,
        'groups': groups,
        'title': f"Teacher: {teacher.get_full_name()}"
    }
    return render(request, 'teachers/detail.html', context)

