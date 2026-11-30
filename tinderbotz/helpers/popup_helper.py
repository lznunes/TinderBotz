"""Dismiss visible site dialogs using explicit close or decline labels."""
import time

from selenium.common.exceptions import (
    ElementClickInterceptedException, StaleElementReferenceException,
)
from selenium.webdriver.common.by import By

from tinderbotz.helpers.xpaths import modal_manager


class PopupHelper:
    DISMISS_LABELS = {
        'close', 'dismiss', 'no thanks', 'not now', 'maybe later',
        'remind me later', 'back to tinder', 'keep swiping', 'continue swiping',
        'fechar', 'dispensar', 'não, obrigado', 'não, obrigada', 'não obrigado',
        'não obrigada', 'agora não', 'talvez mais tarde', 'lembrar mais tarde',
        'voltar ao tinder', 'continuar deslizando',
    }

    def __init__(self, browser, on_match=None):
        self.browser = browser
        self.on_match = on_match

    def dismiss(self, max_popups=5):
        """Return True when clear; False if manual intervention is needed."""
        for attempt in range(max_popups + 1):
            try:
                dialogs = self.browser.find_elements(
                    By.CSS_SELECTOR, '[role="dialog"], [aria-modal="true"]'
                )
                dialogs = [dialog for dialog in dialogs if dialog.is_displayed()]
                if not dialogs:
                    # Older Tinder layouts use a separate portal without role=dialog.
                    dialogs = [root for root in self.browser.find_elements(By.XPATH, modal_manager)
                               if root.is_displayed() and root.find_elements(By.TAG_NAME, 'button')]
                if not dialogs:
                    return True
                if attempt == max_popups:
                    return False
                # Nested dialogs: handle the topmost/last visible one first.
                dialog = dialogs[-1]
                for button in dialog.find_elements(By.CSS_SELECTOR, 'button, [role="button"]'):
                    if not button.is_displayed() or not button.is_enabled():
                        continue
                    labels = [button.text, button.get_attribute('aria-label'),
                              button.get_attribute('title')]
                    labels = {' '.join(label.lower().split()) for label in labels if label}
                    if labels & self.DISMISS_LABELS:
                        button.click()
                        if labels & {'back to tinder', 'keep swiping', 'continue swiping',
                                     'voltar ao tinder', 'continuar deslizando'} and self.on_match:
                            self.on_match()
                        time.sleep(0.3)
                        break
                else:
                    return False
            except (StaleElementReferenceException, ElementClickInterceptedException):
                time.sleep(0.3)
        return False
