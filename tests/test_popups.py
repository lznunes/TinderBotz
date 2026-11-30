import unittest
from unittest.mock import Mock, patch

from selenium.webdriver.common.by import By

from tinderbotz.helpers.popup_helper import PopupHelper
from tinderbotz.session import Session


class PopupTests(unittest.TestCase):
    def button(self, text='', aria=None):
        button = Mock()
        button.text = text
        button.get_attribute.side_effect = lambda name: aria if name == 'aria-label' else None
        return button

    def dialog(self, buttons):
        dialog = Mock()
        dialog.find_elements.return_value = buttons
        return dialog

    def test_no_popup_is_clear(self):
        browser = Mock()
        browser.find_elements.return_value = []
        self.assertTrue(PopupHelper(browser).dismiss())

    def test_closes_superlike_offer_without_buying(self):
        purchase = self.button('Get Super Likes')
        decline = self.button('No Thanks')
        browser = Mock()
        browser.find_elements.side_effect = [[self.dialog([purchase, decline])], [], []]
        with patch('tinderbotz.helpers.popup_helper.time.sleep'):
            self.assertTrue(PopupHelper(browser).dismiss())
        decline.click.assert_called_once()
        purchase.click.assert_not_called()

    def test_closes_by_portuguese_accessible_label(self):
        close = self.button(aria='Fechar')
        browser = Mock()
        browser.find_elements.side_effect = [[self.dialog([close])], [], []]
        with patch('tinderbotz.helpers.popup_helper.time.sleep'):
            self.assertTrue(PopupHelper(browser).dismiss())
        close.click.assert_called_once()

    def test_unknown_popup_requires_manual_intervention(self):
        purchase = self.button('Continue')
        browser = Mock()
        browser.find_elements.return_value = [self.dialog([purchase])]
        self.assertFalse(PopupHelper(browser).dismiss())
        purchase.click.assert_not_called()

    def test_persistent_popup_has_bounded_retries(self):
        close = self.button('Close')
        browser = Mock()
        browser.find_elements.return_value = [self.dialog([close])]
        with patch('tinderbotz.helpers.popup_helper.time.sleep'):
            self.assertFalse(PopupHelper(browser).dismiss(max_popups=2))
        self.assertEqual(close.click.call_count, 2)

    def test_unknown_popup_pauses_before_swiping(self):
        session = Session.__new__(Session)
        session.browser = Mock()
        session._is_logged_in = Mock(return_value=True)
        with patch('tinderbotz.session.GeomatchHelper') as geomatch, \
                patch('tinderbotz.session.PopupHelper') as popups, \
                patch('builtins.input', side_effect=KeyboardInterrupt):
            popups.return_value.dismiss.return_value = False
            with self.assertRaises(KeyboardInterrupt):
                session.like()
            geomatch.return_value.like.assert_not_called()
            geomatch.return_value.dislike.assert_not_called()
