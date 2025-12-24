import time

from playwright.sync_api import sync_playwright

from app.database.wiki_database_save import Item

if __name__ == '__main__':
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=False)
        page = browser.new_page()
        page.goto("https://tlryjg.com/jainzhudaquan.html")

        contents = page.locator(".wp_keywordlink").all()

        for content in contents:
            if content.locator("a").count() > 0:
                content_url = content.locator("a").first.get_attribute("href")
            else:
                continue
            name = content.locator("a").text_content()

            page.goto(content_url)
            items = page.locator(".entry-content").text_content()

            item = Item(name=name, description=items).insert()

            time.sleep(5)
            page.go_back()

        # time.sleep(5)
        # page.go_back()
