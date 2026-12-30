#!/usr/bin/env bash
# Host firewall (ufw) for the handshake server. Prints the commands by default; --apply runs them.
#   ADMIN_IP=203.0.113.7 bash firewall.sh            # show what would be done
#   ADMIN_IP=203.0.113.7 bash firewall.sh --apply    # do it (run it from a second terminal that stays logged in)
# Also set the same rules in a Vultr firewall group (a network-level layer): 22 from your IP only, 443 from anywhere, 80 only if the proxy needs it for certificates.
set -euo pipefail
APPLY=0; [ "${1:-}" = "--apply" ] && APPLY=1
ADMIN_IP="${ADMIN_IP:-}"
if ! printf '%s' "$ADMIN_IP" | grep -Eq '^([0-9]{1,3}\.){3}[0-9]{1,3}(/[0-9]{1,2})?$'; then
  echo "firewall.sh: set ADMIN_IP to your own IPv4 address (a locked-out SSH is the usual way to break a server)" >&2; exit 2
fi
IP="${ADMIN_IP%%/*}"; BITS="32"; case "$ADMIN_IP" in */*) BITS="${ADMIN_IP##*/}";; esac
IFS=. read -r o1 o2 o3 o4 <<<"$IP"
for o in "$o1" "$o2" "$o3" "$o4"; do
  if [ "$o" -gt 255 ]; then echo "firewall.sh: ADMIN_IP has an octet above 255" >&2; exit 2; fi
done
if [ "$IP" = "0.0.0.0" ] || [ "$BITS" -lt 16 ]; then
  echo "firewall.sh: ADMIN_IP must be YOUR address or a small range (at least /16), not the whole internet" >&2; exit 2
fi
CMDS=(
  "ufw default deny incoming"
  "ufw default allow outgoing"
  "ufw allow from ${ADMIN_IP} to any port 22 proto tcp"
  "ufw allow 443/tcp"
  "ufw allow 80/tcp"
  "ufw --force enable"
)
for c in "${CMDS[@]}"; do
  if [ "$APPLY" = 1 ]; then echo "+ $c"; $c; else echo "$c"; fi
done
[ "$APPLY" = 1 ] || echo "(dry run: nothing was changed; 80/tcp is needed only for certificate issuance and the http->https redirect)"
