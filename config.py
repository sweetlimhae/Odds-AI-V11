import os
ODDS_API_KEY = os.getenv('ODDS_API_KEY','')
MIN_START_MINUTES = int(os.getenv('MIN_START_MINUTES','0'))
MAX_START_MINUTES = int(os.getenv('MAX_START_MINUTES','1440'))
BEBET_URL = os.getenv('BEBET_URL','https://www.bmbets.com')
BEBET_ENABLED = os.getenv('BEBET_ENABLED','1') == '1'
AUTO_REFRESH_SECONDS = int(os.getenv('AUTO_REFRESH_SECONDS','60'))
