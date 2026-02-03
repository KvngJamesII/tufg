"""
VTU Naija API Integration
Handles airtime top-up requests to VTU Naija API
"""

import aiohttp
import asyncio
import uuid
from typing import Dict, Tuple, Optional
from config import VTU_API_KEY, VTU_API_URL, NETWORK_IDS


class VTUNaijaAPI:
    def __init__(self):
        self.api_key = VTU_API_KEY
        self.api_url = VTU_API_URL
        self.headers = {
            "Authorization": f"Token {self.api_key}",
            "Content-Type": "application/json"
        }

    def generate_request_id(self) -> str:
        """Generate a unique request ID for tracking"""
        return f"QS{uuid.uuid4().hex[:12].upper()}"

    async def send_airtime(self, phone_number: str, network: str, amount: int) -> Tuple[bool, str, Dict]:
        """
        Send airtime to a phone number
        
        Args:
            phone_number: Nigerian phone number (11 digits starting with 0)
            network: Network name (MTN, GLO, AIRTEL, 9MOBILE)
            amount: Amount in Naira
            
        Returns:
            Tuple of (success: bool, message: str, response: dict)
        """
        # Get network ID
        network_id = NETWORK_IDS.get(network.upper())
        if not network_id:
            return False, f"Invalid network: {network}", {}

        # Generate unique request ID
        request_id = self.generate_request_id()

        # Prepare request body
        payload = {
            "network": network_id,
            "mobile_number": phone_number,
            "Ported_number": "true",  # Bypass validator as recommended
            "request-id": request_id,
            "amount": str(amount),
            "airtime_type": "VTU"
        }

        try:
            async with aiohttp.ClientSession() as session:
                async with session.post(
                    self.api_url,
                    json=payload,
                    headers=self.headers,
                    timeout=aiohttp.ClientTimeout(total=60)
                ) as response:
                    response_data = await response.json()
                    
                    # Check response status
                    if response_data.get('status') == 'success' or response_data.get('Status') == 'successful':
                        return True, response_data.get('api_response', 'Airtime sent successfully'), {
                            'transaction_id': request_id,
                            'amount': amount,
                            'phone': phone_number,
                            'network': network,
                            'response': response_data
                        }
                    else:
                        error_msg = response_data.get('api_response', 'Transaction failed')
                        return False, error_msg, {
                            'transaction_id': request_id,
                            'response': response_data
                        }

        except aiohttp.ClientError as e:
            return False, f"Network error: {str(e)}", {'error': str(e)}
        except asyncio.TimeoutError:
            return False, "Request timed out. Please try again.", {'error': 'timeout'}
        except Exception as e:
            return False, f"An error occurred: {str(e)}", {'error': str(e)}

    async def check_balance(self) -> Tuple[bool, str]:
        """
        Check API account balance (if supported)
        Note: This endpoint may vary based on VTU Naija API documentation
        """
        try:
            async with aiohttp.ClientSession() as session:
                async with session.get(
                    f"{self.api_url.replace('/topup/', '/balance/')}",
                    headers=self.headers,
                    timeout=aiohttp.ClientTimeout(total=30)
                ) as response:
                    if response.status == 200:
                        data = await response.json()
                        return True, data.get('balance', 'Unknown')
                    else:
                        return False, "Could not fetch balance"
        except Exception as e:
            return False, str(e)

    def validate_phone_number(self, phone: str) -> Tuple[bool, str]:
        """
        Validate Nigerian phone number format
        
        Args:
            phone: Phone number to validate
            
        Returns:
            Tuple of (is_valid: bool, message: str)
        """
        # Remove any spaces or special characters
        phone = phone.strip().replace(" ", "").replace("-", "")
        
        # Check length
        if len(phone) != 11:
            return False, "Phone number must be 11 digits"
        
        # Check if starts with 0
        if not phone.startswith('0'):
            return False, "Phone number must start with 0"
        
        # Check if all digits
        if not phone.isdigit():
            return False, "Phone number must contain only digits"
        
        # Check valid prefixes
        valid_prefixes = [
            # MTN
            '0803', '0806', '0703', '0706', '0813', '0816', '0810', '0814', '0903', '0906', '0913', '0916',
            # Airtel
            '0802', '0808', '0708', '0812', '0701', '0902', '0901', '0907', '0912',
            # Glo
            '0805', '0807', '0705', '0815', '0811', '0905', '0915',
            # 9Mobile
            '0809', '0818', '0817', '0909', '0908'
        ]
        
        prefix = phone[:4]
        if prefix not in valid_prefixes:
            return False, f"Invalid phone number prefix: {prefix}"
        
        return True, "Valid phone number"

    def detect_network(self, phone: str) -> Optional[str]:
        """
        Auto-detect network from phone number prefix
        
        Args:
            phone: Phone number
            
        Returns:
            Network name or None if unknown
        """
        phone = phone.strip().replace(" ", "").replace("-", "")
        
        if len(phone) < 4:
            return None
        
        prefix = phone[:4]
        
        mtn_prefixes = ['0803', '0806', '0703', '0706', '0813', '0816', '0810', '0814', '0903', '0906', '0913', '0916']
        airtel_prefixes = ['0802', '0808', '0708', '0812', '0701', '0902', '0901', '0907', '0912']
        glo_prefixes = ['0805', '0807', '0705', '0815', '0811', '0905', '0915']
        nine_mobile_prefixes = ['0809', '0818', '0817', '0909', '0908']
        
        if prefix in mtn_prefixes:
            return "MTN"
        elif prefix in airtel_prefixes:
            return "AIRTEL"
        elif prefix in glo_prefixes:
            return "GLO"
        elif prefix in nine_mobile_prefixes:
            return "9MOBILE"
        
        return None


# Create global API instance
vtu_api = VTUNaijaAPI()


# Test function
async def test_api():
    """Test the VTU API (for development only)"""
    api = VTUNaijaAPI()
    
    # Test phone validation
    print("Testing phone validation...")
    print(api.validate_phone_number("08012345678"))
    print(api.validate_phone_number("0801234567"))  # Too short
    print(api.validate_phone_number("18012345678"))  # Doesn't start with 0
    
    # Test network detection
    print("\nTesting network detection...")
    print(f"08031234567 -> {api.detect_network('08031234567')}")
    print(f"08021234567 -> {api.detect_network('08021234567')}")
    print(f"08051234567 -> {api.detect_network('08051234567')}")
    print(f"08091234567 -> {api.detect_network('08091234567')}")


if __name__ == "__main__":
    asyncio.run(test_api())
