# 발자국 지도 검사: 기존 사용자 첫 열기(소개) → 새 곳에서 열기 → 기록으로 밝히기 → 시트 → 일기 → 끄기/켜기 → 지우기 → 다시 열기, 새 사용자 첫 땅, 수첩 연결 사용자
import json, subprocess, sys, time
from datetime import datetime, timezone, timedelta
from playwright.sync_api import sync_playwright

SITE = sys.argv[1] if len(sys.argv) > 1 else '/home/claude/hp_pub/site'; PORT = 8051
KST = timezone(timedelta(hours=9)); SHOT = '/home/claude/hp_pub/shots'
STUB = open('/home/claude/hp_pub/tools/kakao_stub.js', encoding='utf-8').read()
srv = subprocess.Popen([sys.executable, '-m', 'http.server', str(PORT), '--bind', '127.0.0.1', '--directory', SITE], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
time.sleep(0.8)
HOME = {'lat': 37.6372, 'lng': 127.0686}; WORK = {'lat': 37.5340, 'lng': 126.8961}; LUNCH = {'lat': 37.5351, 'lng': 126.8979}
G = lambda pos, acc=30: {'latitude': pos['lat'], 'longitude': pos['lng'], 'accuracy': acc}
txt = lambda p, s: p.locator(s).first.inner_text().replace('\n', ' | ') if p.locator(s).count() else None
vis = lambda p, s: p.locator(s).count() > 0 and p.locator(s).first.is_visible()


def rec(i, d, t, k, pl, a, pos=None, via='버튼'):
    return {'id': f'r{i:04d}', 'date': d, 'time': t, 'kind': k, 'place': pl, 'amount': a, 'memo': '', 'claim': False, 'via': via, 'lat': pos['lat'] if pos else None, 'lng': pos['lng'] if pos else None}


SET = {'mode': 'work', 'look': 'short', 'name': '민지', 'home': {'name': '집', 'area': '', 'q': '', **HOME}, 'work': {'name': '회사', 'area': '', 'q': '', **WORK},
       'workDays': [1, 2, 3, 4, 5], 'start': '09:00', 'end': '18:00', 'lunchStart': '12:00', 'lunchEnd': '13:00', 'netPay': 3000000, 'payday': 25, 'fare': 1850}
RECS = [rec(1, '2026-12-07', '08:55', '출근', '회사', -1850, WORK, '위치'), rec(2, '2026-12-07', '12:10', '식비', '국수', -8500, LUNCH), rec(3, '2026-12-07', '18:50', '퇴근', '집', -1850, HOME, '위치'),
        rec(4, '2026-12-09', '19:30', '쇼핑', '동네마트', -12000, {'lat': 37.6400, 'lng': 127.0700})]


def page(pw, when, gps, db=None, w=390, dark=False):
    b = pw.chromium.launch()
    ctx = b.new_context(viewport={'width': w, 'height': 844}, device_scale_factor=2, geolocation=G(gps), permissions=['geolocation', 'clipboard-read', 'clipboard-write'],
                        timezone_id='Asia/Seoul', locale='ko-KR', color_scheme='dark' if dark else 'light', accept_downloads=True)
    ctx.route('https://dapi.kakao.com/**', lambda r: r.fulfill(status=200, body=STUB, headers={'content-type': 'application/javascript'}))
    ctx.route('https://fonts.g*/**', lambda r: r.abort())
    ctx.route('https://script.google.com/**', lambda r: r.abort())
    if db: ctx.add_init_script("if(!localStorage.getItem('harupin.db'))localStorage.setItem('harupin.db'," + json.dumps(json.dumps(db, ensure_ascii=False)) + ")")
    p = ctx.new_page(); errs = []
    p.on('pageerror', lambda e: errs.append(str(e)))
    p.on('console', lambda m: errs.append('console: ' + m.text) if m.type == 'error' and 'Failed to load resource' not in m.text else None)
    p.clock.install(time=when)
    return b, ctx, p, errs


def foot(p):
    return p.evaluate("(() => { const f = JSON.parse(localStorage.getItem('harupin.foot') || 'null'); return f ? { n: Object.keys(f.c).length, c: f.c, off: f.off || 0, ms: f.ms, cut: f.cut || '' } : null })()")


out = {}
try:
    with sync_playwright() as pw:
        # A. 기존 사용자: 업데이트 뒤 처음 열기 (회사에서)
        db = {'settings': SET, 'records': RECS, 'lines': {}}
        b, ctx, p, errs = page(pw, datetime(2026, 12, 10, 10, 0, tzinfo=KST), WORK, db)
        p.goto(f'http://127.0.0.1:{PORT}/index.html#m=KEY'); p.wait_for_timeout(1500)
        f = foot(p)
        a_toast0 = txt(p, '#toast'); p.clock.run_for(9000); p.wait_for_timeout(300)
        out['A_intro'] = {'toast0': a_toast0, 'toast': txt(p, '#toast'), 'pill': txt(p, '#footPill'), 'cells': f['n'], 'dates': sorted(v[0] for v in f['c'].values()), 'labels': sorted(v[1] for v in f['c'].values()),
                          'ms': f['ms'], 'polys': p.evaluate('window.__polys'), 'errors': list(errs)}
        p.locator('#mapwrap').screenshot(path=f'{SHOT}/foot_A_work.png')
        # B. 처음 가 본 곳에서 다시 열기 (위치 단추)
        ctx.set_geolocation(G({'lat': 37.5420, 'lng': 126.9100})); p.click('#bLocate'); p.wait_for_timeout(500)
        out['B_new_place'] = {'toast': txt(p, '#toast'), 'toast_later': (p.clock.run_for(0), None)[1], 'spark': vis(p, '.ftnew'), 'pill': txt(p, '#footPill'), 'cells': foot(p)['n']}
        p.locator('#mapwrap').screenshot(path=f'{SHOT}/foot_B_spark.png')
        p.clock.run_for(3500); p.wait_for_timeout(300)
        out['B_after'] = {'spark_gone': not vis(p, '.ftnew'), 'label_new': [v[1] for v in foot(p)['c'].values() if v[0] == '2026-12-10']}
        # B2. 같은 곳에서 다시 열면 아무 일 없음
        p.clock.run_for(8000); p.wait_for_timeout(200)
        p.click('#bLocate'); p.wait_for_timeout(400)
        out['B2_same'] = {'toast_visible': vis(p, '#toast'), 'cells': foot(p)['n']}
        # B3. 정확도 낮으면 안 칠함
        ctx.set_geolocation(G({'lat': 37.5500, 'lng': 126.9200}, acc=350)); p.click('#bLocate'); p.wait_for_timeout(400)
        out['B3_lowacc'] = foot(p)['n']
        # C. 우리 동네에서 새 칸 (집 근처 500m)
        p.clock.run_for(8000); p.wait_for_timeout(200)
        ctx.set_geolocation(G({'lat': 37.6410, 'lng': 127.0740})); p.click('#bLocate'); p.wait_for_timeout(500)
        out['C_hood'] = {'toast': txt(p, '#toast'), 'pill': txt(p, '#footPill')}
        # D. 기록으로 밝히기 (어제 다녀온 가게, 이름으로 위치 찾기)
        p.clock.run_for(8000); p.wait_for_timeout(200)
        p.fill('#talk', '어제 식자재마트에서 장보기 5천 원'); p.press('#talk', 'Enter'); p.wait_for_timeout(300)
        if p.locator('#cYes').count(): p.click('#cYes')
        p.wait_for_timeout(600)
        out['D_record'] = {'toast_now': txt(p, '#toast'), 'cells': foot(p)['n'], 'label': [v for v in foot(p)['c'].values() if v[1] == '식자재마트']}
        p.clock.run_for(9000); p.wait_for_timeout(300)
        out['D_record_later_toast'] = txt(p, '#toast')
        # E. 시트
        if vis(p, '#toast'): p.clock.run_for(8000); p.wait_for_timeout(200)
        p.click('#footPill'); p.wait_for_timeout(300)
        out['E_sheet'] = txt(p, '#sheet')
        p.screenshot(path=f'{SHOT}/foot_E_sheet.png')
        p.click('#ftSee'); p.wait_for_timeout(400)
        out['E_see'] = {'sheet_closed': not vis(p, '#sheetWrap'), 'level': p.evaluate('window.__map && window.__map.lv')}
        p.locator('#mapwrap').screenshot(path=f'{SHOT}/foot_E_hood.png')
        # F. 하루 다시 보기 일기
        p.click('#bFit'); p.wait_for_timeout(200)
        p.click('#bReplay'); p.wait_for_timeout(200); p.clock.run_for(35000); p.wait_for_timeout(400)
        out['F_diary'] = txt(p, '.diary')
        p.click('#sheetWrap', position={'x': 20, 'y': 20}); p.wait_for_timeout(300)
        # G. 끄기 / 켜기
        p.click('#footPill'); p.wait_for_timeout(250); p.click('#ftOff'); p.wait_for_timeout(300)
        out['G_off'] = {'pill': txt(p, '#footPill'), 'polys': p.evaluate('window.__polys'), 'toast': txt(p, '#toast')}
        ctx.set_geolocation(G({'lat': 37.5600, 'lng': 126.9700})); p.click('#bLocate'); p.wait_for_timeout(400)
        out['G_off_no_collect'] = foot(p)['n']
        p.click('#footPill'); p.wait_for_timeout(250); out['G_off_sheet'] = txt(p, '#sheet'); p.click('#ftOn'); p.wait_for_timeout(300)
        out['G_on'] = {'pill': txt(p, '#footPill'), 'polys': p.evaluate('window.__polys')}
        # H. 지우기
        p.click('#footPill'); p.wait_for_timeout(250); p.click('#ftDel'); p.wait_for_timeout(250)
        out['H_ask'] = txt(p, '#sheet'); p.click('#aYes'); p.wait_for_timeout(400)
        out['H_after'] = {'pill': txt(p, '#footPill'), 'foot': foot(p), 'polys': p.evaluate('window.__polys')}
        # I. 다시 열기 (지운 뒤에도 옛 기록으로 다시 칠하지 않음)
        p.reload(); p.wait_for_timeout(1500)
        out['I_reload'] = {'pill': txt(p, '#footPill'), 'cells': foot(p)['n'], 'toast': txt(p, '#toast')}
        # 백업에 들어가는지
        p.click('#bSet'); p.wait_for_timeout(300)
        out['set_note'] = txt(p, '#setNote')
        with p.expect_download() as dl: p.click('#bBackup')
        d = dl.value; path = f'{SHOT}/foot_backup.json'; d.save_as(path); out['backup_has_foot'] = 'foot' in json.load(open(path, encoding='utf-8'))
        out['errors_A_to_I'] = errs
        b.close()

        # J. 새 사용자: 첫 땅 (집에서 처음 열기), 360px
        db2 = {'settings': {**SET, 'mode': 'house'}, 'records': [], 'lines': {}}
        b, ctx, p, errs = page(pw, datetime(2026, 12, 10, 10, 0, tzinfo=KST), HOME, db2, w=360)
        p.goto(f'http://127.0.0.1:{PORT}/index.html#m=KEY'); p.wait_for_timeout(1500)
        out['J_first'] = {'toast': txt(p, '#toast'), 'pill': txt(p, '#footPill'), 'cells': (foot(p) or {}).get('n'), 'spark': vis(p, '.ftnew'), 'errors': errs}
        p.screenshot(path=f'{SHOT}/foot_J_first360.png')
        p.click('#toast button'); p.wait_for_timeout(300); out['J_sheet'] = txt(p, '#sheet')
        p.screenshot(path=f'{SHOT}/foot_J_sheet360.png')
        b.close()

        # K. 어두운 화면, 집 위치 없는 사용자
        db3 = {'settings': {**SET, 'mode': 'rest', 'home': {'name': '집', 'area': '', 'q': ''}}, 'records': [rec(9, '2026-12-08', '11:00', '식비', '국밥집', -9000, LUNCH)], 'lines': {}}
        b, ctx, p, errs = page(pw, datetime(2026, 12, 10, 11, 0, tzinfo=KST), LUNCH, db3, dark=True)
        p.goto(f'http://127.0.0.1:{PORT}/index.html#m=KEY'); p.wait_for_timeout(1500)
        out['K_nohome'] = {'pill': txt(p, '#footPill'), 'toast': txt(p, '#toast')}
        p.clock.run_for(9000); p.wait_for_timeout(200)
        p.click('#footPill'); p.wait_for_timeout(300); out['K_sheet'] = txt(p, '#sheet')
        p.screenshot(path=f'{SHOT}/foot_K_dark.png'); out['K_errors'] = errs
        b.close()

        # L. 지도 열쇠 없는 사용자: 단추 숨김, 오류 없음
        b, ctx, p, errs = page(pw, datetime(2026, 12, 10, 11, 0, tzinfo=KST), HOME, {'settings': SET, 'records': RECS, 'lines': {}})
        p.goto(f'http://127.0.0.1:{PORT}/index.html'); p.wait_for_timeout(1500)
        out['L_nomap'] = {'pill_hidden': not vis(p, '#footPill'), 'cells': (foot(p) or {}).get('n'), 'errors': errs}
        b.close()
    print(json.dumps(out, ensure_ascii=False, indent=1))
finally:
    srv.terminate()
