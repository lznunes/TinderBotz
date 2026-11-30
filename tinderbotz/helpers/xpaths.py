content = '/html/body/div[1]' #'//div[starts-with(@id, "q-")]'

modal_manager = '/html/body/div[2]' #'//div[starts-with(@id, "q")]'

NO_PROFILES = '//*[contains(normalize-space(.), "We are unable to find any potential matches right now") and not(.//*[contains(normalize-space(.), "We are unable to find any potential matches right now")])]'
PROFILE_CARD = '//div[contains(concat(" ", normalize-space(@class), " "), " recCard ") or contains(concat(" ", normalize-space(@class), " "), " recsCardboard__card ")][.//*[@aria-label="Profile slider"]]'
PROFILE_SLIDER = '//*[@aria-label="Profile slider"]'

ACTIVE_PROFILE_CARD = '//*[@data-keyboard-gamepad="true" and not(@aria-hidden="true") and not(@inert)]'
PROFILE_PHOTOS = './/*[@aria-label="Profile slider" or (@role="img" and @style)]'
