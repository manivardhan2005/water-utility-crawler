import scrapy
from scrapy.crawler import CrawlerProcess
from scrapy.spiders import CrawlSpider, Rule, SitemapSpider
from scrapy.linkextractors import LinkExtractor
from scrapy.http import HtmlResponse
import crawler_config
import os
import json
import logging

# Suppress overly verbose logs
logging.getLogger('scrapy').setLevel(logging.WARNING)
logging.getLogger('scrapy.core.scraper').setLevel(logging.CRITICAL)
logging.getLogger('scrapy.downloadermiddlewares.robotstxt').setLevel(logging.CRITICAL)
logging.getLogger('twisted').setLevel(logging.CRITICAL)
logging.getLogger('scrapy.core.engine').setLevel(logging.WARNING)

class WaterUtilitySitemapSpider(SitemapSpider):
    name = "water_sitemap_spider"
    
    def __init__(self, key, config, *args, **kwargs):
        self.key = key
        self.allowed_domains = config['allowed_domains']
        base_url = config['url'].rstrip('/')
        self.sitemap_urls = [
            f"{base_url}/sitemap.xml",
            f"{base_url}/sitemap_index.xml",
            f"{base_url}/robots.txt"
        ]
        
        self.custom_settings = {
             'ROBOTSTXT_OBEY': crawler_config.ROBOTSTXT_OBEY,
             'USER_AGENT': crawler_config.USER_AGENT,
             'DOWNLOAD_DELAY': config.get('download_delay', crawler_config.STANDARD_DELAY),
             'LOG_LEVEL': 'WARNING',
             'DOWNLOAD_FAIL_ON_DATALOSS': False,
        }
        super(WaterUtilitySitemapSpider, self).__init__(*args, **kwargs)

    def sitemap_filter(self, entries):
        for entry in entries:
            yield entry

    def parse(self, response):
        yield {
            'url': response.url,
            'title': response.meta.get('title', ''),
            'depth': 0,
            'referer': 'sitemap.xml',
            'domain': self.key
        }

class WaterUtilitySpider(CrawlSpider):
    name = "water_utility_spider"
    
    def __init__(self, key, config, *args, **kwargs):
        self.key = key
        self.allowed_domains = config['allowed_domains']
        self.start_urls = [config['url']]
        super(WaterUtilitySpider, self).__init__(*args, **kwargs)

    rules = (
        Rule(LinkExtractor(), callback='parse_item', follow=True),
    )

    def parse_item(self, response):
        # Strict check: only process HTML responses
        if not isinstance(response, HtmlResponse):
            return

        referer = response.request.headers.get('Referer', None)
        if referer:
            referer = referer.decode('utf-8', errors='ignore')
            
        # Try to extract title, but safely handle non-text responses if the type check failed somehow
        try:
            title = response.css('title::text').get()
        except Exception:
            # If extracting title fails (e.g. not text), just return/skip
            return

        yield {
            'url': response.url,
            'title': title,
            'depth': response.meta.get('depth', 0),
            'referer': referer,
            'domain': self.key
        }

class PerDomainExportPipeline:
    def open_spider(self, spider):
        self.files = {}
        os.makedirs('output', exist_ok=True)

    def close_spider(self, spider):
        for f in self.files.values():
            f.write(']') # Close JSON array
            f.close()

    def process_item(self, item, spider):
        domain = item.get('domain')
        if not domain:
            return item
            
        if domain not in self.files:
            f = open(f'output/{domain}_urls.json', 'w', encoding='utf-8')
            f.write('[')
            self.files[domain] = f
        else:
            self.files[domain].write(',\n')
            
        line = json.dumps(dict(item), indent=4)
        self.files[domain].write(line)
        return item

import sqlite3

class SQLitePipeline:
    def open_spider(self, spider):
        self.conn = sqlite3.connect('output/crawled_data.db')
        self.c = self.conn.cursor()
        self.c.execute('''
            CREATE TABLE IF NOT EXISTS urls (
                domain TEXT,
                url TEXT,
                title TEXT,
                depth INTEGER,
                referer TEXT,
                UNIQUE(url)
            )
        ''')
        self.conn.commit()

    def close_spider(self, spider):
        self.conn.close()

    def process_item(self, item, spider):
        try:
            self.c.execute('''
                INSERT OR IGNORE INTO urls (domain, url, title, depth, referer)
                VALUES (?, ?, ?, ?, ?)
            ''', (
                item.get('domain'),
                item.get('url'),
                item.get('title'),
                item.get('depth'),
                item.get('referer')
            ))
            self.conn.commit()
        except Exception as e:
            pass 
            
        return item

def run_spider():
    # Create output directory
    os.makedirs('output', exist_ok=True)
    
    process = CrawlerProcess(settings={
        'ITEM_PIPELINES': {
             '__main__.PerDomainExportPipeline': 100,
             '__main__.SQLitePipeline': 200
        },
        'ROBOTSTXT_OBEY': crawler_config.ROBOTSTXT_OBEY,
        'USER_AGENT': crawler_config.USER_AGENT,
        'DEPTH_LIMIT': crawler_config.DEPTH_LIMIT,
        'LOG_LEVEL': 'WARNING', # Only show warnings and errors
        'DOWNLOAD_FAIL_ON_DATALOSS': False, # Ignore partial download errors
        'RETRY_ENABLED': False, # Speed up by failing fast on bad links
        'COOKIES_ENABLED': False, # Improve performance
    })
    
    for key, config in crawler_config.TARGETS.items():
        if config['type'] == 'scrapy':
            # print(f"Scheduling standard spider for: {key}") # Reduced noise
            process.crawl(WaterUtilitySpider, key=key, config=config, download_delay=config.get('download_delay', 1.0))
            
            # print(f"Scheduling sitemap spider for: {key}")
            process.crawl(WaterUtilitySitemapSpider, key=key, config=config, download_delay=config.get('download_delay', 1.0))
    
    process.start()

if __name__ == "__main__":
    run_spider()
