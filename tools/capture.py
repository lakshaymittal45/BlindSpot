from playwright.sync_api import sync_playwright
from pathlib import Path
with sync_playwright() as p:
    browser=p.chromium.launch(channel='msedge',headless=True)
    page=browser.new_page(viewport=dict(width=1440,height=1024))
    page.on('pageerror',lambda e:print(e))
    page.goto('http://127.0.0.1:8765')
    page.wait_for_selector('.log p:not(:empty)',timeout=10000)
    for name,tab in [('dashboard','Provenance'),('execution','Execution'),('comparison','Experiments')]:
        page.get_by_text(tab,exact=True).first.click()
        page.wait_for_timeout(900)
        page.screenshot(path='document/figures/'+name+'.png',full_page=True)
    page.get_by_text('Live lab').first.click()
    page.get_by_role('checkbox').check()
    page.get_by_text('Run simulation').click()
    page.get_by_text('Review decision').wait_for(timeout=15000)
    page.get_by_role('button',name='Abstain').click()
    page.get_by_text('Human review recorded.').wait_for(timeout=5000)
    with page.expect_download() as info:page.get_by_text('Export run').click()
    assert info.value.path().stat().st_size>100
    browser.close()

