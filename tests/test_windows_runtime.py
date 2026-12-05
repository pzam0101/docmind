import pytest

from app.core import windows_runtime


def test_windows_runtime_check_is_noop_on_other_platforms(monkeypatch):
    monkeypatch.setattr(windows_runtime.sys, "platform", "linux")
    monkeypatch.setattr(
        windows_runtime,
        "_installed_vc_runtime_version",
        lambda: pytest.fail("Windows runtime lookup should not run"),
    )

    windows_runtime.check_windows_vc_runtime()


def test_windows_runtime_check_rejects_outdated_runtime(monkeypatch):
    monkeypatch.setattr(windows_runtime.sys, "platform", "win32")
    monkeypatch.setattr(
        windows_runtime,
        "_installed_vc_runtime_version",
        lambda: (14, 29, 30139, 0),
    )

    with pytest.raises(RuntimeError, match="14.29.30139.0") as error:
        windows_runtime.check_windows_vc_runtime()

    assert windows_runtime.VC_RUNTIME_DOWNLOAD_URL in str(error.value)


def test_windows_runtime_check_accepts_supported_runtime(monkeypatch):
    monkeypatch.setattr(windows_runtime.sys, "platform", "win32")
    monkeypatch.setattr(
        windows_runtime,
        "_installed_vc_runtime_version",
        lambda: (14, 44, 35211, 0),
    )

    windows_runtime.check_windows_vc_runtime()
