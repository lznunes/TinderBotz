import threading
import unittest
from unittest.mock import Mock, patch

from selenium.common.exceptions import TimeoutException
from tinderbotz.helpers.geomatch_helper import GeomatchHelper
from tinderbotz.helpers.xpaths import NO_PROFILES, PROFILE_CARD, PROFILE_SLIDER, ACTIVE_PROFILE_CARD, PROFILE_PHOTOS
from tinderbotz.session import Session


class NoProfilesTests(unittest.TestCase):
    def helper(self):
        browser = Mock(current_url='https://tinder.com/app/recs')
        return GeomatchHelper(browser)

    def test_visible_text_only(self):
        helper = self.helper()
        element = Mock()
        helper.browser.find_elements.return_value = [element]
        for visible in (True, False):
            element.is_displayed.return_value = visible
            self.assertEqual(helper.no_profiles_available(), visible)
        self.assertIn('We are unable to find any potential matches right now', NO_PROFILES)
        helper.browser.find_elements.return_value = []
        self.assertFalse(helper.no_profiles_available())

    def test_repeated_wait_then_resume(self):
        helper = self.helper()
        helper.no_profiles_available = Mock(side_effect=[True, True, True, False, False])
        helper._profile_signature = Mock(return_value=('Ana', ('photo',)))
        events = []
        helper.browser.refresh.side_effect = lambda: events.append('refresh')
        with patch('tinderbotz.helpers.geomatch_helper.time.sleep',
                   side_effect=lambda seconds: events.append(seconds)), patch('builtins.print') as log:
            helper.wait_for_profiles()
        self.assertEqual(events, [300, 'refresh', 300, 'refresh'])
        self.assertEqual(log.call_count, 2)
        log.assert_called_with('NO_PROFILES_AVAILABLE')

    def test_actions_require_profile_and_confirm_transition(self):
        for action in ('like', 'dislike', 'superlike'):
            with self.subTest(action=action):
                helper = self.helper()
                helper.wait_for_profiles = Mock()
                helper.no_profiles_available = Mock(return_value=False)
                helper._profile_signature = Mock(return_value=None)
                with patch('tinderbotz.helpers.geomatch_helper.ActionChains') as chains:
                    self.assertFalse(getattr(helper, action)())
                    chains.assert_not_called()

    def test_no_swipe_while_waiting(self):
        helper = self.helper()
        helper.no_profiles_available = Mock(return_value=True)
        with patch('tinderbotz.helpers.geomatch_helper.time.sleep', side_effect=KeyboardInterrupt), patch(
                'tinderbotz.helpers.geomatch_helper.ActionChains') as chains:
            with self.assertRaises(KeyboardInterrupt):
                helper.like()
            chains.assert_not_called()
            helper.browser.refresh.assert_not_called()

    def test_all_actions_confirm_profile_transition(self):
        for action in ('like', 'dislike', 'superlike'):
            with self.subTest(action=action):
                helper = self.helper()
                helper.wait_for_profiles = Mock()
                helper.no_profiles_available = Mock(return_value=False)
                helper._profile_signature = Mock(side_effect=['Ana', 'Bia'])
                card = Mock()
                card.get_attribute.return_value = None
                card.get_dom_attribute.return_value = None
                helper.browser.find_elements.return_value = [card]
                with patch('tinderbotz.helpers.geomatch_helper.ActionChains'):
                    self.assertTrue(getattr(helper, action)())

    def test_message_during_swipe_is_not_success(self):
        helper = self.helper()
        helper.wait_for_profiles = Mock()
        helper._profile_signature = Mock(return_value=('Ana', ('photo',)))
        helper.no_profiles_available = Mock(side_effect=[False, True])
        with patch('tinderbotz.helpers.geomatch_helper.ActionChains') as chains:
            self.assertFalse(helper.like())
            chains.return_value.send_keys.return_value.perform.assert_called_once()

    def test_consecutive_likes_confirm_each_transition(self):
        helper = self.helper()
        helper.wait_for_profiles = Mock()
        helper.no_profiles_available = Mock(return_value=False)
        helper._profile_signature = Mock(side_effect=['Ana', 'Bia', 'Bia', 'Carla'])
        with patch('tinderbotz.helpers.geomatch_helper.ActionChains') as chains:
            self.assertTrue(helper.like())
            self.assertTrue(helper.like())
            self.assertEqual(chains.call_count, 2)

    def test_unconfirmed_action_can_retry_without_counting_attempt(self):
        helper = self.helper()
        helper.wait_for_profiles = Mock()
        helper.no_profiles_available = Mock(return_value=False)
        helper._profile_signature = Mock(return_value='Ana')
        with patch('tinderbotz.helpers.geomatch_helper.ActionChains') as chains, patch(
                'tinderbotz.helpers.geomatch_helper.WebDriverWait') as wait:
            wait.return_value.until.side_effect = TimeoutException
            self.assertFalse(helper.like())
            self.assertFalse(helper.like())
            self.assertEqual(chains.call_count, 2)

    def test_late_confirmation_counts_once_without_sending_again(self):
        helper = self.helper()
        helper.wait_for_profiles = Mock()
        helper.no_profiles_available = Mock(return_value=False)
        helper._profile_signature = Mock(side_effect=['Ana', 'Bia', 'Bia', 'Carla'])
        with patch('tinderbotz.helpers.geomatch_helper.ActionChains') as chains, patch(
                'tinderbotz.helpers.geomatch_helper.WebDriverWait') as wait:
            wait.return_value.until.side_effect = [TimeoutException, 'changed']
            self.assertFalse(helper.like())
            self.assertTrue(helper.like())
            self.assertEqual(chains.call_count, 1)
            self.assertTrue(helper.like())
            self.assertEqual(chains.call_count, 2)

    def test_slider_without_card_class_supports_consecutive_likes(self):
        helper = self.helper()
        helper.wait_for_profiles = Mock()
        slider = Mock()
        slider.text = ''
        slider.get_attribute.return_value = None
        slider.get_dom_attribute.return_value = None
        slider.is_displayed.return_value = True
        slider.find_elements.return_value = []
        slider.value_of_css_property.side_effect = ['url(ana.jpg)', 'url(bia.jpg)',
                                                   'url(bia.jpg)', 'url(carla.jpg)']
        def elements(by, xpath):
            return [slider] if xpath == PROFILE_SLIDER else []
        helper.browser.find_elements.side_effect = elements
        with patch('tinderbotz.helpers.geomatch_helper.ActionChains') as chains:
            self.assertTrue(helper.like())
            self.assertTrue(helper.like())
            self.assertEqual(chains.call_count, 2)
        slider.value_of_css_property.assert_called_with('background-image')

    def test_current_tinder_card_with_role_img_without_slider(self):
        helper = self.helper()
        helper.wait_for_profiles = Mock()
        card = Mock()
        card.text = 'Example profile 30'
        card.get_dom_attribute.return_value = None
        card.is_displayed.return_value = True
        card.get_attribute.return_value = None
        photo = Mock()
        photo.find_elements.return_value = []
        photo.value_of_css_property.side_effect = ['url(first.webp)', 'url(second.webp)']
        card.find_elements.side_effect = lambda by, xpath: [photo] if xpath == PROFILE_PHOTOS else []
        helper.browser.find_elements.side_effect = lambda by, xpath: [card] if xpath == ACTIVE_PROFILE_CARD else []
        with patch('tinderbotz.helpers.geomatch_helper.ActionChains') as chains:
            self.assertTrue(helper.like())
            self.assertEqual(chains.call_count, 1)

    def test_hidden_and_inert_cards_are_ignored(self):
        helper = self.helper()
        hidden, inert, active = Mock(), Mock(), Mock()
        for card in (hidden, inert, active):
            card.is_displayed.return_value = True
        hidden.get_attribute.side_effect = lambda attr: 'true' if attr == 'aria-hidden' else None
        inert.get_attribute.side_effect = lambda attr: 'true' if attr == 'inert' else None
        active.get_attribute.return_value = None
        active.get_dom_attribute.return_value = None
        inert.get_dom_attribute.return_value = ''
        helper.browser.find_elements.return_value = [hidden, inert, active]
        self.assertIs(helper._visible_profile(), active)

    def test_selenium_false_inert_property_does_not_hide_active_card(self):
        helper = self.helper()
        card = Mock()
        card.is_displayed.return_value = True
        card.get_attribute.side_effect = lambda name: 'false' if name == 'inert' else None
        card.get_dom_attribute.return_value = None
        helper.browser.find_elements.side_effect = lambda by, xpath: [card] if xpath == ACTIVE_PROFILE_CARD else []
        self.assertIs(helper._visible_profile(), card)
        card.get_dom_attribute.assert_called_once_with('inert')

    def test_counters_only_increment_on_success(self):
        for action in ('like', 'dislike', 'superlike'):
            session = Session.__new__(Session)
            session.browser = Mock()
            session.session_data = dict(like=100, dislike=12, superlike=2)
            original = session.session_data.copy()
            session._is_logged_in = Mock(return_value=True)
            session._handle_potential_popups = Mock()
            session._print_liked_stats = Mock()
            with patch('tinderbotz.session.GeomatchHelper') as factory, patch('tinderbotz.session.time.sleep'):
                helper = factory.return_value
                getattr(helper, action).side_effect = [False, True]
                helper.wait_for_profiles.side_effect = lambda: self.assertEqual(session.session_data, original)
                getattr(session, action)(amount=1)
            original[action] += 1
            self.assertEqual(session.session_data, original)

    def test_100_likes_remain_unchanged_during_recovery(self):
        session = Session.__new__(Session)
        session.browser = Mock(current_url='https://tinder.com/app/recs')
        session.session_data = dict(like=100, dislike=0, superlike=0)
        session._is_logged_in = Mock(return_value=True)
        session._handle_potential_popups = Mock()
        session._print_liked_stats = Mock()
        helper = GeomatchHelper(session.browser)
        helper.no_profiles_available = Mock(side_effect=[True, True, False, False, False, False])
        helper._profile_signature = Mock(side_effect=['Ana', 'Bia'])
        def sleep(seconds):
            if seconds == 300:
                self.assertEqual(session.session_data['like'], 100)
        with patch('tinderbotz.session.GeomatchHelper', return_value=helper), patch(
                'tinderbotz.helpers.geomatch_helper.ActionChains') as chains, patch(
                'tinderbotz.session.time.sleep', side_effect=sleep):
            session.like(amount=1, randomize_sleep=False)
        self.assertEqual(session.session_data['like'], 101)
        session.browser.refresh.assert_called_once()
        self.assertEqual(chains.call_count, 1)

    def test_concurrent_flow_rejected(self):
        session = Session.__new__(Session)
        session._swipe_lock = threading.Lock()
        with session._swipe_lock:
            for action in ('like', 'dislike', 'superlike'):
                with self.assertRaises(RuntimeError):
                    getattr(session, action)()
