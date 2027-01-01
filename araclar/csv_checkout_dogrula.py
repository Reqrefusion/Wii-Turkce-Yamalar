"""Detect Git EOL filters that alter literal line breaks inside translation fields.

Read-only; compares canonical committed bytes, checkout-filtered bytes, and
working copies. Byte differences in working copies are reported separately, never rewritten.
Native UTF-16BE patch CSVs must also be byte-exact.
"""
from pathlib import Path
import argparse,csv,io,subprocess
ROOT=Path(__file__).resolve().parents[1]
def git(*args):
    return subprocess.check_output(['git','-c','core.quotepath=false',*args],cwd=ROOT)
def parsed(raw):
    return list(csv.reader(io.StringIO(raw.decode('utf-8-sig'),newline='')))
def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('--game',action='append',default=[],help='ID6; repeat for several games')
    args=ap.parse_args()
    paths=git('ls-tree','-r','--name-only','-z','HEAD').decode('utf-8').split('\0')
    counts={'files':0,'literal_fields_changed':0,'native_binary_changed':0,'worktree_byte_difference':0,'bad_filter':0}
    matched=set()
    for rel in paths:
        if not rel.endswith('.csv') or not ('/ceviri/' in rel or '/yama/' in rel):continue
        if args.game and not any('['+v+']' in rel for v in args.game):continue
        matched.update(v for v in args.game if '['+v+']' in rel)
        blob=git('cat-file','-p','HEAD:'+rel); filtered=git('cat-file','--filters','HEAD:'+rel)
        counts['files']+=1
        p=ROOT/rel
        if not p.is_file():
            counts['bad_filter']+=1
            print('MISSING_CSV',rel)
        elif p.read_bytes()!=filtered:
            counts['worktree_byte_difference']+=1
            print('WORKTREE_DIFF',rel)
        if '/yama/' in rel and blob[:2] in (b'\xfe\xff',b'\xff\xfe'):
            if blob!=filtered:counts['native_binary_changed']+=1;print('NATIVE_BINARY_CHANGED',rel)
        elif '/ceviri/' in rel:
            try:
                a,b=parsed(blob),parsed(filtered)
            except (UnicodeError,csv.Error):
                if blob!=filtered:counts['bad_filter']+=1;print('UNPARSEABLE_FILTER',rel)
                continue
            n=sum(x!=y for x,y in zip(a,b))+abs(len(a)-len(b))
            if n:
                counts['literal_fields_changed']+=n
                counts['bad_filter']+=1
                print('NATIVE_FIELDS_CHANGED',n,rel)
    for missing in sorted(set(args.game)-matched):
        print('NO_CSV',missing)
        counts['bad_filter']+=1
    if not counts['files'] and not args.game:
        print('NO_CSV')
        counts['bad_filter']+=1
    print(counts)
    return 1 if counts['bad_filter'] or counts['native_binary_changed'] else 0
if __name__=='__main__':raise SystemExit(main())
