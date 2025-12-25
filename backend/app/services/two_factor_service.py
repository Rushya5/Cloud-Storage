from typing import Optional
import pyotp
import qrcode
import io
import base64
from ..core.config import settings


class TwoFactorService:
    def __init__(self):
        self.issuer_name = "Cloud Storage"
    
    def generate_secret(self) -> str:
        """Generate a new TOTP secret"""
        return pyotp.random_base32()
    
    def get_provisioning_uri(self, email: str, secret: str) -> str:
        """Get provisioning URI for QR code"""
        totp = pyotp.TOTP(secret)
        return totp.provisioning_uri(
            name=email,
            issuer_name=self.issuer_name
        )
    
    def generate_qr_code(self, email: str, secret: str) -> str:
        """Generate QR code as base64 string"""
        uri = self.get_provisioning_uri(email, secret)
        
        qr = qrcode.QRCode(
            version=1,
            error_correction=qrcode.constants.ERROR_CORRECT_L,
            box_size=10,
            border=4,
        )
        qr.add_data(uri)
        qr.make(fit=True)
        
        img = qr.make_image(fill_color="black", back_color="white")
        
        # Convert to base64
        buffer = io.BytesIO()
        img.save(buffer, format='PNG')
        img_str = base64.b64encode(buffer.getvalue()).decode()
        
        return f"data:image/png;base64,{img_str}"
    
    def verify_code(self, secret: str, code: str) -> bool:
        """Verify TOTP code"""
        totp = pyotp.TOTP(secret)
        return totp.verify(code, valid_window=1)  # Allow 1 time step window
    
    def get_current_code(self, secret: str) -> str:
        """Get current TOTP code (for testing)"""
        totp = pyotp.TOTP(secret)
        return totp.now()


two_factor_service = TwoFactorService()

