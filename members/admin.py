from django.contrib import admin
from .models import Chama, Member


@admin.register(Chama)
class ChamaAdmin(admin.ModelAdmin):
    list_display = ('name', 'registration_number', 'leader', 'phone_number', 'created_at')
    search_fields = ('name', 'registration_number', 'leader__username')


@admin.register(Member)
class MemberAdmin(admin.ModelAdmin):
    list_display = ('member_number', 'first_name', 'last_name', 'chama', 'phone_number', 'status')
    list_filter = ('status', 'chama')
    search_fields = ('member_number', 'first_name', 'last_name', 'id_number', 'phone_number')