# Water Utility Crawler Project

This project crawls five water utility websites to extract URLs and organize them into hierarchical tree structures. Use this README to set up and run the crawlers.

## Prerequisites
- **Python 3.8+**
- **pip** (Python package manager)

## Installation

1.  **Clone/Download** this repository.
2.  **Install Dependencies**:
    Abstracted dependencies are listed below. Run the following command:
    ```bash
    pip install scrapy playwright beautifulsoup4 requests anytree
    ```
3.  **Install Playwright Browsers**:
    Required for the browser-based crawler (Prince William Water).
    ```bash
    playwright install chromium
    ```

## Usage

### 1. Run the Crawlers
To crawl the websites, run the following scripts.

*   **Universal Spider (Scrapy)**:
    Crawls DC Water, WSSC Water, Loudoun Water, and NWC Saudi Arabia.
    Includes both standard crawling and sitemap parsing.
    ```bash
    python universal_spider.py
    ```
    *Note: Loudoun Water has a mandatory 10-second delay per request, so this spider may take a while to complete.*

*   **Browser Spider (Playwright)**:
    Attempts to crawl Prince William Water (handling JavaScript/Protection).
    ```bash
    python browser_spider.py
    ```

### 2. Process Data & Generate Trees
After crawling, process the raw data into hierarchical JSON trees and text visualizations.
```bash
python process_data.py
```

## Output
All results are saved in the `output/` directory:

1.  **Raw Data**:
    *   `{site}_urls.json`: Raw list of extracted URLs.
    *   `crawled_data.db`: SQLite database containing all URLs.

2.  **Tree Structures** (Required for Submission):
    *   `{site}_tree.json`: Hierarchical JSON tree for each website.
    *   `final_tree_structure.json`: Combined tree for all sites.
    *   `final_tree_view.txt`: ASCII text visualization of the site structures.

## Configuration
Mappings and settings can be modified in `crawler_config.py`:
- `DEPTH_LIMIT`: Controls how deep the crawler goes (Default: 12).
- `LOUDOUN_DELAY`: Controls delay for Loudoun Water (Default: 10s).
