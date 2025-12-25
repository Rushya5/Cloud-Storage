from typing import Optional
from fastapi_mail import FastMail, MessageSchema, ConnectionConfig, MessageType
from ..core.config import settings
import logging

logger = logging.getLogger(__name__)

# Email configuration
mail_config = None
fast_mail = None

if settings.MAIL_ENABLED and settings.MAIL_SERVER:
    mail_config = ConnectionConfig(
        MAIL_USERNAME=settings.MAIL_USERNAME,
        MAIL_PASSWORD=settings.MAIL_PASSWORD,
        MAIL_FROM=settings.MAIL_FROM,
        MAIL_PORT=settings.MAIL_PORT,
        MAIL_SERVER=settings.MAIL_SERVER,
        MAIL_FROM_NAME=settings.MAIL_FROM_NAME,
        MAIL_STARTTLS=settings.MAIL_STARTTLS,
        MAIL_SSL_TLS=settings.MAIL_SSL_TLS,
        USE_CREDENTIALS=settings.MAIL_USE_CREDENTIALS,
        VALIDATE_CERTS=settings.MAIL_VALIDATE_CERTS,
        TEMPLATE_FOLDER=None
    )
    fast_mail = FastMail(mail_config)


class EmailService:
    def __init__(self):
        self.enabled = settings.MAIL_ENABLED and fast_mail is not None
    
    async def send_email(
        self,
        to: str,
        subject: str,
        body: str,
        html_body: Optional[str] = None
    ) -> bool:
        """Send an email"""
        if not self.enabled:
            logger.warning(f"Email service disabled. Would send to {to}: {subject}")
            return False
        
        try:
            message = MessageSchema(
                subject=subject,
                recipients=[to],
                body=body,
                subtype=MessageType.html if html_body else MessageType.plain
            )
            
            if html_body:
                message.body = html_body
            
            await fast_mail.send_message(message)
            logger.info(f"Email sent successfully to {to}")
            return True
        except Exception as e:
            logger.error(f"Failed to send email to {to}: {e}")
            return False
    
    async def send_verification_email(self, email: str, token: str) -> bool:
        """Send email verification email"""
        verification_url = f"{settings.FRONTEND_URL}/verify-email?token={token}"
        
        html_body = f"""
        <html>
        <body>
            <h2>Verify Your Email Address</h2>
            <p>Thank you for signing up! Please verify your email address by clicking the link below:</p>
            <p><a href="{verification_url}" style="background-color: #4CAF50; color: white; padding: 10px 20px; text-decoration: none; border-radius: 5px;">Verify Email</a></p>
            <p>Or copy and paste this link into your browser:</p>
            <p>{verification_url}</p>
            <p>This link will expire in {settings.EMAIL_VERIFICATION_TOKEN_EXPIRE_HOURS} hours.</p>
            <p>If you didn't create an account, please ignore this email.</p>
        </body>
        </html>
        """
        
        return await self.send_email(
            to=email,
            subject="Verify Your Email Address",
            body=f"Please verify your email by visiting: {verification_url}",
            html_body=html_body
        )
    
    async def send_password_reset_email(self, email: str, token: str) -> bool:
        """Send password reset email"""
        reset_url = f"{settings.FRONTEND_URL}/reset-password?token={token}"
        
        html_body = f"""
        <html>
        <body>
            <h2>Reset Your Password</h2>
            <p>You requested to reset your password. Click the link below to reset it:</p>
            <p><a href="{reset_url}" style="background-color: #2196F3; color: white; padding: 10px 20px; text-decoration: none; border-radius: 5px;">Reset Password</a></p>
            <p>Or copy and paste this link into your browser:</p>
            <p>{reset_url}</p>
            <p>This link will expire in {settings.PASSWORD_RESET_TOKEN_EXPIRE_HOURS} hour(s).</p>
            <p>If you didn't request a password reset, please ignore this email.</p>
        </body>
        </html>
        """
        
        return await self.send_email(
            to=email,
            subject="Reset Your Password",
            body=f"Reset your password by visiting: {reset_url}",
            html_body=html_body
        )
    
    async def send_welcome_email(self, email: str) -> bool:
        """Send welcome email after email verification"""
        html_body = f"""
        <html>
        <body>
            <h2>Welcome to Cloud Storage!</h2>
            <p>Your email has been verified successfully. You can now use all features of the platform.</p>
            <p>Thank you for joining us!</p>
        </body>
        </html>
        """
        
        return await self.send_email(
            to=email,
            subject="Welcome to Cloud Storage!",
            body="Your email has been verified successfully.",
            html_body=html_body
        )


email_service = EmailService()

