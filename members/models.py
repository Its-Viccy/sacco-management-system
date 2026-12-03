from django.db import models
from django.contrib.auth.models import User


class Chama(models.Model):
    name = models.CharField(max_length=120, unique=True)
    registration_number = models.CharField(max_length=50, blank=True, null=True)
    leader = models.OneToOneField(User, on_delete=models.CASCADE, related_name='managed_chama')
    phone_number = models.CharField(max_length=15, blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.name


class Member(models.Model):
    STATUS_CHOICES = (
        ('active', 'Active'),
        ('dormant', 'Dormant'),
        ('suspended', 'Suspended'),
        ('exited', 'Exited'),
    )

    chama = models.ForeignKey(Chama, on_delete=models.CASCADE, related_name='members', null=True, blank=True)
    user = models.OneToOneField(User, on_delete=models.CASCADE, null=True, blank=True, related_name='member_profile')
    member_number = models.CharField(max_length=20, unique=True, blank=True)
    first_name = models.CharField(max_length=50)
    last_name = models.CharField(max_length=50)
    id_number = models.CharField(max_length=20, unique=True)
    phone_number = models.CharField(max_length=15)
    email = models.EmailField(blank=True, null=True)
    address = models.TextField(blank=True, null=True)
    date_joined = models.DateField(auto_now_add=True)
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default='active')

    def save(self, *args, **kwargs):
        if not self.member_number:
            last_member = Member.objects.order_by('-id').first()
            next_id = (last_member.id + 1) if last_member else 1
            self.member_number = f"SACCO-{next_id:04d}"
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.member_number} - {self.first_name} {self.last_name}"