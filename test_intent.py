"""Offline browser regression for the public issue 3 tool."""
from pathlib import Path
from playwright.sync_api import sync_playwright
import json

def check():
    file = next(Path(__file__).parent.glob('第3*/铲*.html'))
    groups = {
        '编程': ['要网站','要网站，不要PPT','不要PPT，要网站','要网站，不要ppt',
               '要网站网页，不要PPT','要网站，不要报告','PPT不要，只要网站'],
        '办公': ['要PPT','不要网站，要PPT','要PPT，不要网站','要报告，不要网站',
               '不要做网站，只要一份PPT','帮我做一份PPT','帮我做一份PPT模板'],
        '图文': ['做一张海报','做一张海报模板','不要PPT只要海报','不要网站，只要海报工作流'],
        '没有命中': ['帮忙处理一下','不要网站，也不要PPT'],
    }
    rows = []
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel='msedge')
        page = browser.new_page()
        page.goto(file.resolve().as_uri())
        for category, inputs in groups.items():
            for text in inputs:
                page.fill('#src',text)
                page.locator('[onclick*="run()"]').first.click()
                lines = page.locator('#result').inner_text().splitlines()
                hint = next((s for s in lines if '可打包方向' in s), '')
                assert category in lines[0], (text, lines[0])
                if category in ('办公','图文'):
                    assert ('行业模板' if category=='办公' else '提示词包') in hint, hint
                rows.append([text,lines[0],hint])
        browser.close()
    return rows

if __name__ == '__main__':
    print(json.dumps(check(),ensure_ascii=False,indent=2))
