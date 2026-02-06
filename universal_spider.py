import scrapy
from scrapy.crawler import CrawlerProcess
from scrapy.spiders import CrawlSpider, Rule, SitemapSpider
from scrapy.linkextractors import LinkExtractor
import crawler_config
import os
import json

class WaterUtilitySitemapSpider(SitemapSpider):
    name = "water_sitemap_spider"
    
    def __init__(self, key, config, *args, **kwargs):
        self.key = key
        self.allowed_domains = config['allowed_domains']
        # Scrapy SitemapSpider expects 'sitemap_urls'. 
        # We will try standard paths if not provided.
        base_url = config['url'].rstrip('/')
        self.sitemap_urls = [
            f"{base_url}/sitemap.xml",
            f"{base_url}/sitemap_index.xml",
            f"{base_url}/robots.txt" # Scrapy can sometimes find sitemaps here? No, usually separate.
        ]
        # Custom logic: if robots.txt has sitemap, we should use it. 
        # For now, we'll try common locations.
        
        self.custom_settings = {
             'ROBOTSTXT_OBEY': crawler_config.ROBOTSTXT_OBEY,
             'USER_AGENT': crawler_config.USER_AGENT,
             'DOWNLOAD_DELAY': config.get('download_delay', crawler_config.STANDARD_DELAY),
        }
        super(WaterUtilitySitemapSpider, self).__init__(*args, **kwargs)

    def sitemap_filter(self, entries):
        for entry in entries:
            yield entry

    def parse(self, response):
        # SitemapSpider calls parse for matched entries
        yield {
            'url': response.url,
            'title': response.meta.get('title', ''), # Sitemaps rarely have titles, mostly just URLs
            'depth': 0, # Flat structure from sitemap
            'referer': 'sitemap.xml',
            'domain': self.key
        }

class WaterUtilitySpider(CrawlSpider):
    name = "water_utility_spider"
    
    def __init__(self, key, config, *args, **kwargs):
        self.key = key
        self.allowed_domains = config['allowed_domains']
        self.start_urls = [config['url']]
        # custom_settings in __init__ is ignored by Scrapy.
        # We rely on the pipeline to sort items.
        super(WaterUtilitySpider, self).__init__(*args, **kwargs)

    rules = (
        Rule(LinkExtractor(), callback='parse_item', follow=True),
    )

    def parse_item(self, response):
        referer = response.request.headers.get('Referer', None)
        if referer:
            referer = referer.decode('utf-8', errors='ignore')
            
        yield {
            'url': response.url,
            'title': response.css('title::text').get(),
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
            pass # logging could go here
            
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
        'LOG_LEVEL': 'INFO'
    })
    
    for key, config in crawler_config.TARGETS.items():
        if config['type'] == 'scrapy':
            print(f"Scheduling standard spider for: {key}")
            process.crawl(WaterUtilitySpider, key=key, config=config, download_delay=config.get('download_delay', 1.0))
            
            print(f"Scheduling sitemap spider for: {key}")
            # Use the SitemapSpider
            process.crawl(WaterUtilitySitemapSpider, key=key, config=config, download_delay=config.get('download_delay', 1.0))
    
    process.start()

if __name__ == "__main__":
    run_spider()
