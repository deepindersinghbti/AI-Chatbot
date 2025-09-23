import os
from django.core.mail import send_mail, EmailMultiAlternatives
from django.template.loader import render_to_string
from django.conf import settings
from django.utils.html import strip_tags
from .models import Grievance


class EmailService:
    """Service for handling email communications"""

    @staticmethod
    def send_grievance_confirmation(grievance: Grievance) -> bool:
        """Send confirmation email when grievance is submitted"""
        try:
            subject = f"Grievance Confirmation - {grievance.subject}"

            # HTML content
            html_content = render_to_string('emails/grievance_confirmation.html', {
                'grievance': grievance,
                'grievance_id': grievance.id,
            })

            # Plain text content
            text_content = strip_tags(html_content)

            # Create email
            email = EmailMultiAlternatives(
                subject=subject,
                body=text_content,
                from_email=settings.DEFAULT_FROM_EMAIL,
                to=[grievance.email]
            )

            # Attach HTML content
            email.attach_alternative(html_content, "text/html")

            # Send email
            email.send()

            return True

        except Exception as e:
            print(f"Error sending grievance confirmation email: {str(e)}")
            return False

    @staticmethod
    def send_grievance_assigned_notification(grievance: Grievance) -> bool:
        """Send notification when grievance is assigned to staff"""
        try:
            subject = f"Grievance Assigned - {grievance.subject}"

            # HTML content
            html_content = render_to_string('emails/grievance_assigned.html', {
                'grievance': grievance,
                'assigned_to': grievance.assigned_to,
            })

            # Plain text content
            text_content = strip_tags(html_content)

            # Create email to customer
            customer_email = EmailMultiAlternatives(
                subject=subject,
                body=text_content,
                from_email=settings.DEFAULT_FROM_EMAIL,
                to=[grievance.email]
            )
            customer_email.attach_alternative(html_content, "text/html")
            customer_email.send()

            # Notify assigned staff member
            if grievance.assigned_to and grievance.assigned_to.email:
                staff_subject = f"New Grievance Assigned - {grievance.subject}"
                staff_html = render_to_string('emails/staff_grievance_assigned.html', {
                    'grievance': grievance,
                    'assigned_to': grievance.assigned_to,
                })
                staff_text = strip_tags(staff_html)

                staff_email = EmailMultiAlternatives(
                    subject=staff_subject,
                    body=staff_text,
                    from_email=settings.DEFAULT_FROM_EMAIL,
                    to=[grievance.assigned_to.email]
                )
                staff_email.attach_alternative(staff_html, "text/html")
                staff_email.send()

            return True

        except Exception as e:
            print(f"Error sending grievance assignment notification: {str(e)}")
            return False

    @staticmethod
    def send_grievance_resolved_notification(grievance: Grievance) -> bool:
        """Send notification when grievance is resolved"""
        try:
            subject = f"Grievance Resolved - {grievance.subject}"

            # HTML content
            html_content = render_to_string('emails/grievance_resolved.html', {
                'grievance': grievance,
                'resolution_notes': grievance.resolution_notes,
            })

            # Plain text content
            text_content = strip_tags(html_content)

            # Create email
            email = EmailMultiAlternatives(
                subject=subject,
                body=text_content,
                from_email=settings.DEFAULT_FROM_EMAIL,
                to=[grievance.email]
            )

            # Attach HTML content
            email.attach_alternative(html_content, "text/html")

            # Send email
            email.send()

            return True

        except Exception as e:
            print(f"Error sending grievance resolution notification: {str(e)}")
            return False

    @staticmethod
    def send_satisfaction_survey(grievance: Grievance) -> bool:
        """Send satisfaction survey after grievance resolution"""
        try:
            subject = f"Please Rate Your Experience - {grievance.subject}"

            # HTML content
            html_content = render_to_string('emails/satisfaction_survey.html', {
                'grievance': grievance,
                'survey_url': f"{settings.SITE_URL}/grievance/{grievance.id}/survey/" if hasattr(settings, 'SITE_URL') else "#",
            })

            # Plain text content
            text_content = strip_tags(html_content)

            # Create email
            email = EmailMultiAlternatives(
                subject=subject,
                body=text_content,
                from_email=settings.DEFAULT_FROM_EMAIL,
                to=[grievance.email]
            )

            # Attach HTML content
            email.attach_alternative(html_content, "text/html")

            # Send email
            email.send()

            return True

        except Exception as e:
            print(f"Error sending satisfaction survey: {str(e)}")
            return False

    @staticmethod
    def send_chatbot_fallback_message(user_email: str, user_message: str, chatbot_response: str) -> bool:
        """Send email when chatbot needs human assistance"""
        try:
            subject = "Chatbot Assistance Request"

            # HTML content
            html_content = render_to_string('emails/chatbot_fallback.html', {
                'user_email': user_email,
                'user_message': user_message,
                'chatbot_response': chatbot_response,
            })

            # Plain text content
            text_content = strip_tags(html_content)

            # Create email to support team
            email = EmailMultiAlternatives(
                subject=subject,
                body=text_content,
                from_email=settings.DEFAULT_FROM_EMAIL,
                to=[settings.DEFAULT_FROM_EMAIL]  # Send to support team
            )

            # Attach HTML content
            email.attach_alternative(html_content, "text/html")

            # Send email
            email.send()

            return True

        except Exception as e:
            print(f"Error sending chatbot fallback message: {str(e)}")
            return False


class EmailTemplateManager:
    """Manager for email templates and content"""

    @staticmethod
    def get_grievance_confirmation_template(grievance: Grievance) -> str:
        """Get HTML template for grievance confirmation"""
        return f"""
        <html>
        <body>
            <h2>Grievance Confirmation</h2>
            <p>Dear {grievance.user.get_full_name() or grievance.user.username},</p>

            <p>Thank you for submitting your grievance. We have received your complaint and it has been registered with the following details:</p>

            <div style="border: 1px solid #ddd; padding: 15px; margin: 20px 0;">
                <h3>Grievance Details:</h3>
                <p><strong>Reference ID:</strong> {grievance.id}</p>
                <p><strong>Subject:</strong> {grievance.subject}</p>
                <p><strong>Category:</strong> {grievance.category or 'Not specified'}</p>
                <p><strong>Priority:</strong> {grievance.priority}</p>
                <p><strong>Status:</strong> {grievance.status}</p>
                <p><strong>Submitted:</strong> {grievance.created_at.strftime('%Y-%m-%d %H:%M')}</p>
            </div>

            <p>We will review your grievance and get back to you within 24-48 hours. You can track the status of your grievance using the reference ID above.</p>

            <p>If you have any additional information to provide, please reply to this email with the reference ID in the subject line.</p>

            <p>Best regards,<br>Customer Service Team</p>
        </body>
        </html>
        """

    @staticmethod
    def get_grievance_resolved_template(grievance: Grievance) -> str:
        """Get HTML template for grievance resolution"""
        return f"""
        <html>
        <body>
            <h2>Grievance Resolved</h2>
            <p>Dear {grievance.user.get_full_name() or grievance.user.username},</p>

            <p>Great news! Your grievance has been resolved. Here are the details:</p>

            <div style="border: 1px solid #ddd; padding: 15px; margin: 20px 0;">
                <h3>Resolution Details:</h3>
                <p><strong>Reference ID:</strong> {grievance.id}</p>
                <p><strong>Subject:</strong> {grievance.subject}</p>
                <p><strong>Resolution:</strong></p>
                <div style="background: #f5f5f5; padding: 10px; margin: 10px 0;">
                    {grievance.resolution_notes or 'Issue has been resolved to your satisfaction.'}
                </div>
                <p><strong>Resolved on:</strong> {grievance.resolved_at.strftime('%Y-%m-%d %H:%M') if grievance.resolved_at else 'N/A'}</p>
            </div>

            <p>We hope this resolution meets your expectations. If you have any further concerns, please don't hesitate to contact us.</p>

            <p>Best regards,<br>Customer Service Team</p>
        </body>
        </html>
        """
