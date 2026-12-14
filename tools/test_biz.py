import json, subprocess, sys, time
from datetime import datetime, timezone, timedelta
from playwright.sync_api import sync_playwright

SITE = sys.argv[1]; TAG = sys.argv[2]; PORT = int(sys.argv[3])
KST = timezone(timedelta(hours=9)); SHOT = '/home/claude/hp_pub/shots'
STUB = open('/home/claude/hp_pub/tools/kakao_stub.js', encoding='utf-8').read()
srv = subprocess.Popen([sys.executable, '-m', 'http.server', str(PORT), '--bind', '127.0.0.1', '--directory', SITE], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
time.sleep(0.8)
HOME = {'lat': 37.6372, 'lng': 127.0686}; WORK = {'lat': 37.5340, 'lng': 126.8961}
G = lambda pos: {'latitude': pos['lat'], 'longitude': pos['lng'], 'accuracy': 30}
txt = lambda p, s: p.locator(s).first.inner_text().replace('\n', ' | ') if p.locator(s).count() else None


def page(pw, when, gps, db=None, sheet=None, w=390):
    b = pw.chromium.launch()
    ctx = b.new_context(viewport={'width': w, 'height': 844}, device_scale_factor=2, geolocation=G(gps), permissions=['geolocation', 'clipboard-read', 'clipboard-write'], timezone_id='Asia/Seoul', locale='ko-KR')
    ctx.route('https://dapi.kakao.com/**', lambda r: r.fulfill(status=200, body=STUB, headers={'content-type': 'application/javascript'}))
    ctx.route('https://fonts.g*/**', lambda r: r.abort())
    if sheet is not None: ctx.route('https://script.google.com/**', sheet)
    else: ctx.route('https://script.google.com/**', lambda r: r.abort())
    if db: ctx.add_init_script("if(!localStorage.getItem('harupin.db'))localStorage.setItem('harupin.db'," + json.dumps(json.dumps(db, ensure_ascii=False)) + ")")
    p = ctx.new_page(); errs = []
    p.on('pageerror', lambda e: errs.append(str(e)))
    p.clock.install(time=when)
    return b, p, errs


def hero(p):
    return [txt(p, x) for x in ('#heroLab', '#earned', '#pAL', '#spent', '#pBL', '#left', '#payHint')]


def base(mode, extra=None):
    s = {'mode': mode, 'look': 'short', 'name': '민지', 'home': {'name': '집', 'area': '', 'q': '', **HOME}, 'work': {'name': MODE_PL.get(mode, '회사'), 'area': '', 'q': '', **WORK},
         'workDays': [1, 2, 3, 4, 5, 6], 'start': '10:00', 'end': '20:00', 'lunchStart': '13:00', 'lunchEnd': '14:00', 'budget': 1500000, 'wage': 11000}
    s.update(extra or {})
    return {'settings': s, 'records': [], 'lines': {}}


MODE_PL = {'work': '회사', 'study': '학교', 'shop': '가게'}
out = {}
try:
    with sync_playwright() as pw:
        # 0) 첫 화면 모드 목록
        b, p, errs = page(pw, datetime(2026, 12, 9, 10, 0, tzinfo=KST), HOME, w=360)
        p.goto(f'http://127.0.0.1:{PORT}/index.html#m=KEY'); p.wait_for_timeout(800)
        out['onb_modes'] = txt(p, '#oModes'); p.screenshot(path=f'{SHOT}/{TAG}_onb.png'); out['onb_err'] = errs; b.close()
        # 1) 가게 모드
        recs = [{'id': 'r0001', 'date': '2026-12-09', 'time': '09:55', 'kind': '출근', 'place': '가게', 'amount': 0, 'memo': '', 'claim': False, 'via': '위치', 'lat': WORK['lat'], 'lng': WORK['lng']}]
        db = base('shop'); db['records'] = recs
        b, p, errs = page(pw, datetime(2026, 12, 9, 15, 0, tzinfo=KST), WORK, db, w=360)
        p.goto(f'http://127.0.0.1:{PORT}/index.html#m=KEY'); p.wait_for_timeout(1200)
        out['shop_btns'] = txt(p, '#qBtns'); out['shop_hero0'] = hero(p)
        conf = []
        for s in ['매출 35만 원, 재료비 8만 원', '점심 김밥 4천 원', '식자재마트에서 재료 12만 원', '어제 배달 수수료 3만 원', '카드 매출 20만 원']:
            p.fill('#talk', s); p.press('#talk', 'Enter'); p.wait_for_timeout(300)
            conf.append(p.evaluate("[...document.querySelectorAll('#sheet .item')].map(it=>[...it.querySelectorAll('select,input')].filter(e=>e.type!=='checkbox').map(e=>e.name+'='+e.value).join(' ')).join(' || ')"))
            if p.locator('#cYes').count(): p.click('#cYes'); p.wait_for_timeout(450)
        out['shop_confirm'] = conf
        if p.locator('#qBtns [data-b=cost]').count():
            p.click('#qBtns [data-b=cost]'); p.wait_for_timeout(250)
            out['cost_sheet'] = txt(p, '#sheet')
            p.screenshot(path=f'{SHOT}/{TAG}_cost_sheet.png')
            p.click('#qMemo [data-w=임대료]'); p.click('#qAmt [data-v]:nth-child(2)'); p.click('#qSave'); p.wait_for_timeout(500)
            out['cost_toast'] = txt(p, '#toast')
        out['shop_hero'] = hero(p); out['shop_list'] = txt(p, '#todayList')
        p.screenshot(path=f'{SHOT}/{TAG}_shop_main.png')
        p.click('.tabs [data-v=cal]'); p.wait_for_timeout(400)
        out['shop_cal'] = [txt(p, '#cSum'), txt(p, '#cDay .kv'), txt(p, '#cMoney'), txt(p, '.cday[data-d="2026-12-08"]'), txt(p, '.cday[data-d="2026-12-09"]')]
        p.screenshot(path=f'{SHOT}/{TAG}_shop_cal.png', full_page=True)
        p.click('#cNext'); p.wait_for_timeout(400)
        out['jan25'] = [txt(p, '.cday[data-d="2027-01-25"]'), p.locator('.cday[data-d="2027-01-25"]').get_attribute('aria-label')]
        p.click('#cToday'); p.wait_for_timeout(300)
        p.click('#bSet'); p.wait_for_timeout(300)
        out['set_fields'] = p.evaluate("[...document.querySelectorAll('#setForm label[for]')].filter(l => l.offsetParent).map(l => l.textContent.trim())")
        if p.locator('#sTax').count():
            p.fill('#sTax', '10'); p.click('#setForm button.wide:not(.soft)'); p.wait_for_timeout(500)
            out['shop_hero_tax'] = hero(p)
            p.click('.tabs [data-v=cal]'); p.wait_for_timeout(300); out['month_note'] = txt(p, '#cMoney')
        p.click('.tabs [data-v=map]'); p.wait_for_timeout(300)
        p.click('#bReplay'); p.wait_for_timeout(200); p.clock.run_for(30000); p.wait_for_timeout(400)
        out['shop_diary'] = txt(p, '.diary')
        out['shop_err'] = errs; b.close()
        # 2) 다른 이 폰 모드: 숫자가 그대로인지
        for mode, talk in [('study', '점심 7천 원'), ('house', '청소 30분, 장보기 5만 원'), ('rest', '점심 국밥 9천 원'), ('work', '점심 국밥 9천 원 경비')]:
            db = base(mode, {'netPay': 3000000} if mode == 'work' else {})
            b, p, errs = page(pw, datetime(2026, 12, 9, 15, 0, tzinfo=KST), HOME, db)
            p.goto(f'http://127.0.0.1:{PORT}/index.html#m=KEY'); p.wait_for_timeout(1000)
            p.fill('#talk', talk); p.press('#talk', 'Enter'); p.wait_for_timeout(300)
            if p.locator('#cYes').count(): p.click('#cYes'); p.wait_for_timeout(450)
            out[mode] = [hero(p), txt(p, '#todayList'), errs]
            b.close()
        # 3) 누농님 구글 시트 수첩 연결(회사 모드)
        S = {'name': '테스트', 'home': {'name': '집', 'area': '', 'q': '', **HOME}, 'work': {'name': '회사', 'area': '', 'q': '', **WORK}, 'radius': 250, 'workDays': [1, 2, 3, 4, 5], 'start': '09:00', 'end': '18:00',
             'lunchStart': '12:00', 'lunchEnd': '13:00', 'fare': 1850, 'netPay': 3000000, 'payday': 25, 'fixed': [], 'holidays': []}
        R = [{'id': 'r0001', 'date': '2026-12-09', 'time': '08:50', 'kind': '출근', 'place': '회사', 'amount': -1850, 'memo': '', 'claim': False, 'via': '위치', 'lat': WORK['lat'], 'lng': WORK['lng']}]
        def api(route):
            bd = json.loads(route.request.post_data or '{}'); op = bd.get('op')
            if op == 'add': R.append(bd['rec'])
            o = {'ok': True, 'settings': S, 'records': R, 'lines': {}, 'month': '2026-12'} if op in ('load', 'settings', 'ping') else {'ok': True, 'rec': bd.get('rec')}
            route.fulfill(status=200, body=json.dumps(o), headers={'content-type': 'application/json'})
        b, p, errs = page(pw, datetime(2026, 12, 9, 13, 0, tzinfo=KST), WORK, sheet=api)
        p.goto(f'http://127.0.0.1:{PORT}/index.html#k=T&u=AKfyTEST&m=KEY'); p.wait_for_timeout(1500)
        p.fill('#talk', '점심 국밥 9천 원 회사 청구'); p.press('#talk', 'Enter'); p.wait_for_timeout(300)
        if p.locator('#cYes').count(): p.click('#cYes'); p.wait_for_timeout(500)
        out['sheet_work'] = [hero(p), txt(p, '#todayList'), txt(p, '#qBtns'), errs]
        p.click('.tabs [data-v=cal]'); p.wait_for_timeout(400); out['sheet_cal'] = [txt(p, '#cSum'), txt(p, '.cday[data-d="2027-01-25"]')]
        b.close()
    print(json.dumps(out, ensure_ascii=False, indent=1))
finally:
    srv.terminate()
