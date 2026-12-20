"""Running the shell scripts in the tests, with stand-ins for kubectl and docker.

The stand-ins come first in PATH, so a script under test cannot reach the cluster or
Docker unless a test puts the real one in their place.
"""

import os
import subprocess
from pathlib import Path

ROOT = Path(__file__).parent.parent
SCRIPTS = ROOT / "scripts"

# A complete pg_dump, as check_backup sees it.
DUMP = """--
-- PostgreSQL database dump
--
CREATE TABLE public.viewmaster_movie (id integer);
--
-- PostgreSQL database dump complete
--
"""

REFUSE = """#!/usr/bin/env bash
echo "the test did not expect: $(basename "$0") $*" >&2
exit 99
"""


def write_exe(path, text):
    path.write_text(text)
    path.chmod(0o755)
    return path


class Bin:
    """A folder of stand-in commands, which record their arguments in the file calls."""

    def __init__(self, folder):
        self.dir = folder
        folder.mkdir()
        for name in ("kubectl", "docker"):
            write_exe(folder / name, REFUSE)

    def add(self, name, body):
        """A stand-in that records its call, then runs this code (in its folder)."""
        write_exe(
            self.dir / name,
            '#!/usr/bin/env bash\ncd "$(dirname "$0")"\n'
            f'printf "{name} %s\\n" "$*" >>calls\n{body}\n',
        )
        return self.dir / name

    def calls(self):
        calls = self.dir / "calls"
        return calls.read_text().splitlines() if calls.exists() else []

    def file(self, name, text=""):
        (self.dir / name).write_text(text)


def run(command, bin_, env=None, input=None, cwd=ROOT):
    """Run a script (path or list) with only these variables and the stand-ins."""
    full_env = {"PATH": f"{bin_.dir}:{os.environ['PATH']}", "HOME": str(bin_.dir)}
    full_env.update(env or {})
    args = (
        [str(command)]
        if isinstance(command, (str, Path))
        else [str(c) for c in command]
    )
    return subprocess.run(
        args,
        env=full_env,
        input=input,
        capture_output=True,
        text=True,
        cwd=cwd,
        timeout=60,
    )
