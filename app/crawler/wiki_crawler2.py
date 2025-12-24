import time

from playwright.sync_api import sync_playwright

from app.database.wiki_database_save import Item

if __name__ == '__main__':
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=False)
        page = browser.new_page()
        page.goto("https://tlryjg.com/diaoxiang.html")

        contents = page.locator(".entry-content table tr:nth-child(n+2)").all()

        for content in contents:
            # if content.locator("td").count() > 0:
            #     content_url = content.locator("td").text_content()
            # else:
            #     continue
            items = content.locator("td").all()
            if len(items) > 5:
                continue
            name = items[0].text_content()

            name = name.split('/>')[-1].strip()

            describe = '生成敌怪：' + items[1].text_content() + '备注：' + items[2].text_content()

            item = Item(name=name, description=describe).insert()
            time.sleep(5)
            # page.go_back()

        # time.sleep(5)
        # page.go_back()
