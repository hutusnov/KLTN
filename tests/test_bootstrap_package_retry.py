"""Exercise the actual shell function with fake commands; no packages installed."""
from pathlib import Path
import shutil
import subprocess
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]


class PackageRetryTests(unittest.TestCase):
    def run_shell(self, fail_count):
        source = (ROOT / 'infra/aws/bootstrap-lab.sh').read_text()
        function = source.split('install_snapshot_packages() {', 1)[1].split('\n}\ninstall_snapshot_packages', 1)[0]
        script = '''set -eu
snapshot_id=20261203T000000Z
calls=0
sleep() { :; }
timeout() {
  test "$1" = '--kill-after=10s'
  shift
  test "${1%s}" -le 600
  shift
  "$@"
}
apt-get() {
  calls=$((calls+1))
  test "$*" = 'install --snapshot 20261203T000000Z -y --no-install-recommends ca-certificates curl docker.io python3-venv'
  if (( calls <= FAIL_COUNT )); then return 100; fi
  return 0
}
install_snapshot_packages() {FUNCTION
}
status=0
install_snapshot_packages || status=$?
printf 'RESULT %s %s\\n' "$status" "$calls"
'''.replace('FAIL_COUNT', str(fail_count)).replace('FUNCTION', function)
        command = ['wsl.exe', '-d', 'Ubuntu-22.04', '--', 'bash', '-s'] if sys.platform == 'win32' else ['bash', '-s']
        if not shutil.which(command[0]):
            self.skipTest('Bash execution environment unavailable')
        result = subprocess.run(command, input=script.encode('utf-8'), capture_output=True, timeout=30)
        self.assertEqual(result.returncode, 0, result.stderr)
        return result.stdout.decode('utf-8')

    def test_first_success_has_no_retry(self):
        self.assertIn('RESULT 0 1', self.run_shell(0))

    def test_transient_failure_retries_same_snapshot(self):
        self.assertIn('RESULT 0 2', self.run_shell(1))

    def test_persistent_failure_stops_after_two_attempts(self):
        self.assertIn('RESULT 100 2', self.run_shell(5))
