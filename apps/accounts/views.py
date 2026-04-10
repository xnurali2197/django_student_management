from django.shortcuts import render, redirect
from django.contrib.auth import login, authenticate, logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import AuthenticationForm
from django.contrib import messages
from .forms import UserRegistrationForm, UserProfileForm, TeacherProfileForm
from django.contrib.auth.models import User
from student_management.models import Student, TeacherProfile


def user_login(request):
    """User login view"""
    if request.user.is_authenticated:
        return redirect('students:dashboard')
    
    if request.method == 'POST':
        form = AuthenticationForm(request, data=request.POST)
        if form.is_valid():
            username = form.cleaned_data.get('username')
            password = form.cleaned_data.get('password')
            user = authenticate(username=username, password=password)
            if user is not None:
                login(request, user)
                messages.success(request, f"Welcome back, {username}!")
                return redirect('students:dashboard')
            else:
                messages.error(request, "Invalid username or password.")
        else:
            messages.error(request, "Invalid username or password.")
    else:
        form = AuthenticationForm()
    
    context = {
        'form': form,
        'title': 'Login to Edura'
    }
    return render(request, 'accounts/login.html', context)


def user_register(request):
    """User registration view"""
    if request.user.is_authenticated:
        return redirect('students:dashboard')
    
    if request.method == 'POST':
        form = UserRegistrationForm(request.POST)
        if form.is_valid():
            user = form.save(commit=False)
            user.set_password(form.cleaned_data['password1'])
            user.save()
            
            # Automatically log in the user after registration
            login(request, user)
            messages.success(request, f"Account created successfully! Welcome, {user.username}!")
            return redirect('students:dashboard')
        else:
            for field, errors in form.errors.items():
                for error in errors:
                    messages.error(request, f"{field}: {error}")
    else:
        form = UserRegistrationForm()
    
    context = {
        'form': form,
        'title': 'Register for Edura'
    }
    return render(request, 'accounts/register.html', context)


@login_required(login_url='accounts:login')
def user_logout(request):
    """User logout view"""
    logout(request)
    messages.info(request, "You have been logged out successfully.")
    return redirect('accounts:login')


@login_required(login_url='accounts:login')
def user_profile(request):
    """User profile view"""
    # Ensure TeacherProfile exists
    profile, created = TeacherProfile.objects.get_or_create(user=request.user)
    
    if request.method == 'POST':
        user_form = UserProfileForm(request.POST, instance=request.user)
        profile_form = TeacherProfileForm(request.POST, request.FILES, instance=profile)
        
        if user_form.is_valid() and profile_form.is_valid():
            user_form.save()
            profile_form.save()
            messages.success(request, "Your profile has been updated successfully!")
            return redirect('accounts:profile')
    else:
        user_form = UserProfileForm(instance=request.user)
        profile_form = TeacherProfileForm(instance=profile)
    
    # Get stats for the profile page
    if request.user.is_superuser:
        students = Student.objects.all()
    else:
        students = Student.objects.filter(teacher=request.user)
        
    total_students = students.count()
    active_students = students.filter(enrollment_status='active').count()
    graduated_students = students.filter(enrollment_status='graduated').count()
    
    context = {
        'form': user_form,
        'profile_form': profile_form,
        'title': 'My Profile',
        'total_students': total_students,
        'active_students': active_students,
        'graduated_students': graduated_students
    }
    return render(request, 'accounts/profile.html', context)


@login_required(login_url='accounts:login')
def account_settings(request):
    """Account settings view"""
    if request.method == 'POST':
        # Handle password change
        if 'change_password' in request.POST:
            old_password = request.POST.get('old_password')
            new_password1 = request.POST.get('new_password1')
            new_password2 = request.POST.get('new_password2')
            
            if not request.user.check_password(old_password):
                messages.error(request, "Current password is incorrect.")
            elif new_password1 != new_password2:
                messages.error(request, "New passwords do not match.")
            elif len(new_password1) < 8:
                messages.error(request, "Password must be at least 8 characters long.")
            else:
                request.user.set_password(new_password1)
                request.user.save()
                # Keep user logged in after password change
                login(request, request.user)
                messages.success(request, "Your password has been changed successfully!")
                return redirect('accounts:settings')
    
    context = {
        'title': 'Account Settings'
    }
    return render(request, 'accounts/settings.html', context)
