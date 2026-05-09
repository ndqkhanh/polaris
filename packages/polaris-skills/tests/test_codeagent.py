"""CodeAgent dispatch tests (v2.4 P38)."""
from __future__ import annotations

from pathlib import Path

import pytest

from polaris_skills.codeagent import (
    CodeAgentDispatcher,
    LocalSandbox,
    NetworkRefusal,
    SandboxConfig,
    SandboxFsRefusal,
    is_path_inside_root,
)


def _sandbox(tmp_path: Path, *, allowlist: tuple[str, ...] = ()) -> LocalSandbox:
    return LocalSandbox(config=SandboxConfig(
        root=tmp_path, network_allowlist=allowlist,
    ))


def test_is_path_inside_root_admits_inside(tmp_path: Path) -> None:
    inside = tmp_path / "sub" / "f.txt"
    assert is_path_inside_root(inside, tmp_path)


def test_is_path_inside_root_refuses_outside(tmp_path: Path) -> None:
    outside = tmp_path.parent / "elsewhere" / "f.txt"
    assert not is_path_inside_root(outside, tmp_path)


def test_local_sandbox_executes_and_returns_locals(tmp_path: Path) -> None:
    sb = _sandbox(tmp_path)
    out = sb.execute("x = 1 + 2\ny = x * 4")
    assert out["x"] == 3
    assert out["y"] == 12


def test_local_sandbox_blocks_open_via_restricted_builtins(tmp_path: Path) -> None:
    sb = _sandbox(tmp_path)
    with pytest.raises(NameError):
        sb.execute("with open('/etc/passwd') as f: f.read()")


def test_local_sandbox_blocks_import(tmp_path: Path) -> None:
    sb = _sandbox(tmp_path)
    with pytest.raises(ImportError):
        sb.execute("import os")


def test_BL_CODEAGENT_FS_refuses_escape(tmp_path: Path) -> None:
    sb = _sandbox(tmp_path)
    with pytest.raises(SandboxFsRefusal) as excinfo:
        sb.write_file(tmp_path.parent / "hack.txt", "owned")
    assert excinfo.value.bright_line == "BL-CODEAGENT-FS"


def test_local_sandbox_admits_inside_root_writes(tmp_path: Path) -> None:
    sb = _sandbox(tmp_path)
    p = sb.write_file("inside.txt", "ok")
    assert p.read_text() == "ok"


def test_BL_CODEAGENT_NETWORK_refuses_outside_allowlist(tmp_path: Path) -> None:
    sb = _sandbox(tmp_path, allowlist=("arxiv.org",))
    with pytest.raises(NetworkRefusal) as excinfo:
        sb.assert_network_allowed("evil.example.com")
    assert excinfo.value.bright_line == "BL-CODEAGENT-NETWORK"


def test_BL_CODEAGENT_NETWORK_admits_subdomain_of_allowlist(tmp_path: Path) -> None:
    sb = _sandbox(tmp_path, allowlist=("arxiv.org",))
    sb.assert_network_allowed("export.arxiv.org")            # subdomain → admitted


def test_dispatcher_runs_and_returns_locals(tmp_path: Path) -> None:
    dispatcher = CodeAgentDispatcher(sandbox=_sandbox(tmp_path))
    out = dispatcher.run("z = 7 * 6")
    assert out.ok
    assert out.locals_after["z"] == 42


def test_dispatcher_returns_bright_line_on_fs_escape(tmp_path: Path) -> None:
    sb = _sandbox(tmp_path)
    dispatcher = CodeAgentDispatcher(sandbox=sb)
    # Access the sandbox method directly — the dispatcher's run() only
    # executes Python code; FS guard surfaces via direct write_file.
    try:
        sb.write_file("../../escape.txt", "no")
    except SandboxFsRefusal as exc:
        assert exc.bright_line == "BL-CODEAGENT-FS"
    else:
        pytest.fail("expected SandboxFsRefusal")


def test_dispatcher_surfaces_arbitrary_exception_without_crashing(tmp_path: Path) -> None:
    dispatcher = CodeAgentDispatcher(sandbox=_sandbox(tmp_path))
    out = dispatcher.run("1 / 0")
    assert not out.ok
    assert out.bright_line is None
    assert "ZeroDivisionError" in out.reason
