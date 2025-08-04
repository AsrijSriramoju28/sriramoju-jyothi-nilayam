# core/admin.py

from django.contrib import admin
from django.urls import path
from django.http import HttpResponseRedirect
from django.core.management import call_command
from django.contrib import messages
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin

from .models import User, TenantProfile, Bill, Complaint


# This inline allows you to edit the TenantProfile directly from the User page
# which is very convenient for your father.
class TenantProfileInline(admin.StackedInline):
    model = TenantProfile
    can_delete = False
    verbose_name_plural = "Tenant Profile"
    fk_name = "user"


# Define the admin class for the User model
@admin.register(User)
class CustomUserAdmin(BaseUserAdmin):
    # This adds the "is_tenant" checkbox to the add/edit user pages
    fieldsets = BaseUserAdmin.fieldsets + (
        ("Tenant Status", {"fields": ("is_tenant",)}),
    )
    add_fieldsets = BaseUserAdmin.add_fieldsets + (
        ("Tenant Status", {"fields": ("is_tenant",)}),
    )

    # Link the TenantProfile to this admin page
    inlines = (TenantProfileInline,)

    # Add 'is_tenant' to the list display on the User page
    list_display = (
        "username",
        "email",
        "first_name",
        "last_name",
        "is_staff",
        "is_tenant",
    )
    list_select_related = ("profile",)

    # This ensures the TenantProfile form only shows up for existing users, not new ones
    def get_inline_instances(self, request, obj=None):
        if not obj:
            return list()
        return super().get_inline_instances(request, obj)


# Define the admin class for the Bill model
@admin.register(Bill)
class BillAdmin(admin.ModelAdmin):
    list_display = ("tenant", "bill_type", "amount", "due_date", "status")
    list_filter = ("status", "bill_type", "due_date")
    search_fields = ("tenant__username", "tenant__first_name", "tenant__last_name")

    # --- ADD THIS LINE ---
    # This makes the fields visible but not editable in the admin panel.
    readonly_fields = ("payment_link", "payment_id")

    # This adds the custom "Generate Bills" button
    def get_urls(self):
        urls = super().get_urls()
        custom_urls = [
            path(
                "generate-monthly-bills/",
                self.admin_site.admin_view(self.generate_bills_view),
                name="generate-monthly-bills",
            )
        ]
        return custom_urls + urls

    # This is the view that runs when the button is clicked
    def generate_bills_view(self, request):
        try:
            # This runs our management command
            call_command("create_monthly_bills")
            # We'll display a generic success message.
            # The detailed output will be in the server console.
            self.message_user(
                request,
                "Successfully started the bill generation process.",
                messages.SUCCESS,
            )
        except Exception as e:
            # Catch any unexpected critical error during the command execution
            self.message_user(
                request, f"A critical error occurred: {e}", messages.ERROR
            )

        # Redirect back to the bill list page
        return HttpResponseRedirect("../")


# Define the admin class for the Complaint model
@admin.register(Complaint)
class ComplaintAdmin(admin.ModelAdmin):
    list_display = ("tenant", "title", "status", "created_at")
    list_filter = ("status", "created_at")
    search_fields = ("title", "description", "tenant__username")


# Register TenantProfile so it can be viewed/edited directly if needed,
# though editing via the User page is usually easier.
@admin.register(TenantProfile)
class TenantProfileAdmin(admin.ModelAdmin):
    list_display = ("user", "apartment_number", "phone_number")
