from typing import Optional
import subprocess
import os
from ..core.config import settings


class AntivirusService:
    def __init__(self):
        self.enabled = settings.ANTIVIRUS_ENABLED
        self.clamd_socket = settings.CLAMD_SOCKET
        self.quarantine_path = settings.QUARANTINE_PATH
    
    def scan_file(self, file_path: str) -> tuple[bool, Optional[str]]:
        """Scan a file for viruses. Returns (is_safe, error_message)"""
        if not self.enabled:
            return True, None
        
        try:
            # Use clamdscan or clamscan
            if os.path.exists(self.clamd_socket):
                # Use clamd (daemon)
                result = subprocess.run(
                    ["clamdscan", "--no-summary", file_path],
                    capture_output=True,
                    text=True,
                    timeout=30
                )
            else:
                # Use clamscan (standalone)
                result = subprocess.run(
                    ["clamscan", "--no-summary", file_path],
                    capture_output=True,
                    text=True,
                    timeout=60
                )
            
            # Exit code 0 = clean, 1 = virus found
            if result.returncode == 0:
                return True, None
            elif result.returncode == 1:
                return False, "Virus detected in file"
            else:
                return False, f"Scan error: {result.stderr}"
        
        except subprocess.TimeoutExpired:
            return False, "Virus scan timeout"
        except FileNotFoundError:
            return False, "ClamAV not installed or not in PATH"
        except Exception as e:
            return False, f"Scan error: {str(e)}"
    
    def quarantine_file(self, file_path: str, reason: str) -> bool:
        """Move file to quarantine"""
        try:
            os.makedirs(self.quarantine_path, exist_ok=True)
            filename = os.path.basename(file_path)
            quarantine_file = os.path.join(self.quarantine_path, filename)
            
            # Move file to quarantine
            os.rename(file_path, quarantine_file)
            return True
        except Exception as e:
            print(f"Error quarantining file: {e}")
            return False


antivirus_service = AntivirusService()

