"""Exercise the tester with synthetic joystick states, no window or hardware."""

import unittest
from unittest.mock import Mock, patch

from controller_tester import BUTTON_NAMES, ControllerTester


class Value:
    """A headless stand-in for a Tk StringVar."""

    def __init__(self, value=""):
        self.value = value

    def get(self):
        return self.value

    def set(self, value):
        self.value = value


def reading():
    return {
        "name": "Gamepad", "buttons": [True] * len(BUTTON_NAMES),
        "x": 123, "y": 456, "z": 0, "r": 0, "u": 0, "v": 0, "pov": 9000,
    }, None


class ControllerTests(unittest.TestCase):
    def setUp(self):
        # Skip Tk initialization and substitute only the widgets used by polling.
        self.ui = object.__new__(ControllerTester)
        self.ui.selected_device = Value("Gamepad [0]")
        self.ui.device_ids = {"Gamepad [0]": 0}
        self.ui.device_menu = Mock()
        self.ui.status = Value()
        self.ui.axis_text = Value()
        self.ui.pov_text = Value()
        self.ui.button_labels = [Mock() for _ in BUTTON_NAMES]
        self.ui.after = Mock()

    def assert_cleared(self):
        self.assertEqual(self.ui.axis_text.get(), "Axes: waiting for data")
        self.assertEqual(self.ui.pov_text.get(), "D-Pad: centered")
        for button in self.ui.button_labels:
            button.configure.assert_called_with(bg="#505866")

    @patch("controller_tester.read_device")
    def test_disconnect_and_reconnect(self, read):
        read.side_effect = [reading(), (None, "Disconnected"), reading()]
        self.ui.poll()
        read.assert_called_once_with(0)
        self.assertIn("X=123", self.ui.axis_text.get())
        self.assertEqual(self.ui.pov_text.get(), "D-Pad: Right")
        self.ui.poll()
        self.assertEqual(self.ui.status.get(), "Disconnected")
        self.assert_cleared()
        self.ui.poll()
        self.assertIn("X=123", self.ui.axis_text.get())
        self.ui.button_labels[0].configure.assert_called_with(bg="#1fb974")
        self.assertEqual(self.ui.after.call_count, 3)

    @patch("controller_tester.read_device")
    def test_stale_selection_does_not_stop_polling(self, read):
        self.ui.device_ids = {}
        self.ui.poll()
        self.assert_cleared()
        read.assert_not_called()
        self.ui.after.assert_called_once_with(250, self.ui.poll)

    @patch("controller_tester.list_devices", return_value=[])
    @patch("controller_tester.read_device", return_value=reading())
    def test_refresh_with_no_devices(self, read, devices):
        self.ui.poll()
        self.ui.refresh_devices()
        self.assertEqual(self.ui.selected_device.get(), "")
        self.assert_cleared()
        self.ui.poll()
        read.assert_called_once_with(0)
        self.ui.after.assert_called_with(250, self.ui.poll)

    @patch("controller_tester.list_devices", return_value=[(1, "Pad"), (0, "Pad")])
    @patch("controller_tester.read_device", return_value=reading())
    def test_refresh_preserves_slot_after_label_change(self, read, devices):
        self.ui.refresh_devices()
        self.assertEqual(self.ui.selected_device.get(), "Pad [0]")
        self.ui.poll()
        read.assert_called_once_with(0)

    @patch("controller_tester.list_devices", return_value=[(2, "Other")])
    @patch("controller_tester.read_device", return_value=reading())
    def test_switch_to_remaining_device_clears_previous_input(self, read, devices):
        self.ui.poll()
        self.ui.refresh_devices()
        self.assertEqual(self.ui.selected_device.get(), "Other [2]")
        self.assert_cleared()
        self.ui.poll()
        read.assert_called_with(2)


if __name__ == "__main__":
    unittest.main()
