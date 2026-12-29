"""Check that files meant for git carry no Japanese script text; copy the English script next to a plain ID list.
Usage: python tools/strip_jp.py   -> work/translation/en/script.en.json is rewritten with IDs and English only."""
import json, os, re, sys
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); JP = re.compile('[\u3040-\u30ff\u4e00-\u9fff]')
p = os.path.join(R, 'work', 'translation', 'en', 'script.en.json'); d = json.load(open(p, encoding='utf-8'))
bad = [k for k, v in d.items() if JP.search(v)]
if bad: sys.exit(f'Japanese text in {bad}')
json.dump(d, open(p, 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1); print(len(d), 'records, no Japanese text')
