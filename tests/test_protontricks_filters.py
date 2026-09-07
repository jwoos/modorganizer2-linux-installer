#!/usr/bin/env python3
"""Unit tests for protontricks output filtering in util.wine.protontricks."""

import sys
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "src" / "mo2-lint"))
sys.path.insert(0, str(REPO_ROOT / "src"))

from util.wine.protontricks import (  # noqa: E402
    ProtontricksOutput,
    error_from_line,
    error_from_output,
    has_ignored_warning_exit,
    is_noise_line,
)

HID_UDEV_LINE = (
    "00b8:err:hid:get_container_id_for_usb_udev_device Failed to get parent device"
)


class TestHidUdevNoise(unittest.TestCase):
    def test_hid_udev_line_is_noise(self):
        self.assertTrue(is_noise_line(HID_UDEV_LINE))

    def test_hid_udev_line_is_not_an_error(self):
        self.assertIsNone(error_from_line(HID_UDEV_LINE))

    def test_generic_err_hid_line_is_noise(self):
        line = "0024:err:hid:udev_bus_init UDEV monitor creation failed"
        self.assertTrue(is_noise_line(line))
        self.assertIsNone(error_from_line(line))

    def test_err_winebus_line_is_noise(self):
        line = "0024:err:winebus:enumerate_udev_devices Failed to enumerate"
        self.assertTrue(is_noise_line(line))
        self.assertIsNone(error_from_line(line))


class TestWineDiagnosticsExcluded(unittest.TestCase):
    def test_fixme_service_autostart_is_noise(self):
        line = (
            "003c:fixme:service:scmdatabase_autostart_services "
            'Auto-start service L"winebth" failed to start: 1359'
        )
        self.assertTrue(is_noise_line(line))
        self.assertIsNone(error_from_line(line))

    def test_err_import_dll_not_found_is_noise(self):
        line = (
            "00e0:err:module:import_dll Library libvkd3d-1.dll "
            '(which is needed by L"C:\\windows\\system32\\wined3d.dll") '
            "not found"
        )
        self.assertTrue(is_noise_line(line))
        self.assertIsNone(error_from_line(line))

    def test_err_loader_init_failed_is_noise(self):
        line = (
            '00e0:err:module:loader_init Importing dlls for L"Z:\\app.exe" '
            "failed, status c0000135"
        )
        self.assertTrue(is_noise_line(line))
        self.assertIsNone(error_from_line(line))

    def test_err_winediag_failed_is_noise(self):
        line = "00d0:err:winediag:gnutls_initialize failed to load libgnutls"
        self.assertTrue(is_noise_line(line))
        self.assertIsNone(error_from_line(line))

    def test_bare_err_prefix_is_noise(self):
        line = "err:winebus:enumerate_udev_devices Failed to enumerate"
        self.assertTrue(is_noise_line(line))
        self.assertIsNone(error_from_line(line))

    def test_uppercase_pid_is_noise(self):
        line = "00B8:err:hid:some_func Failed to do something"
        self.assertTrue(is_noise_line(line))
        self.assertIsNone(error_from_line(line))

    def test_bare_wine_loader_error_still_fatal(self):
        self.assertIsNotNone(
            error_from_line("wine: could not load kernel32.dll, status c0000135")
        )


class TestWarningOnlyExit(unittest.TestCase):
    def test_warning_plus_hid_noise_is_ignored_exit(self):
        output = ProtontricksOutput(["warning: WINE is missing", HID_UDEV_LINE])
        self.assertTrue(has_ignored_warning_exit(output))

    def test_error_from_output_skips_hid_noise(self):
        output = ProtontricksOutput(["warning: WINE is missing", HID_UDEV_LINE])
        self.assertIsNone(error_from_output(output))

    def test_real_error_exit_is_not_ignored(self):
        output = ProtontricksOutput(
            [
                "warning: WINE is missing",
                HID_UDEV_LINE,
                "protontricks (ERROR): Something broke",
            ]
        )
        self.assertFalse(has_ignored_warning_exit(output))
        self.assertIsNotNone(error_from_output(output))


class TestRealErrorsStillFatal(unittest.TestCase):
    def test_protontricks_error(self):
        self.assertIsNotNone(error_from_line("protontricks (ERROR): Something broke"))

    def test_traceback(self):
        self.assertIsNotNone(error_from_line("Traceback (most recent call last):"))

    def test_generic_failure(self):
        self.assertIsNotNone(
            error_from_line("winetricks failed to download the package")
        )

    def test_steam_app_not_found(self):
        self.assertIsNotNone(
            error_from_line("Steam app with the given app ID could not be found.")
        )


if __name__ == "__main__":
    unittest.main()
