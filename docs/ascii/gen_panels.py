import pyfiglet, os

root = os.path.dirname(os.path.abspath(__file__))
raw = open(os.path.join(root, 'art_raw.txt'), encoding='utf-8').read().splitlines()

panels = []
cur = None
for line in raw:
    if line.startswith('## '):
        cur = {'title': line[3:].strip(), 'lines': []}
        panels.append(cur)
    elif cur is not None:
        cur['lines'].append(line)

for p in panels:
    while p['lines'] and p['lines'][-1] == '':
        p['lines'].pop()

PAD = 2
widths = [len(p['title']) + 2 for p in panels]
for p in panels:
    for l in p['lines']:
        if l != '---':
            widths.append(len(l) + PAD * 2)
inner = max(widths)

def frame(p):
    t = ' ' + p['title'] + ' '
    out = ['\u256d' + t + '\u2500' * (inner - len(t)) + '\u256e']
    for l in p['lines']:
        if l == '---':
            out.append('\u251c' + '\u2500' * inner + '\u2524')
        else:
            body = ' ' * PAD + l
            out.append('\u2502' + body + ' ' * (inner - len(body)) + '\u2502')
    out.append('\u2570' + '\u2500' * inner + '\u256f')
    return '\n'.join(out)

banner = pyfiglet.figlet_format('hackerphone', font='slant')
res = banner + '\n' + '\n\n'.join(frame(p) for p in panels) + '\n'
open(os.path.join(root, 'showcase.txt'), 'w', encoding='utf-8').write(res)
print(res)
