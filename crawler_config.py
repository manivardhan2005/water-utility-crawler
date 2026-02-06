# Crawler Configuration

# User Agent to be polite and identify ourselves
USER_AGENT = 'WaterUtilityResearchBot/1.0 (+http://yourwebsite.com/contact)'

# General Settings
ROBOTSTXT_OBEY = True
CONCURRENT_REQUESTS = 16
DEPTH_LIMIT = 12 # User requested 10-15 levels

# Domain Specific Settings
# Loudoun Water strictly requests a 10s delay
LOUDOUN_DELAY = 10.0

# Standard Delay for others
STANDARD_DELAY = 1.0

# Target Domains
TARGETS = {
    "dc_water": {
        "url": "https://dcwater.com",
        "type": "scrapy",
        "allowed_domains": ["dcwater.com"]
    },
    "wssc_water": {
        "url": "https://wsscwater.com",
        "type": "scrapy",
        "allowed_domains": ["wsscwater.com"]
    },
    "loudoun_water": {
        "url": "https://loudounwater.org",
        "type": "scrapy",
        "allowed_domains": ["loudounwater.org"],
        "download_delay": 10.0
    },
    "nwc_saudi": {
        "url": "https://nwc.com.sa/En/Pages/default.aspx",  # Target English version
        "type": "scrapy",
        "allowed_domains": ["nwc.com.sa"]
    },
    "prince_william_water": {
        "url": "https://princewilliamwater.org",
        "type": "playwright", # Requires browser simulation
        "allowed_domains": ["princewilliamwater.org"]
    }
}
