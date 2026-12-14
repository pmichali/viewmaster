"""Quick and dirty script to create env variable script used for development."""

import os
import shlex
import socket
import sys

SECRETS_DIR = os.environ.get('SECRETS_DIR') or os.path.expanduser('~/workspace/secrets/viewmaster')
SECRETS = os.path.join(SECRETS_DIR, 'prod.env')
DEV_ENV = os.path.join(SECRETS_DIR, 'dev.env')
PYTHONPATH = os.path.join(os.path.dirname(os.path.realpath(__file__)), 'movie_library')


def main():
	"""Generate bash script that can be sourced for development."""
	if not os.path.exists(SECRETS):
		print(f"ERROR! Unable to find secrets at {SECRETS}\n\n")
		sys.exit(1)

	if len(sys.argv) != 2:
		print("ERROR! You must provide the externally visible IP of Postgres server\n\n")
		sys.exit(1)

	values = {}
	with open(SECRETS, 'r') as in_file:
		for line in in_file:
			line = line.strip()
			if line and not line.startswith('#'):
				key, _, value = line.partition('=')
				values[key] = value
	values.update({
		'DB_HOST': sys.argv[1],
		'DEBUG': '1',
		'ALLOWED_HOSTS': '127.0.0.1',
		'TEST_LOG_ROOT': '.',
		'HOSTNAME': socket.gethostname(),
		'PYTHONPATH': PYTHONPATH,
	})

	# Only the owner may read the file, as it holds secrets.
	handle = os.open(DEV_ENV, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
	with os.fdopen(handle, 'w') as out_file:
		os.fchmod(out_file.fileno(), 0o600)
		for key, value in values.items():
			out_file.write(f"export {key}={shlex.quote(value)}\n")
	print(f"Created {DEV_ENV}")


if __name__ == "__main__":
	main()
