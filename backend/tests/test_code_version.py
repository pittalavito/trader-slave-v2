"""The commit saved in engine runs: from CODE_VERSION, else from a mounted .git folder."""

from pathlib import Path

from app.core.code_version import code_version

COMMIT = "3f7e903a1b2c4d5e6f708192a3b4c5d6e7f80912"


def test_configured_version_wins(tmp_path: Path) -> None:
    assert code_version("abc123", str(tmp_path)) == "abc123"


def test_no_git_folder_gives_dev() -> None:
    assert code_version("dev", "") == "dev"
    assert code_version("dev", "/nowhere") == "dev"


def test_commit_from_a_loose_branch_ref(tmp_path: Path) -> None:
    (tmp_path / "refs" / "heads").mkdir(parents=True)
    (tmp_path / "HEAD").write_text("ref: refs/heads/main\n")
    (tmp_path / "refs" / "heads" / "main").write_text(COMMIT + "\n")
    assert code_version("dev", str(tmp_path)) == COMMIT[:12]


def test_commit_from_packed_refs_and_detached_head(tmp_path: Path) -> None:
    (tmp_path / "HEAD").write_text("ref: refs/heads/main\n")
    (tmp_path / "packed-refs").write_text(f"# pack-refs with: peeled\n{COMMIT} refs/heads/main\n")
    assert code_version("dev", str(tmp_path)) == COMMIT[:12]
    (tmp_path / "HEAD").write_text(COMMIT + "\n")
    assert code_version("dev", str(tmp_path)) == COMMIT[:12]
