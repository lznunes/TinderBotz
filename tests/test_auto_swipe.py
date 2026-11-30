import runpy
import unittest
from unittest.mock import patch


class CancellationTests(unittest.TestCase):
    def run_script(self):
        with patch("sys.argv", ["auto_swipe.py"]):
            runpy.run_path("auto_swipe.py", run_name="__main__")

    def test_cancel_before_login_closes_browser_without_likes(self):
        with patch("tinderbotz.session.Session") as factory:
            session = factory.return_value
            session.login_manually.side_effect = KeyboardInterrupt
            self.run_script()
            session.close.assert_called_once()
            session.login_using_google.assert_not_called()
            session.like.assert_not_called()

    def test_declining_likes_after_manual_login_closes_browser(self):
        with patch("tinderbotz.session.Session") as factory, patch("builtins.input", return_value="n"):
            self.run_script()
            factory.return_value.login_manually.assert_called_once()
            factory.return_value.like.assert_not_called()
            factory.return_value.close.assert_called_once()

    def test_confirming_likes_after_manual_login(self):
        with patch("tinderbotz.session.Session") as factory, patch("builtins.input", return_value="s"):
            self.run_script()
            factory.return_value.like.assert_called_once_with(amount=3000, ratio="100%", sleep=0.5)
            factory.return_value.close.assert_called_once()
