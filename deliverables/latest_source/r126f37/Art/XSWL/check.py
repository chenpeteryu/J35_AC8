from pathlib import Path
import hashlib,sys
r=Path(__file__).resolve().parent
def sha(f):return hashlib.sha256(f.read_bytes()).hexdigest()
for line in (r/'SHA256SUMS.txt').read_text().splitlines():
 h,n=line.split('  ',1)
 if sha(r/n)!=h:sys.exit('Changed input: '+n)
print('Originals verified')
if '--return' in sys.argv:
 out=r/'OUTPUT'
 for d in ['source','preview']:
  if not any(f.is_file() and f.stat().st_size for f in (out/d).rglob('*')):sys.exit('Missing '+d)
 if not (out/'NOTES.md').is_file():sys.exit('Missing NOTES.md')
 files=[f for f in sorted(out.rglob('*')) if f.is_file() and f!=out/'SHA256SUMS.txt']
 if any(f.suffix.lower() in ['.dll','.exe','.pak','.utoc','.ucas','.lua'] for f in files):sys.exit('Runtime files in art submission')
 (out/'SHA256SUMS.txt').write_text(''.join(sha(f)+'  '+f.relative_to(out).as_posix()+'\n' for f in files),encoding='utf8')
 print('Return structure OK',len(files))
