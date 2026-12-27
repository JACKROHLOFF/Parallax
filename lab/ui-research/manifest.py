# Writes manifest.json from the tests here and the ui-*.md files of the shared bug report. Usage: python3 manifest.py DIR_OF_BUGS
import json,re,sys
from pathlib import Path
here=Path(__file__).parent; bugs=[]
for f in sorted(Path(sys.argv[1]).glob('ui-*.md')):
    t=f.read_text(); m=dict(re.findall(r'^(\w+): *(.*)$',t.split('---')[1],re.M))
    bugs.append({'bug':f.stem,'title':m.get('title'),'apps':int(m['apps']) if m.get('apps','').isdigit() else None,'counted':m.get('counted'),'certainty':m.get('certainty'),'how':'read in source, not run','status':m.get('status'),'needs':m.get('needs'),'duplicates':m.get('duplicates') or None,'tests':sorted(set(re.findall(r'(appkit-[\w-]+\.m)`',t.split('## Reproduce')[1].split('## Affected')[0])))})
tests=[{'test':f.name,'about':re.sub(r'^// guest test: ','',f.read_text().split('\n')[0]),'needs':(re.search(r'NEEDS WINDOWS: ([^\n]*)',f.read_text()) or [0,''])[1],'compiled':'x86_64, against Darling\'s headers','run_in_darling':False,'run_on_macos':False} for f in sorted((here/'tests').glob('*.m'))]
(here/'manifest.json').write_text(json.dumps({'area':'ui','base':'66300ecc','surveyed_apps':219,'exit_codes':{'0':'all checks passed','1':'a check failed','77':'skipped, the first line says why'},'bugs':sorted(bugs,key=lambda b:-(b['apps'] or 0)),'tests':tests},indent=1,ensure_ascii=False)+'\n')
print(len(bugs),'bugs',len(tests),'tests'); missing={t for b in bugs for t in b['tests']}-{t['test'] for t in tests}
if missing: print('tests named in bugs that are not here (they may be in cocotron/tests):',*sorted(missing))
