"""cure-api — Python client for Cure-BMI, Space-receipt/1, FIKU and Sigma Space.

Two modes
---------
Local mode (in-repo):
    from cure_api.local import SigmaSpaceLocal
    client = SigmaSpaceLocal()
    result = client.issue("user@example.com", skip_qpu=True)

HTTP mode (REST endpoint):
    from cure_api import CureClient
    client = CureClient(base_url="https://your-api.example.com")
    result = client.sigma_space.issue("user@example.com")
"""

from .client import CureClient
from .sigma_space import SigmaSpaceClient
from .fiku import FIKUClient

__version__ = "0.1.0"
__all__ = ["CureClient", "SigmaSpaceClient", "FIKUClient"]
