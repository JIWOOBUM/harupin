# 앱(안드로이드) 흉내 검사: 가짜 HarupinNative를 넣고 출근길(집→걸어서 역→지하철→걸어서 회사)·점심 산책 점을 준다.
import json, subprocess, sys, time
from datetime import datetime, timezone, timedelta
from playwright.sync_api import sync_playwright

SITE = sys.argv[1] if len(sys.argv) > 1 else '/home/claude/hp_pub/site'; PORT = 8081
KST = timezone(timedelta(hours=9)); SHOT = '/home/claude/hp_pub/shots'
STUB = open('/home/claude/hp_pub/tools/kakao_stub.js', encoding='utf-8').read()
srv = subprocess.Popen([sys.executable, '-m', 'http.server', str(PORT), '--bind', '127.0.0.1', '--directory', SITE], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
time.sleep(0.8)
HOME = {'lat': 37.6372, 'lng': 127.0686}; WORK = {'lat': 37.5340, 'lng': 126.8961}
G = lambda pos, acc=30: {'latitude': pos['lat'], 'longitude': pos['lng'], 'accuracy': acc}
txt = lambda p, s: p.locator(s).first.inner_text().replace('\n', ' | ') if p.locator(s).count() else None
vis = lambda p, s: p.locator(s).count() > 0 and p.locator(s).first.is_visible()
ms = lambda h, m, s=0, d=14: int(datetime(2026, 12, d, h, m, s, tzinfo=KST).timestamp() * 1000)


def line(a, b, t0, t1, n, act, acc=12):
    out = []
    for i in range(n + 1):
        f = i / n
        out.append([t0 + int((t1 - t0) * f), round(a[0] + (b[0] - a[0]) * f, 6), round(a[1] + (b[1] - a[1]) * f, 6), acc, -1.0, act])
    return out


ST_H = (37.6360, 127.0742)   # 집 앞 역 (집에서 약 500m)
ST_W = (37.5352, 126.8990)   # 회사 앞 역 (회사에서 약 290m)
LUN = (37.5360, 126.8978)
PTS = []
PTS += line((HOME['lat'], HOME['lng']), ST_H, ms(7, 52), ms(8, 0), 12, 'W')         # 걸어서 역으로
PTS += [[ms(8, 1), ST_H[0], ST_H[1], 25, -1.0, 'V']]                                   # 지하철 탐 (땅속이라 점이 끊김)
PTS += line(ST_W, (WORK['lat'], WORK['lng']), ms(8, 44), ms(8, 50), 9, 'W')            # 내려서 걸어서 회사
PTS += [[ms(10, 0), WORK['lat'], WORK['lng'], 15, 0.0, 'S'], [ms(11, 30), WORK['lat'], WORK['lng'] + 0.0001, 15, 0.0, 'S']]
PTS += line((WORK['lat'], WORK['lng']), LUN, ms(12, 5), ms(12, 9), 6, 'W')             # 점심 산책
PTS += line(LUN, (WORK['lat'], WORK['lng']), ms(12, 45), ms(12, 49), 6, 'W')
ACTS = [[ms(7, 52), 'W'], [ms(8, 1), 'V'], [ms(8, 44), 'W'], [ms(8, 51), 'S'], [ms(12, 5), 'W'], [ms(12, 50), 'S']]

FAKE = """
(() => {
  window.__NI = %s; window.__natLog = [];
  const PTS = %s, ACTS = %s;
  window.HarupinNative = {
    info: () => JSON.stringify(window.__NI),
    points: (a, b) => JSON.stringify({ pts: PTS.filter((p) => p[0] >= a && p[0] < b), acts: ACTS.filter((p) => p[0] >= a && p[0] < b) }),
    track: (on) => { __natLog.push('track:' + on); __NI.track = on; __NI.running = on; setTimeout(() => window.__hpNative('perm', 'track', __NI), 5); },
    perm: (w) => { __natLog.push('perm:' + w); if (w === 'bg') __NI.bg = true; if (w === 'act') __NI.act = true; if (w === 'battery') __NI.battery = true; if (w === 'health') __NI.health = true; if (w === 'loc') __NI.loc = true; setTimeout(() => window.__hpNative('perm', w, __NI), 5); },
    steps: (d, id) => { __natLog.push('steps:' + d); setTimeout(() => window.__hpNative('steps', id, { ok: true, steps: d.endsWith('14') ? 8432 : 6100, m: d.endsWith('14') ? 5900 : -1 }), 5); },
    save: (n, m, c) => { __natLog.push('save:' + n + ':' + m + ':' + c.length); return true; },
    copy: (t) => { __natLog.push('copy:' + t.length); },
    open: (u) => { __natLog.push('open:' + u); },
    wipe: () => { __natLog.push('wipe'); PTS.length = 0; },
  };
})();
"""
SET = {'mode': 'work', 'look': 'short', 'name': '민지', 'home': {'name': '집', 'area': '', 'q': '', **HOME}, 'work': {'name': '회사', 'area': '', 'q': '', **WORK},
       'workDays': [1, 2, 3, 4, 5], 'start': '09:00', 'end': '18:00', 'lunchStart': '12:00', 'lunchEnd': '13:00', 'netPay': 3000000, 'payday': 25, 'fare': 1850}


def page(pw, when, gps, ni, w=390, db=True):
    b = pw.chromium.launch()
    ctx = b.new_context(viewport={'width': w, 'height': 844}, device_scale_factor=2, geolocation=G(gps), permissions=['geolocation'], timezone_id='Asia/Seoul', locale='ko-KR',
                        user_agent='Mozilla/5.0 (Linux; Android 15; SM-S921N Build/AP3A; wv) AppleWebKit/537.36 (KHTML, like Gecko) Version/4.0 Chrome/131.0 Mobile Safari/537.36 HarupinApp/0.1.2')
    ctx.route('https://dapi.kakao.com/**', lambda r: r.fulfill(status=200, body=STUB, headers={'content-type': 'application/javascript'}))
    ctx.route('https://fonts.g*/**', lambda r: r.abort())
    ctx.route('https://script.google.com/**', lambda r: r.abort())
    ctx.add_init_script(FAKE % (json.dumps(ni), json.dumps(PTS), json.dumps(ACTS)))
    if db: ctx.add_init_script("if(!localStorage.getItem('harupin.db'))localStorage.setItem('harupin.db'," + json.dumps(json.dumps({'settings': SET, 'records': [], 'lines': {}}, ensure_ascii=False)) + ")")
    p = ctx.new_page(); errs = []
    p.on('pageerror', lambda e: errs.append(str(e)))
    p.on('console', lambda m: errs.append('console: ' + m.text) if m.type == 'error' and 'Failed to load resource' not in m.text else None)
    p.clock.install(time=when)
    return b, ctx, p, errs


out = {}
try:
    with sync_playwright() as pw:
        # A. 처음 앱을 연 사람: 기록 꺼짐 → 카드 → 켜기 → 항상 허용 → 신체 활동 → 절전
        ni = {'v': '0.1.2', 'code': 2, 'sdk': 35, 'track': False, 'running': False, 'loc': True, 'fine': True, 'bg': False, 'act': False, 'notif': True, 'healthOk': True, 'health': False, 'battery': False}
        b, ctx, p, errs = page(pw, datetime(2026, 12, 14, 7, 30, tzinfo=KST), HOME, ni)
        p.goto(f'http://127.0.0.1:{PORT}/index.html#m=KEY'); p.wait_for_timeout(1500)
        steps = []
        for _ in range(6):
            if not vis(p, '#appCard'): break
            steps.append(txt(p, '#appCard'))
            p.click('#appCard [data-a]'); p.wait_for_timeout(150)
        out['A_card_flow'] = steps
        out['A_card_after'] = vis(p, '#appCard')
        out['A_log'] = p.evaluate('__natLog')
        out['A_install_hidden'] = [p.evaluate("typeof canGuideInstall==='function' ? canGuideInstall() : null")]
        p.click('#bSet'); p.wait_for_timeout(300)
        out['A_panel'] = txt(p, '#pApp')
        out['A_help'] = [vis(p, '#bInstHelp'), vis(p, '#bToApp')]
        p.locator('#pApp').screenshot(path=f'{SHOT}/app_panel.png')
        p.click('#pApp [data-ap="health"]'); p.wait_for_timeout(200)
        p.fill('#appW', '68'); p.click('#appWSave'); p.wait_for_timeout(200)
        out['A_weight_toast'] = txt(p, '#toast')
        out['A_panel2'] = txt(p, '#appRows')
        out['A_errors'] = errs
        b.close()

        # B. 오후 1시, 모든 권한 있음: 출근길·점심 점 → 지도 선, 이동 줄, 자동 출근, 걸어서 새 땅, 걸음
        ni2 = dict(ni, track=True, running=True, bg=True, act=True, health=True, battery=True)
        b, ctx, p, errs = page(pw, datetime(2026, 12, 14, 13, 0, tzinfo=KST), WORK, ni2)
        p.add_init_script("localStorage.setItem('harupin.weight','68')")
        p.goto(f'http://127.0.0.1:{PORT}/index.html#m=KEY'); p.wait_for_timeout(1800)
        db = json.loads(p.evaluate("localStorage.getItem('harupin.db')"))
        out['B_records'] = [(r['kind'], r['date'], r['time'], r['via']) for r in db['records']]
        out['B_toast'] = txt(p, '#toast')
        out['B_move'] = txt(p, '#appMove')
        out['B_lines'] = p.evaluate('window.__map ? window.__map.lines.length : null')
        out['B_line_styles'] = p.evaluate("window.__map ? window.__map.lines.map(l => (l.o.strokeColor||'') + '/' + (l.o.strokeStyle||'') + '/' + l.o.path.length).join(' ') : null")
        foot = json.loads(p.evaluate("localStorage.getItem('harupin.foot')") or 'null')
        out['B_foot_cells'] = len(foot['c']) if foot else None
        out['B_card'] = vis(p, '#appCard')
        p.locator('#mapwrap').screenshot(path=f'{SHOT}/app_map_moves.png')
        p.screenshot(path=f'{SHOT}/app_today.png')
        p.click('#bFit'); p.wait_for_timeout(300)
        p.locator('#mapwrap').screenshot(path=f'{SHOT}/app_map_fit.png')
        # 걸어서 새 땅 안내
        p.clock.run_for(9000); p.wait_for_timeout(300)
        out['B_toast_later'] = txt(p, '#toast')
        # 거울 일기
        p.click('#bReplay'); p.wait_for_timeout(200); p.clock.run_for(35000); p.wait_for_timeout(400)
        out['B_diary'] = txt(p, '.diary')
        p.click('#rCopy'); p.wait_for_timeout(200)
        out['B_copy'] = [txt(p, '#toast'), [x for x in p.evaluate('__natLog') if x.startswith('copy')]]
        # 뒤로 단추: 시트 닫기 → 설정에서 뒤로 → 지도에선 false
        out['B_back'] = [p.evaluate('window.__hpBack()'), vis(p, '#sheetWrap')]
        p.click('#bSet'); p.wait_for_timeout(200)
        out['B_back_set'] = [vis(p, '#v-set'), p.evaluate('window.__hpBack()'), vis(p, '#v-set'), vis(p, '#v-map'), p.evaluate('window.__hpBack()')]
        # 내보내기(CSV)는 앱 저장으로
        p.click('#bSet'); p.wait_for_timeout(200)
        if vis(p, '#bExport'): p.click('#bExport'); p.wait_for_timeout(300)
        if vis(p, '#bBackup'): p.click('#bBackup'); p.wait_for_timeout(300)
        out['B_save'] = [[x for x in p.evaluate('__natLog') if x.startswith('save')], txt(p, '#toast')]
        # 다닌 길 지우기
        p.click('#appWipe'); p.wait_for_timeout(200); p.click('#aYes'); p.wait_for_timeout(400)
        p.click('#bSet'); p.wait_for_timeout(200)
        out['B_wipe'] = [txt(p, '#toast'), p.evaluate('window.__map ? window.__map.lines.length : null')]
        out['B_errors'] = errs
        b.close()

        # C. 퇴근: 오후 7시 집 근처 점이 생기면 퇴근 자동
        PTS += line((WORK['lat'], WORK['lng']), ST_W, ms(18, 5), ms(18, 10), 6, 'W')
        PTS += [[ms(18, 11), ST_W[0], ST_W[1], 25, -1.0, 'V']]
        PTS += line(ST_H, (HOME['lat'], HOME['lng']), ms(18, 55), ms(19, 2), 9, 'W')
        b, ctx, p, errs = page(pw, datetime(2026, 12, 14, 19, 30, tzinfo=KST), HOME, ni2)
        p.goto(f'http://127.0.0.1:{PORT}/index.html#m=KEY'); p.wait_for_timeout(2000)
        db = json.loads(p.evaluate("localStorage.getItem('harupin.db')"))
        out['C_records'] = [(r['kind'], r['time'], r['via']) for r in db['records']]
        out['C_move'] = txt(p, '#appMove')
        out['C_errors'] = errs
        b.close()

        # D. 웹(크롬, 수첩 연결)에서 '앱으로 옮기기' 단추
        b = pw.chromium.launch()
        ctx = b.new_context(viewport={'width': 390, 'height': 844}, user_agent='Mozilla/5.0 (Linux; Android 15; SM-S921N) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Mobile Safari/537.36', locale='ko-KR', timezone_id='Asia/Seoul', geolocation=G(HOME), permissions=['geolocation'])
        ctx.route('https://dapi.kakao.com/**', lambda r: r.fulfill(status=200, body=STUB, headers={'content-type': 'application/javascript'}))
        ctx.route('https://fonts.g*/**', lambda r: r.abort())
        S2 = dict(SET); S2.pop('mode')
        ctx.route('https://script.google.com/**', lambda r: r.fulfill(status=200, body=json.dumps({'ok': True, 'settings': S2, 'records': [], 'lines': {}, 'month': '2026-12'}), headers={'content-type': 'application/json'}))
        p = ctx.new_page(); errs = []; p.on('pageerror', lambda e: errs.append(str(e)))
        nav = []
        p.on('framenavigated', lambda f: nav.append(f.url[:80]))
        p.goto(f'http://127.0.0.1:{PORT}/index.html#k=PW&u=AKfyTEST&m=KEY'); p.wait_for_timeout(1500)
        p.click('#bSet'); p.wait_for_timeout(300)
        out['D_btn'] = [vis(p, '#bToApp'), vis(p, '#pApp')]
        href = []
        p.evaluate("() => { const d = Object.getOwnPropertyDescriptor(Location.prototype, 'href'); }")
        p.route('intent://**', lambda r: r.abort())
        try:
            with p.expect_request(lambda r: r.url.startswith('intent:'), timeout=2000) as rq:
                p.click('#bToApp')
            href.append(rq.value.url)
        except Exception as e:
            href.append('no-request: ' + str(e)[:80])
        out['D_intent'] = href
        out['D_errors'] = errs
        b.close()
    print(json.dumps(out, ensure_ascii=False, indent=1))
finally:
    srv.terminate()
