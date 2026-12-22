from . import auth, sensors, signing, receipt
from .auth import AuthError, register, login

def authenticate_and_sign(email: str, password: str, subtext: str, provider=None):
    """Python-shell entry point: returns (signed_package, receipt_text). Raises AuthError on any bad factor."""
    sess = login(email, password, subtext)
    pkg = signing.sign(sess.email, sensors.read(provider), sess.signing_key)
    return pkg, receipt.render(pkg, signing.verify(pkg, sess.signing_key))

__all__ = ["register", "login", "authenticate_and_sign", "AuthError", "signing", "sensors", "receipt"]
