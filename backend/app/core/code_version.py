"""Which commit the running code comes from, saved in every engine run.

CODE_VERSION wins when set. Otherwise docker compose mounts the repository's .git folder read-only and
REPO_GIT_DIR points to it: the commit is read from its files, without git installed in the image.
A folder that cannot be read gives "dev", as on a PC without the mount.
"""

from pathlib import Path

UNKNOWN = "dev"
SHORT_LENGTH = 12


def code_version(configured: str, git_dir: str) -> str:
    """The configured version, else the commit of the mounted .git folder, else "dev".

    Args:
        configured: CODE_VERSION, "dev" when not set.
        git_dir: Path of a .git folder, empty when not mounted.

    Returns:
        E.g. "3f7e903a1b2c" (first 12 characters of the commit).
    """
    if configured != UNKNOWN or not git_dir:
        return configured
    try:
        commit = _commit(Path(git_dir))
    except OSError:
        return UNKNOWN
    return commit[:SHORT_LENGTH] if commit else UNKNOWN


def _commit(git_dir: Path) -> str:
    """HEAD is either a commit or "ref: refs/heads/main"; the ref is a loose file or a line of packed-refs."""
    head = (git_dir / "HEAD").read_text().strip()
    if not head.startswith("ref: "):
        return head
    ref = head.removeprefix("ref: ")
    loose = git_dir / ref
    if loose.is_file():
        return loose.read_text().strip()
    packed = git_dir / "packed-refs"
    if not packed.is_file():
        return ""
    for line in packed.read_text().splitlines():
        commit, _, name = line.partition(" ")
        if name == ref:
            return commit
    return ""
