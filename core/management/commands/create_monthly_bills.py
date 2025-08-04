# core/management/commands/create_monthly_bills.py

import os
import razorpay
import re
from datetime import date

from django.core.management.base import BaseCommand, CommandError
from django.utils import timezone
from django.core.mail import send_mail
from django.conf import settings
from twilio.rest import Client
from core.models import User, Bill


def format_phone_number(phone):
    """
    Formats a phone number to E.164 format for Twilio.
    Example: +919876543210
    """
    # Remove all non-digit characters
    digits_only = re.sub(r"\D", "", phone)
    # Add the country code if it's missing
    if not digits_only.startswith("91"):
        # Assuming Indian numbers if no country code is present
        digits_only = "91" + digits_only
    return f"+{digits_only}"


class Command(BaseCommand):
    help = "Generates monthly bills, creates payment links, and sends notifications."

    def handle(self, *args, **options):
        summary = {
            "tenants_processed": 0,
            "bills_created": 0,
            "links_created": 0,
            "emails_sent": 0,
            "whatsapps_sent": 0,
            "errors": [],
        }

        try:
            razorpay_client = razorpay.Client(
                auth=(os.getenv("RAZORPAY_KEY_ID"), os.getenv("RAZORPAY_KEY_SECRET"))
            )
            twilio_client = Client(
                os.getenv("TWILIO_ACCOUNT_SID"), os.getenv("TWILIO_AUTH_TOKEN")
            )
        except Exception as e:
            raise CommandError(
                f"Failed to initialize API clients. Check your .env file. Error: {e}"
            )

        tenants = User.objects.filter(is_tenant=True, is_active=True)
        if not tenants.exists():
            self.stdout.write(self.style.WARNING("No active tenants found."))
            return "No active tenants found."

        today = timezone.now().date()
        next_month = today.month % 12 + 1
        next_year = today.year + (today.month // 12)
        due_date = date(next_year, next_month, 5)

        for tenant in tenants:
            if not hasattr(tenant, "profile"):
                error_msg = f"Skipping {tenant.username}: Tenant has no profile."
                summary["errors"].append(error_msg)
                self.stdout.write(self.style.WARNING(error_msg))
                continue

            summary["tenants_processed"] += 1
            bills_to_create = [
                {"type": "RENT", "amount": 10000.00},
                {"type": "WATER", "amount": 500.00},
            ]

            for bill_info in bills_to_create:
                bill, created = Bill.objects.get_or_create(
                    tenant=tenant,
                    bill_type=bill_info["type"],
                    due_date=due_date,
                    defaults={"amount": bill_info["amount"]},
                )

                # --- The Final, Robust Fix ---

                # Step 1: Create the payment link if it's missing.
                if not bill.payment_link:
                    self.stdout.write(
                        f"Creating payment link for {bill.bill_type} bill for {tenant.username}..."
                    )
                    try:
                        link_payload = {
                            "amount": int(bill.amount * 100),
                            "currency": "INR",
                            "accept_partial": False,
                            "description": f"{bill.bill_type} Bill for {tenant.get_full_name()}",
                            "customer": {
                                "name": tenant.get_full_name(),
                                "email": tenant.email,
                                "contact": tenant.profile.phone_number,
                            },
                            "notify": {"sms": False, "email": False},
                            "reminder_enable": True,
                            "notes": {"bill_id": str(bill.id)},
                        }
                        payment_link_data = razorpay_client.payment_link.create(
                            link_payload
                        )
                        bill.payment_link = payment_link_data["short_url"]
                        bill.payment_id = payment_link_data["id"]
                        bill.save()
                        summary["links_created"] += 1
                        self.stdout.write(
                            self.style.SUCCESS("--> Link created successfully.")
                        )
                    except Exception as e:
                        error_msg = (
                            f"Failed to create payment link for {tenant.username}: {e}"
                        )
                        summary["errors"].append(error_msg)
                        self.stdout.write(self.style.ERROR(error_msg))
                        continue  # Skip to the next bill if we can't create a link

                # Step 2: Always attempt to send notifications for unpaid bills.
                if bill.status == "UNPAID":
                    self.stdout.write(
                        f"Processing notifications for {bill.bill_type} bill for {tenant.username}..."
                    )
                    try:
                        # 2a. Email
                        self.stdout.write(
                            f"--> Attempting to send email to {tenant.email}..."
                        )
                        email_subject = f"Your Monthly {bill.bill_type} Bill is Ready"
                        email_message = f"Hello {tenant.first_name},\n\nYour bill for {bill.bill_type} is ₹{bill.amount}.\n\nYou can pay it here: {bill.payment_link}"
                        num_sent = send_mail(
                            email_subject,
                            email_message,
                            settings.DEFAULT_FROM_EMAIL,
                            [tenant.email],
                            fail_silently=False,
                        )
                        if num_sent > 0:
                            summary["emails_sent"] += 1
                            self.stdout.write(
                                self.style.SUCCESS(f"--> Email queued successfully.")
                            )
                        else:
                            self.stdout.write(
                                self.style.WARNING(
                                    f"--> Email not sent, but no error was raised."
                                )
                            )

                        # 2b. WhatsApp
                        twilio_whatsapp_number = os.getenv("TWILIO_WHATSAPP_NUMBER")
                        if not twilio_whatsapp_number:
                            self.stdout.write(
                                self.style.ERROR(
                                    "--> TWILIO_WHATSAPP_NUMBER not found in .env file. Skipping WhatsApp notification."
                                )
                            )
                            summary["errors"].append("TWILIO_WHATSAPP_NUMBER not set.")
                        else:
                            to_whatsapp_number_str = format_phone_number(
                                tenant.profile.phone_number
                            )
                            self.stdout.write(
                                f"--> Attempting to send WhatsApp to {to_whatsapp_number_str} from {twilio_whatsapp_number}..."
                            )
                            whatsapp_message = f"Hello {tenant.first_name}, your bill for *{bill.bill_type}* is ready.\nAmount: *₹{bill.amount}*\nPay securely here: {bill.payment_link}"
                            from_whatsapp_number = f"whatsapp:{twilio_whatsapp_number}"
                            message = twilio_client.messages.create(
                                body=whatsapp_message,
                                from_=from_whatsapp_number,
                                to=f"whatsapp:{to_whatsapp_number_str}",
                            )
                            summary["whatsapps_sent"] += 1
                            self.stdout.write(
                                self.style.SUCCESS(
                                    f"--> WhatsApp sent successfully. SID: {message.sid}"
                                )
                            )

                    except Exception as e:
                        error_msg = (
                            f"Failed to send notifications for {tenant.username}: {e}"
                        )
                        summary["errors"].append(error_msg)
                        self.stdout.write(self.style.ERROR(error_msg))

        self.stdout.write(self.style.SUCCESS("Finished generating bills."))
