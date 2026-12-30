import importlib.util
import os
import pathlib
import re
import shutil
import subprocess
import sys
import threading
import pytest

NS = pathlib.Path(__file__).resolve().parents[1]
V = NS / "deploy/vultr"
ROOT = NS.parent
UNIT = (V / "handshake.service").read_text()
CADDY = (V / "Caddyfile").read_text()
NGINX = (V / "nginx-handshake.conf").read_text()
ENVEX = (V / "handshake.env.example").read_text()


def unit_values(name):
    return [l.split("=", 1)[1] for l in UNIT.splitlines() if l.startswith(name + "=")]


def test_unit_is_hardened_and_loopback_only():
    for k, v in (("DynamicUser", "yes"), ("NoNewPrivileges", "yes"), ("ProtectSystem", "strict"), ("ProtectHome", "yes"), ("PrivateTmp", "yes"), ("PrivateDevices", "yes"), ("LockPersonality", "yes"),
                 ("RestrictNamespaces", "yes"), ("RestrictSUIDSGID", "yes"), ("ProtectKernelTunables", "yes"), ("ProtectKernelModules", "yes"), ("IPAddressDeny", "any"), ("IPAddressAllow", "localhost"), ("UMask", "0077")):
        assert unit_values(k) == [v], k
    assert unit_values("CapabilityBoundingSet") == [""] and unit_values("User") == [] and "User=root" not in UNIT
    ex = unit_values("ExecStart")[0]
    assert "--host 127.0.0.1" in ex and "--port 8100" in ex and ex.startswith("/opt/handshake/venv/bin/python ")
    assert unit_values("RestrictAddressFamilies") == ["AF_INET AF_INET6 AF_UNIX"]
    assert any("MemoryMax" in l for l in UNIT.splitlines()) and unit_values("StateDirectoryMode") == ["0700"]


def test_the_secret_is_only_referenced_never_written_in_the_unit_or_the_example():
    assert unit_values("EnvironmentFile") == ["/etc/handshake/handshake.env"]
    assert not re.search(r"HANDSHAKE_HMAC_KEY\s*=", UNIT)
    assert not re.search(r"(sk-|AIza|ghp_|BEGIN)", UNIT + CADDY + NGINX + ENVEX)
    val = [l for l in ENVEX.splitlines() if l.startswith("HANDSHAKE_HMAC_KEY=")][0].split("=", 1)[1]
    assert val.startswith("<") and val.endswith(">") and "0600" in ENVEX and "NEVER commit" in ENVEX
    assert unit_values("LoadCredential") == ["dept_tags.json:/etc/handshake/dept_tags.json"] and unit_values("Environment").count("HANDSHAKE_DEPT_TAGS=%d/dept_tags.json") == 1


def test_ports_and_defaults_agree_with_the_receiver():
    src = (ROOT / "python_vm_api/handshake_server.py").read_text() if (ROOT / "python_vm_api/handshake_server.py").exists() else None
    for text in (CADDY, NGINX, UNIT):
        assert "8100" in text
    if src:
        assert 'default=8100' in src and 'default="127.0.0.1"' in src and 'HANDSHAKE_NONCE_DB' in src and "HANDSHAKE_DEPT_TAGS" in src
        assert "/var/lib/handshake/nonce_store.sqlite3" in UNIT


def test_caddyfile_passes_only_post_handshake_with_a_small_body():
    assert "method POST" in CADDY and "path /handshake" in CADDY and "max_size 16KB" in CADDY and "reverse_proxy 127.0.0.1:8100" in CADDY
    assert 'respond "not found" 404' in CADDY and "-Server" in CADDY and "Strict-Transport-Security" in CADDY and "no-store" in CADDY
    assert "level ERROR" in CADDY and "output file" not in CADDY and "format" not in CADDY.split("log {")[1]            # no access log
    assert CADDY.count("reverse_proxy") == 1


def test_nginx_template_limits_size_rate_methods_and_hides_details():
    for needed in ("client_max_body_size 16k", "limit_req_zone", "limit_req  zone=handshake_req", "limit_conn handshake_conn", "limit_except POST { deny all; }", "proxy_pass http://127.0.0.1:8100",
                   "server_tokens off", "access_log off", 'proxy_set_header X-Forwarded-For ""', "location = /handshake", "return 404", "client_body_timeout 10s", "ssl_protocols TLSv1.2 TLSv1.3"):
        assert needed in NGINX, needed
    assert "TLSv1 " not in NGINX and "TLSv1.1" not in NGINX and "proxy_pass http://0.0.0.0" not in NGINX and "$http_x_forwarded_for" not in NGINX


def run_fw(ip):
    env = {"PATH": os.environ["PATH"]}
    if ip is not None:
        env["ADMIN_IP"] = ip
    return subprocess.run(["bash", str(V / "firewall.sh")], capture_output=True, text=True, env=env)


def test_firewall_script_is_a_dry_run_and_refuses_wide_or_bad_addresses():
    assert subprocess.run(["bash", "-n", str(V / "firewall.sh")]).returncode == 0
    r = run_fw("203.0.113.7")
    assert r.returncode == 0 and "ufw allow from 203.0.113.7 to any port 22 proto tcp" in r.stdout and "dry run" in r.stdout and "ufw default deny incoming" in r.stdout
    assert "+ " not in r.stdout                                                          # nothing was executed
    assert run_fw("203.0.113.0/24").returncode == 0
    for bad in (None, "", "any", "0.0.0.0", "0.0.0.0/0", "10.0.0.1/8", "203.0.113.7/15", "999.1.1.1", "1.2.3.4;rm -rf /", "1.2.3.4 && id", "$(id)", "::1", "1.2.3"):
        r = run_fw(bad)
        assert r.returncode == 2 and "ufw allow" not in r.stdout, bad


# ---- the real tools, where installed -------------------------------------------------------------------------------------
def test_nginx_accepts_the_template(tmp_path):
    if shutil.which("nginx") is None or shutil.which("openssl") is None:
        pytest.skip("nginx or openssl not installed")
    ssl = tmp_path / "ssl"
    ssl.mkdir()
    subprocess.run(["openssl", "req", "-x509", "-newkey", "rsa:2048", "-nodes", "-keyout", str(ssl / "privkey.pem"), "-out", str(ssl / "fullchain.pem"), "-days", "1", "-subj", "/CN=cure-api.com"], check=True, capture_output=True)
    (tmp_path / "h.conf").write_text(NGINX.replace("/etc/ssl/handshake", str(ssl)).replace("/var/log/nginx/handshake_error.log", str(tmp_path / "handshake_error.log"))
                                      .replace("listen 80;", "listen 18080;").replace("listen 443 ssl http2;", "listen 18443 ssl http2;"))        # a non-root runner can open neither /var/log/nginx nor ports 80/443
    (tmp_path / "nginx.conf").write_text("pid %s/p.pid;\nerror_log %s/e.log;\nevents {}\nhttp { access_log off; include %s/h.conf; }\n" % (tmp_path, tmp_path, tmp_path))
    r = subprocess.run(["nginx", "-t", "-c", str(tmp_path / "nginx.conf")], capture_output=True, text=True)
    assert r.returncode == 0, r.stderr


def test_caddy_accepts_the_caddyfile():
    if shutil.which("caddy") is None:
        pytest.skip("caddy not installed")
    r = subprocess.run(["caddy", "validate", "--config", str(V / "Caddyfile"), "--adapter", "caddyfile"], capture_output=True, text=True)
    assert r.returncode == 0 and "Valid configuration" in r.stderr + r.stdout


def test_systemd_accepts_the_unit(tmp_path):
    if shutil.which("systemd-analyze") is None:
        pytest.skip("systemd-analyze not installed")
    for d in ("venv/bin", "app"):
        (tmp_path / d).mkdir(parents=True)
    for f in ("venv/bin/python", "app/server.py", "env", "tags.json"):
        (tmp_path / f).write_text("")
    os.chmod(tmp_path / "venv/bin/python", 0o755)
    t = (UNIT.replace("/opt/handshake/venv/bin/python /opt/handshake/python_vm_api/handshake_server.py", "%s/venv/bin/python %s/app/server.py" % (tmp_path, tmp_path))
         .replace("/etc/handshake/handshake.env", str(tmp_path / "env")).replace("/etc/handshake/dept_tags.json", str(tmp_path / "tags.json")).replace("WorkingDirectory=/opt/handshake", "WorkingDirectory=%s" % tmp_path))
    t = "\n".join(l for l in t.splitlines() if not l.startswith("Documentation="))
    (tmp_path / "handshake.service").write_text(t)
    r = subprocess.run(["systemd-analyze", "verify", str(tmp_path / "handshake.service")], capture_output=True, text=True)
    ours = [l for l in r.stderr.splitlines() if "handshake" in l or str(tmp_path) in l]               # other system units on the machine may print their own warnings
    assert r.returncode == 0 and ours == [], r.stderr


# ---- the smoke request ---------------------------------------------------------------------------------------------------------
smoke = None
if (V / "smoke_request.py").exists():
    sp = importlib.util.spec_from_file_location("smoke", V / "smoke_request.py")
    smoke = importlib.util.module_from_spec(sp)
    sp.loader.exec_module(smoke)
needs_chartui = pytest.mark.skipif(not (ROOT / "python_vm_api/handshake_server.py").exists(), reason="needs the ChartUI back end next to nurse_station/")


@pytest.mark.parametrize("url", ["http://cure-api.com/handshake", "https://evil.com/handshake", "https://cure-api.com.evil.com/handshake", "https://cure-api.com:8443/handshake", "https://u:p@cure-api.com/handshake",
                                 "https://cure-api.com/other", "https://cure-api.com/handshake?x=1", "http://10.0.0.1:8100/handshake", "ftp://cure-api.com/handshake"])
def test_smoke_refuses_other_hosts_and_shapes(url):
    with pytest.raises(ValueError):
        smoke.check_url(url)
    assert smoke.check_url("https://cure-api.com/handshake") and smoke.check_url("http://127.0.0.1:8100/handshake")


@needs_chartui
def test_smoke_request_against_a_local_receiver(tmp_path, capsys, monkeypatch):
    sys.path.insert(0, str(ROOT))
    from python_vm_api import handshake_server as hs, nonce_store as ns
    key = "s" * 40
    srv = hs.HandshakeServer(("127.0.0.1", 0), key.encode(), ns.SqliteNonceStore(tmp_path / "n.sqlite3", 400), None, hs.RateLimiter(per_client=(100, 100.0), global_=(100, 100.0)), on_status=lambda c: None)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    try:
        monkeypatch.setenv("HANDSHAKE_HMAC_KEY", key)
        url = "http://127.0.0.1:%d/handshake" % srv.server_address[1]
        assert smoke.main(["--url", url]) == 0
        assert smoke.main(["--url", url]) == 0                                              # a fresh nonce each run: never a replay
        out = capsys.readouterr()
        assert out.out.count("[smoke] status=200 accepted=True reasons=-") == 2 and key not in out.out + out.err
        monkeypatch.setenv("HANDSHAKE_HMAC_KEY", "w" * 40)                                  # the wrong key
        assert smoke.main(["--url", url]) == 1 and "status=401" in capsys.readouterr().out
        monkeypatch.setenv("HANDSHAKE_HMAC_KEY", "short")
        assert smoke.main(["--url", url]) == 2
    finally:
        srv.shutdown()
        srv.server_close()


def test_smoke_never_prints_the_key_or_exception_text(capsys, monkeypatch):
    monkeypatch.setenv("HANDSHAKE_HMAC_KEY", "k" * 40)
    sys.path.insert(0, str(ROOT))
    if not (ROOT / "python_vm_api/cure_bridge.py").exists():
        pytest.skip("needs the ChartUI back end")

    def boom(req, timeout=0):
        raise RuntimeError("echo " + "k" * 40)
    assert smoke.main(["--url", "http://127.0.0.1:1/handshake"], opener=boom) == 3
    out = capsys.readouterr()
    assert "k" * 40 not in out.out + out.err and "RuntimeError" in out.err
