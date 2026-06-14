import smtplib
import logging
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from app.config import settings

logger = logging.getLogger("EmailService")

class EmailService:
    def __init__(self):
        self.enabled = settings.SMTP_HOST != "smtp.gmail.com" or settings.SMTP_PASSWORD != "mock-password"

    def send_email(self, to_email: str, subject: str, html_content: str):
        if not self.enabled:
            logger.info(f"[MOCK EMAIL] To: {to_email} | Subject: {subject}")
            logger.debug(f"[MOCK EMAIL CONTENT]\n{html_content}")
            return

        msg = MIMEMultipart()
        msg['From'] = settings.SMTP_FROM_EMAIL
        msg['To'] = to_email
        msg['Subject'] = subject
        
        msg.attach(MIMEText(html_content, 'html'))
        
        try:
            with smtplib.SMTP(settings.SMTP_HOST, settings.SMTP_PORT) as server:
                server.starttls()
                server.login(settings.SMTP_USER, settings.SMTP_PASSWORD)
                server.sendmail(settings.SMTP_FROM_EMAIL, to_email, msg.as_string())
            logger.info(f"Email sent successfully to {to_email}")
        except Exception as e:
            logger.error(f"Failed to send email to {to_email}: {e}")

    def send_interview_scheduled(self, candidate_name: str, candidate_email: str, role: str, scheduled_time: str, meet_link: str):
        subject = f"Interview Scheduled: {role} Position"
        html = f"""
        <html>
            <body style="font-family: Arial, sans-serif; color: #333;">
                <h2 style="color: #4F46E5;">Hello {candidate_name},</h2>
                <p>Your interview for the position of <strong>{role}</strong> has been scheduled successfully.</p>
                <p><strong>Scheduled Time:</strong> {scheduled_time}</p>
                <p><strong>Google Meet Link:</strong> <a href="{meet_link}">{meet_link}</a></p>
                <br/>
                <p>Please make sure to join on time and ensure your camera and microphone are working properly.</p>
                <br/>
                <p>Best regards,<br/>InterviewAI Team</p>
            </body>
        </html>
        """
        self.send_email(candidate_email, subject, html)

    def send_report_completed(self, recruiter_email: str, candidate_name: str, role: str, report_url: str):
        subject = f"Interview Report Ready: {candidate_name} ({role})"
        html = f"""
        <html>
            <body style="font-family: Arial, sans-serif; color: #333;">
                <h2 style="color: #4F46E5;">Hello,</h2>
                <p>The AI evaluation report for <strong>{candidate_name}</strong> for the <strong>{role}</strong> role is now ready.</p>
                <p>You can view the detailed dashboard and download the professional PDF report at the link below:</p>
                <p><a href="{report_url}" style="background-color: #4F46E5; color: white; padding: 10px 20px; text-decoration: none; border-radius: 5px; display: inline-block;">View Assessment Report</a></p>
                <br/>
                <p>Best regards,<br/>InterviewAI Team</p>
            </body>
        </html>
        """
        self.send_email(recruiter_email, subject, html)

email_service = EmailService()
