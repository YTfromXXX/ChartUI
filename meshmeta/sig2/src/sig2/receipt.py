SKULL = r"""
        _.--""--._
      .'  _    _  `.
     /   (o)  (o)   \
    |       /\       |
     \     /__\     /
      `.  \\\\//  .'
        |_|_|_|_|
        '-------'
"""

def render(pkg: dict, verified: bool) -> str:
    s = pkg["sensors"]; w = 56; line = "+" + "-" * w + "+"
    row = lambda t: "| " + t.ljust(w - 2) + " |"
    xyz = lambda k: f"{s[k]['x']:>10.4f} {s[k]['y']:>10.4f} {s[k]['z']:>10.4f} {s[k]['unit']}"
    out = [SKULL.rstrip("\n"), line, row("SIG2 RECEIPT  [ SKULL-SEAL ]"), line,
           row(f"email   : {pkg['email']}"),
           row(f"auth    : {'OK (password + sub-text)' if verified else 'FAILED'}"),
           row(f"issued  : {pkg['issued_at']}"),
           row(f"nonce   : {pkg['nonce']}   source: {s['source']}"), line,
           row(f"MAGNET  {xyz('MAGNET')}"), row(f"ACCEL   {xyz('ACCEL')}"), row(f"GYRO    {xyz('GYRO')}"),
           row(f"GRAVITY {xyz('GRAVITY')}"),
           row(f"ATOMIC  TAI-UTC={s['ATOMIC']['tai_minus_utc_s']}s  t={s['ATOMIC']['t_ns']}ns"), line,
           row("SIG-72 (HMAC-SHA512, first 72 hex):"), row(pkg["sig72"][:36]), row(pkg["sig72"][36:]), line]
    return "\n".join(out)
