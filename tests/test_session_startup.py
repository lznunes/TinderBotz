import os
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch, Mock

from tinderbotz.session import Session


class SessionStartupTests(unittest.TestCase):
    def test_missing_browser_does_not_register_cleanup_or_start_driver(self):
        with patch.dict(os.environ, {'CHROME_BINARY': ''}), \
                patch('tinderbotz.session.which', return_value=None), \
                patch('tinderbotz.session.webdriver.Chrome') as driver, \
                patch('tinderbotz.session.atexit.register') as register:
            with self.assertRaisesRegex(FileNotFoundError, 'CHROME_BINARY'):
                Session()
            driver.assert_not_called()
            register.assert_not_called()

    def test_driver_failure_does_not_register_cleanup(self):
        with patch('tinderbotz.session.webdriver.Chrome', side_effect=RuntimeError('startup failed')), \
                patch('tinderbotz.session.atexit.register') as register:
            with self.assertRaisesRegex(RuntimeError, 'startup failed'):
                Session(store_session=False, browser_executable_path=sys.executable)
            register.assert_not_called()

    def test_success_registers_cleanup_and_creates_nested_profile(self):
        with TemporaryDirectory() as directory, \
                patch('tinderbotz.session.webdriver.Chrome') as driver, \
                patch('tinderbotz.session.atexit.register') as register, \
                patch('tinderbotz.session.time.sleep'):
            profile = Path(directory) / 'nested' / 'profile'
            session = Session(user_data=str(profile), browser_executable_path=sys.executable)
            self.assertTrue((profile / 'First Run').is_file())
            self.assertEqual(driver.call_args.kwargs['options'].binary_location, sys.executable)
            register.assert_called_once()
            register.call_args.args[0]()
            driver.return_value.quit.assert_called_once()
            self.assertIsNone(session.browser)
            session.close()
            driver.return_value.quit.assert_called_once()

    def test_environment_browser_path(self):
        with patch.dict(os.environ, {'CHROME_BINARY': sys.executable}), \
                patch('tinderbotz.session.webdriver.Chrome') as driver, \
                patch('tinderbotz.session.atexit.register'), \
                patch('tinderbotz.session.time.sleep'):
            Session(store_session=False, headless=True)
            self.assertIn("--headless=new", driver.call_args.kwargs["options"].arguments)
            self.assertEqual(driver.call_args.kwargs['options'].binary_location, sys.executable)

    def test_manual_login_waits_for_success_without_closing_browser(self):
        session = Session.__new__(Session)
        session.browser = Mock()
        session._is_logged_in = Mock(side_effect=[False, True])
        with patch("builtins.input", return_value="") as prompt:
            session.login_manually()
        self.assertEqual(prompt.call_count, 2)
        session.browser.get.assert_called_once_with("https://tinder.com/?lang=en")
        session.browser.quit.assert_not_called()

    def test_headless_restores_session_without_prompt(self):
        session = Session.__new__(Session)
        session.headless = True
        session.browser = Mock()
        session.browser.current_url = 'https://tinder.com/app/recs'
        session.browser.find_elements.return_value = [Mock()]
        with patch('tinderbotz.session.WebDriverWait') as wait, patch('builtins.input') as prompt:
            wait.return_value.until.side_effect = lambda condition: condition(session.browser)
            session.login_manually(timeout=5)
            wait.assert_called_once_with(session.browser, 5)
            prompt.assert_not_called()
            session.browser.get.assert_called_once_with(session.HOME_URL)

    def test_headless_missing_login_exits_without_prompt(self):
        from selenium.common.exceptions import TimeoutException
        from tinderbotz.session import ManualInterventionRequired
        session = Session.__new__(Session)
        session.headless = True
        session.browser = Mock()
        with patch('tinderbotz.session.WebDriverWait') as wait, patch('builtins.input') as prompt:
            wait.return_value.until.side_effect = TimeoutException
            with self.assertRaisesRegex(ManualInterventionRequired, 'Login salvo nao reconhecido'):
                session.login_manually()
            prompt.assert_not_called()
