import uuid
from django.db import models
from django.contrib.auth.models import User
from django.db.models.signals import pre_save
from django.dispatch import receiver

class Group(models.Model):
    SCHEDULE_CHOICES = (
        ('everyday', 'Every Day (Mon-Sat)'),
        ('odd', 'Odd Days (Mon, Wed, Fri)'),
        ('even', 'Even Days (Tue, Thu, Sat)'),
    )
    
    name = models.CharField(max_length=100)
    teacher = models.ForeignKey(User, on_delete=models.CASCADE, related_name='teaching_groups')
    schedule_type = models.CharField(max_length=20, choices=SCHEDULE_CHOICES, default='odd')
    image = models.ImageField(upload_to='group_logos/', blank=True, null=True)
    description = models.TextField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.name

    @property
    def logo_initials(self):
        return "".join([word[0] for word in self.name.split()[:2]]).upper()

class Student(models.Model):

    GENDER_CHOICES = (
        ('M', 'Male'),
        ('F', 'Female'),
        ('O', 'Other'),
    )

    CURRENT_ACADEMIC_LEVELS = (
        ('Beginner', 'Beginner'),
        ('Elementary', 'Elementary'), 
        ('Pre-Intermediate', 'Pre-Intermediate'),
        ('Intermediate', 'Intermediate'),
        ('Upper-Intermediate', 'Upper-Intermediate'),
        ('Advanced', 'Advanced'),
    )

    ENROLLMENT_STATUS_CHOICES = (
        ('active', 'Active'),
        ('inactive', 'Inactive'),
        ('graduated', 'Graduated'),
        ('dropped', 'Dropped'),
        ('transferred', 'Transferred'),
    )

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    teacher = models.ForeignKey(User, on_delete=models.CASCADE, related_name='students')
    groups = models.ManyToManyField(Group, related_name='students', blank=True)
    
    first_name = models.CharField('First Name', max_length=50)
    last_name = models.CharField('Last Name', max_length=50)
    phone_number = models.CharField('Phone Number', max_length=15, blank=True, null=True)
    birth_date = models.DateField('Birth Date')
    gender = models.CharField('Gender', max_length=10, choices=GENDER_CHOICES, default='M')
    current_academic_level = models.CharField('Current Academic Level', max_length=30, choices=CURRENT_ACADEMIC_LEVELS, default='Beginner', blank=True, null=True)
    enrollment_status = models.CharField('Enrollment Status', max_length=20, choices=ENROLLMENT_STATUS_CHOICES, default='active')
    photo = models.ImageField('Photo', upload_to='student_photos/', blank=True, null=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.first_name} {self.last_name}"
    

    def get_age(self):
        from datetime import date
        today = date.today()
        # Check if birth_date is None just in case, though model field implies required
        if not self.birth_date:
            return 0
        age = today.year - self.birth_date.year - ((today.month, today.day) < (self.birth_date.month, self.birth_date.day))
        return age

class Attendance(models.Model):
    STATUS_CHOICES = (
        ('present', 'Present (+)'),
        ('absent', 'Absent (-)'),
    )
    student = models.ForeignKey(Student, on_delete=models.CASCADE, related_name='attendance')
    group = models.ForeignKey(Group, on_delete=models.CASCADE, related_name='attendance_records')
    date = models.DateField()
    status = models.CharField(max_length=10, choices=STATUS_CHOICES)
    is_paid = models.BooleanField(default=False)
    feedback = models.TextField(blank=True, null=True)
    
    class Meta:
        unique_together = ('student', 'group', 'date')

class Payment(models.Model):
    student = models.ForeignKey(Student, on_delete=models.CASCADE, related_name='payments')
    group = models.ForeignKey(Group, on_delete=models.CASCADE, null=True, blank=True)
    amount = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    date = models.DateField(help_text="Payment Date")
    month_for = models.DateField(help_text="The month this payment is for (e.g., 2023-10-01)", null=True, blank=True)
    is_paid = models.BooleanField(default=False)
    
    def __str__(self):
        return f"{self.student} - {self.amount} - {'Paid' if self.is_paid else 'Unpaid'}"

class Feedback(models.Model):
    student = models.ForeignKey(Student, on_delete=models.CASCADE, related_name='feedbacks')
    teacher = models.ForeignKey(User, on_delete=models.CASCADE)
    title = models.CharField(max_length=200, default="Weekly Feedback")
    content = models.TextField()
    is_weekly = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

class Blacklist(models.Model):
    student = models.ForeignKey(Student, on_delete=models.CASCADE, related_name='blacklist_records')
    group = models.ForeignKey(Group, on_delete=models.CASCADE, related_name='blacklisted_students')
    reason = models.TextField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('student', 'group')

    def __str__(self):
        return f"{self.student} - Blacklisted in {self.group}"

class TeacherProfile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='profile')
    photo = models.ImageField('Photo', upload_to='teacher_photos/', blank=True, null=True)

    def __str__(self):
        return self.user.username

class Achievement(models.Model):
    student = models.ForeignKey(Student, on_delete=models.CASCADE, related_name='achievements')
    title = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    date_earned = models.DateField()
    file = models.FileField(upload_to='achievements/', blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.student} - {self.title}"

class GroupDailyFeedback(models.Model):
    group = models.ForeignKey(Group, on_delete=models.CASCADE, related_name='daily_feedbacks')
    date = models.DateField()
    feedback = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('group', 'date')

    def __str__(self):
        return f"Feedback for {self.group.name} on {self.date}"

@receiver(pre_save, sender=Group)
def group_pre_save(sender, instance, **kwargs):
    instance.name = instance.name.strip()

@receiver(pre_save, sender=Student)
def student_pre_save(sender, instance, **kwargs):
    instance.first_name = instance.first_name.strip()
    instance.last_name = instance.last_name.strip()