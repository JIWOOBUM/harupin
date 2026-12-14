import sys
F = '/home/claude/hp_pub/site/index.html'
class P:
    def __init__(self):
        self.s = open(F, encoding='utf-8').read(); self.n = 0
    def r(self, old, new, count=1):
        c = self.s.count(old)
        if c != count:
            raise SystemExit(f'!! 찾은 횟수 {c} (기대 {count}): {old[:90]!r}')
        self.s = self.s.replace(old, new); self.n += 1
    def save(self):
        open(F, 'w', encoding='utf-8').write(self.s); print('ok', self.n, 'edits,', len(self.s.encode()), 'bytes')
