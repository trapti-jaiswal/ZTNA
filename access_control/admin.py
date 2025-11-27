from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from .models import CustomUser

class CustomUserAdmin(UserAdmin):
    model = CustomUser

    # Add fields to display in admin panel
    list_display = ['username', 'email', 'department', 'role', 'is_approved', 'is_staff', 'is_superuser']
    list_filter = ['role', 'department', 'is_approved', 'is_staff']

    # Add role field to the edit form
    fieldsets = UserAdmin.fieldsets + (
        (None, {'fields': ('department', 'role', 'is_approved')}),
    )

    add_fieldsets = UserAdmin.add_fieldsets + (
        (None, {'fields': ('department', 'role', 'is_approved')}),
    )

admin.site.register(CustomUser, CustomUserAdmin)