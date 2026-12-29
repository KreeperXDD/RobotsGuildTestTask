import os
from pathlib import Path
from playwright.sync_api import sync_playwright, expect

url = os.getenv('E2E_URL', 'http://127.0.0.1:5173/')
output = Path(__file__).resolve().parent / 'screenshots'
output.mkdir(exist_ok=True)
with sync_playwright() as p:
    browser = p.chromium.launch(executable_path=os.getenv('CHROMIUM_EXECUTABLE') or None, headless=True, args=['--no-sandbox'])
    page = browser.new_page(viewport={'width': 1366, 'height': 900})
    errors = []
    calls = []
    page.on('pageerror', lambda error: errors.append(str(error)))
    page.on('request', lambda request: calls.append(request.url) if '/api/meetings/analyze' in request.url else None)
    page.goto(url)
    page.get_by_role('button', name='Проанализировать встречу').click()
    expect(page.get_by_text('Введите текст встречи.', exact=True)).to_be_visible()
    assert not calls
    page.locator('#transcript').fill('  ')
    page.get_by_role('button', name='Проанализировать встречу').click()
    assert not calls
    page.get_by_role('button', name='Пример из задания').click()
    page.get_by_role('button', name='Проанализировать встречу').click()
    expect(page.get_by_role('heading', name='Анализируем встречу')).to_be_visible()
    expect(page.get_by_text('Команда договорилась выпустить первую версию в пятницу.', exact=True)).to_be_visible()
    expect(page.get_by_text('Подготовить макет', exact=True)).to_be_visible()
    expect(page.get_by_text('Проверить форму', exact=True)).to_be_visible()
    assert page.get_by_text('Срок', exact=True).count() == 0
    page.screenshot(path=str(output / 'desktop.png'), full_page=True)
    page.get_by_role('button', name='English').click()
    page.get_by_role('button', name='Проанализировать встречу').click()
    expect(page.get_by_text('Check the form', exact=True)).to_be_visible()
    expect(page.get_by_text('Wednesday', exact=True)).to_be_visible()
    page.locator('#transcript').fill('Ошибка проверки')
    page.get_by_role('button', name='Проанализировать встречу').click()
    expect(page.get_by_role('heading', name='Анализ не завершён')).to_be_visible()
    expect(page.locator('#transcript')).to_have_value('Ошибка проверки')
    page.get_by_role('button', name='Повторить запрос').click()
    expect(page.get_by_text('На этой встрече конкретные задачи не обсуждались.', exact=True)).to_be_visible()
    expect(page.locator('#transcript')).to_have_value('Ошибка проверки')
    page.set_viewport_size({'width':390,'height':844})
    page.get_by_role('button', name='Пример из задания').click()
    page.get_by_role('button', name='Проанализировать встречу').click()
    expect(page.get_by_text('Подготовить макет', exact=True)).to_be_visible()
    page.screenshot(path=str(output / 'mobile.png'), full_page=True)
    assert page.evaluate('document.documentElement.scrollWidth <= window.innerWidth')
    assert not errors, errors
    print('Browser smoke checks: empty input, whitespace, loading, success, English, error, retry, mobile layout, no JS errors: PASSED.')
    browser.close()
