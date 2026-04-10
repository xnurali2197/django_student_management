from django import forms
from .models import Student, Group, Payment, Feedback, Achievement

class GroupForm(forms.ModelForm):
    class Meta:
        model = Group
        fields = ['name', 'schedule_type', 'image', 'description']
        widgets = {
            'name': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Group Name'}),
            'schedule_type': forms.Select(attrs={'class': 'form-select'}),
            'image': forms.FileInput(attrs={'class': 'form-control'}),
            'description': forms.Textarea(attrs={'class': 'form-control', 'rows': 3, 'placeholder': 'Optional description'}),
        }

class StudentForm(forms.ModelForm):
    
    def __init__(self, user, *args, **kwargs):
        super(StudentForm, self).__init__(*args, **kwargs)
        if user and not user.is_superuser:
            self.fields['groups'].queryset = Group.objects.filter(teacher=user)

    class Meta:
        model = Student
        fields = [
            'first_name',
            'last_name',
            'phone_number',
            'birth_date', 
            'gender', 
            'groups',
            'current_academic_level', 
            'enrollment_status',
            'photo'
        ]
        widgets = {
            'first_name': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'First Name'}),
            'last_name': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Last Name'}),
            'phone_number': forms.TextInput(attrs={'class': 'form-control', 'placeholder': '+998 90 123 45 67'}),
            'birth_date': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'gender': forms.RadioSelect(attrs={'class': 'form-check-input'}),
            'groups': forms.CheckboxSelectMultiple(attrs={'class': 'form-check-input'}),
            'current_academic_level': forms.Select(attrs={'class': 'form-select'}),
            'enrollment_status': forms.Select(attrs={'class': 'form-select'}),
            'photo': forms.FileInput(attrs={'class': 'form-control'}),
        } 

class PaymentForm(forms.ModelForm):
    def __init__(self, user, *args, **kwargs):
        super(PaymentForm, self).__init__(*args, **kwargs)
        if user and not user.is_superuser:
            self.fields['student'].queryset = Student.objects.filter(teacher=user)
            self.fields['group'].queryset = Group.objects.filter(teacher=user)
    
    class Meta:
        model = Payment
        fields = ['student', 'group', 'amount', 'date', 'month_for', 'is_paid']
        widgets = {
            'student': forms.Select(attrs={'class': 'form-select select2'}),
            'group': forms.Select(attrs={'class': 'form-select'}),
            'amount': forms.NumberInput(attrs={'class': 'form-control', 'placeholder': 'Amount'}),
            'date': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'month_for': forms.DateInput(attrs={'class': 'form-control', 'type': 'month'}),
            'is_paid': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        }

class FeedbackForm(forms.ModelForm):
    def __init__(self, user, *args, **kwargs):
        super(FeedbackForm, self).__init__(*args, **kwargs)
        if user and not user.is_superuser:
            self.fields['student'].queryset = Student.objects.filter(teacher=user)
    
    class Meta:
        model = Feedback
        fields = ['student', 'title', 'content', 'is_weekly']
        widgets = {
            'student': forms.Select(attrs={'class': 'form-select select2'}),
            'title': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Feedback Title'}),
            'content': forms.Textarea(attrs={'class': 'form-control', 'rows': 5, 'placeholder': 'Write your feedback here...'}),
            'is_weekly': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        }

class AchievementForm(forms.ModelForm):
    class Meta:
        model = Achievement
        fields = ['title', 'description', 'date_earned', 'file']
        widgets = {
            'title': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Achievement Title (e.g., IELTS 7.5)'}),
            'description': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
            'date_earned': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'file': forms.FileInput(attrs={'class': 'form-control'}),
        }