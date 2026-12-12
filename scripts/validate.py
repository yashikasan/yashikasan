from pathlib import Path
from datetime import date
import re,xml.etree.ElementTree as ET
from telemetry import streaks
root=Path(__file__).resolve().parents[1]
readme=(root/'README.md').read_text(encoding='utf-8')
for path in re.findall(r'src="(assets/[^"?]+)',readme):
    assert (root/path).is_file(),path
for path in (root/'assets').glob('*.svg'):
    ET.parse(path)
    data=path.read_text(encoding='utf-8')
    assert '<script' not in data and '<foreignObject' not in data
assert '<script' not in readme and 'style=' not in readme.replace('style=flat-square','')
def days(values):return [{'date':f'2026-12-{i+1:02d}','contributionCount':v} for i,v in enumerate(values)]
assert streaks(days([1,1,0]),date(2026,12,3))==(2,2)
assert streaks(days([1,0,1]),date(2026,12,3))==(1,1)
assert streaks(days([0,0,0]),date(2026,12,3))==(0,0)
assert streaks(days([1,1,1]),date(2026,12,3))==(3,3)
assert streaks(days([1,1,0]),date(2026,12,4))==(0,2)
print('PASS: local README image references, SVG parsing, safe markup, five streak edge cases.')
