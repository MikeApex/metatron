"""
tests/support/netguard/sitecustomize.py — the test-suite network guard, for CHILD processes.

tests/conftest.py refuses network connections inside the pytest process, but about twenty
suites start a child Python (`subprocess.run([sys.executable, ...])`), and an in-process
guard cannot see into it. Blanking the model credentials covers most of that — but not
Application Default Credentials: with GOOGLE_APPLICATION_CREDENTIALS blank, google.auth
falls back to the gcloud ADC file, which exists on the development Mac. So the conftest
also points CLOUDSDK_CONFIG at an empty directory, and puts this directory on PYTHONPATH,
which makes every child Python import this file at startup (`site` imports
`sitecustomize` from the path) and install the same refusal.

Python 3.9-compatible on purpose: some suites start the system python3, not the venv's.
Installing it never raises — a guard that breaks interpreter startup would fail every child for the
wrong reason. Off when METATRON_ALLOW_NETWORK=1, like the conftest guard.
"""
import os

if os.environ.get("METATRON_ALLOW_NETWORK") != "1":
    try:
        import ipaddress
        import socket

        _real_connect = socket.socket.connect
        _real_connect_ex = socket.socket.connect_ex
        _real_create_connection = socket.create_connection

        def _refusal(address):
            if not isinstance(address, tuple) or len(address) < 2:
                return None
            host, port = address[0], address[1]
            try:
                loopback = ipaddress.ip_address(host).is_loopback
            except ValueError:
                loopback = host == "localhost"
            if not loopback:
                return "non-loopback %s:%s" % (host, port)
            if port == 11434:
                return "Ollama %s:%s" % (host, port)
            return None

        def _refuse(why):
            # Recorded where the parent can count it: tests/conftest.py reports it in the
            # terminal summary alongside its own refusals.
            log = os.environ.get("METATRON_NETGUARD_LOG")
            if log:
                try:
                    with open(log, "a") as f:
                        f.write(why + "\n")
                except OSError:
                    pass
            raise ConnectionRefusedError(
                "test-suite network guard (child process) refused %s "
                "(tests/support/netguard/sitecustomize.py)" % why)

        def _connect(self, address):
            why = _refusal(address)
            if why:
                _refuse(why)
            return _real_connect(self, address)

        def _connect_ex(self, address):
            why = _refusal(address)
            if why:
                _refuse(why)
            return _real_connect_ex(self, address)

        def _create_connection(address, *args, **kwargs):
            why = _refusal(address)
            if why:
                _refuse(why)
            return _real_create_connection(address, *args, **kwargs)

        socket.socket.connect = _connect
        socket.socket.connect_ex = _connect_ex
        socket.create_connection = _create_connection
    except Exception:  # noqa: BLE001
        pass
