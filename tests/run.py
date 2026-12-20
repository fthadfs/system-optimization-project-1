#!/usr/bin/env python3
"""Rebuild the Lua variants from the same ELF and profile, then verify and time them."""
import argparse
import csv
import hashlib
import json
import os
from pathlib import Path
import random
import statistics
import struct
import subprocess
import tempfile
import time

HERE = Path(__file__).resolve().parent
INPUT = HERE / 'workload'
LUA = INPUT / 'lua'
SCRIPTS = HERE / 'scripts'
BOLT = os.getenv('BOLT', 'llvm-bolt')
BASE = ['-lite=0', '-reorder-blocks=ext-tsp', '-three-way-branch']
COMMON = ['-lua-gmatch-selector-first', '-lua-scan-shared']
FIRST = COMMON + ['-lua-shape-first']
MIDDLE = COMMON + ['-lua-middle-first']
FLAGS = {'A': [], 'B': FIRST, 'M': MIDDLE,
         'L': FIRST + ['-lua-class-map'], 'ML': MIDDLE + ['-lua-class-map']}
LONG = ('novel', 'biology', 'stations')
TAGS = ['%' + c + '+' for c in 'adAwspPDWScCgGlLuUxXzZ']
SHORT = [
    ('%!+', 'a!!b'), ('%a+', 'a!!b'), ('%p+', 'a!!b'), ('%a+', 'aa.bb'),
    ('%p+', 'x!!y?z'), ('%a*', 'A!'), ('a.b', 'a!b'), ('cat', 'cat'),
    ('%a+!+', 'a!!Z!'), ('%!+', 'a!!b.'), ('%!+', 'a!!b....'), ('%a+', 'aa.bb...'),
    ('%G+', 'AZ7! \tb'), ('%?+', 'a??b'), ('%.+', 'a..b'), ('%a+', ''),
    ('%d+', ''), ('%a+', 'a'), ('%a+', '!'), ('%a+', '!!!!'), ('%a+', 'aaaa'),
    ('%a+', 'a!'), ('%d+', '7'), ('%p+', '!'), ('%s+', ' '), ('%Z+', 'a'),
    ('%z+', 'a'), ('%w+', 'Aa'), ('%q+', 'a!!b'), ('xa+', 'xa'), ('%a+', 'a!a!a!a!')
]
QUICK = [(x, '%a+') for x in LONG] + [('a!!b', '%a+'), ('a!!b', '%!+'),
         ('a??b', '%?+'), ('a..b', '%.+'), ('cat', 'cat'), ('stations', '%a*')]


def require(ok, what):
    if not ok:
        raise RuntimeError(what)


def audit(exe, version):
    """Check the ELF code against the report build; look for all 256 entries in read-only data."""
    raw = exe.read_bytes()
    off = struct.unpack_from('<Q', raw, 40)[0]
    size, n, idx = struct.unpack_from('<HHH', raw, 58)
    sh = [struct.unpack_from('<IIQQQQIIQQ', raw, off + i*size) for i in range(n)]
    sections = {}
    for h in sh:
        start = sh[idx][4] + h[0]
        sections[raw[start:raw.index(b'\0', start)]] = h
    code = sections[b'.text']
    digest = hashlib.sha256(raw[code[4]:code[4]+code[5]]).hexdigest()
    expected = json.loads((HERE/'text-digests.json').read_text())[version]
    require(digest == expected, f'{version}: unexpected .text digest {digest}')
    if version in ('L', 'ML'):
        table = [0]*256
        for ch, mask in zip('acdglpsuwxz', [1024, 2, 2048, 32768, 512, 4, 8192, 256, 8, 4096, 16]):
            table[ord(ch)] = mask * 65537
            table[ord(ch.upper())] = mask
        data = sections[b'.rodata']
        require(data[2] & 3 == 2 and struct.pack('<256I', *table) in raw[data[4]:data[4]+data[5]],
                f'{version}: invalid read-only class table')
    print(f'{version}: .text {code[5]} bytes, matches report build')


def rewrite(work, out, versions):
    print(subprocess.check_output([BOLT, '--version'], text=True).split('Registered Targets')[0].strip())
    for v in versions:
        exe = work/v
        cmd = [BOLT, LUA, '-data='+str(INPUT/'profile.fdata'), *BASE, *FLAGS[v], '-o', exe]
        log = out/(v+'.log')
        with log.open('w') as f:
            proc = subprocess.run(cmd, stdout=f, stderr=subprocess.STDOUT, timeout=180)
        info = log.read_text()
        require(proc.returncode == 0, info[-3000:])
        require(('LUA-ALPHA changed: classes=22 loops=1' in info) == (v!='A'), info[-3000:])
        require(('LUA-CLASS-MAP: 256 entries, 1024 bytes' in info) == (v in ('L','ML')), info[-3000:])
        print(v, ' '.join(FLAGS[v]) or 'baseline (new options OFF)')
        for line in info.splitlines():
            if line.startswith('LUA-'):
                print('  '+line)
        audit(exe, v)


def tasks():
    tests = {}
    for p,s in SHORT:
        tests[s,p] = ['create_or_use.lua','scan',p,s,'300000' if s=='x!!y?z' else '80000']
    for x in LONG:
        patterns = TAGS if x=='novel' else ['%a+','%d+','%A+','%w+','%s+']
        for p in patterns + ['%a+!+','%a*','%!+']:
            tests[x,p] = ['task.lua',x,p,'frequency'] if p=='%a+' else ['multi_task.lua','count',p,x]
    require(len(tests)==72, 'missing test cases')
    return tests


def run(exe, cmd):
    val = subprocess.check_output([exe,*cmd], cwd=INPUT, timeout=60)
    # Only the last field of this script is a timer.
    return val.rsplit(b'\t',1)[0] if cmd[0].endswith('create_or_use.lua') else val


def verify(work, versions, tests):
    def check(cmd):
        original = run(LUA,cmd)
        for v in versions:
            require(run(work/v,cmd)==original, f'{v}: output differs from original for {cmd}')
        return original
    for name,count in [('cases_lazy',18512),('classes',1904),('reject',878)]:
        result = check([str(SCRIPTS/(name+'.lua'))])
        require(str(count).encode() in result[-60:], f'incomplete: {name}')
        print(f'PASS {name}: {count}')
    answers = {}
    for (s,p),cmd in tests.items():
        if s in LONG:
            check(cmd[:-1]+['full'] if p=='%a+' else [cmd[0],'all',p,s])
        else:
            check(['-e','local s,p='+json.dumps(s)+','+json.dumps(p)+
                   '; for a in s:gmatch(p) do io.write(#a,":",a) end'])
        answers[s,p] = check(cmd)
    print('PASS all outputs match original Lua:',len(tests),'tasks')
    return answers


def measure(work, out, tests, answers, full):
    versions = ['A','B','M','L','ML','C'] if full else ['A','L']
    refs = [(v,'A') for v in versions if v!='A']
    if full:
        refs.extend([('L','B'),('ML','M'),('ML','L')])
    rounds = [1920,1921] if full else [1920]
    offsets = [0,1,5,2,4,3] if full else [0,1]
    groups = 24 if full else 6
    rows = {k:[] for k in tests}
    with (out/'times.csv').open('w',newline='') as f:
        w = csv.writer(f)
        w.writerow(['text','pattern','round','group','position','version','ns'])
        for rnd,seed in enumerate(rounds,1):
            rng = random.Random(seed)
            for start in range(0,groups,len(versions)):
                orders = {}
                for k in tests:
                    perm = versions.copy()
                    rng.shuffle(perm)
                    orders[k] = [[perm[(j+i)%len(perm)] for i in offsets] for j in range(len(perm))]
                    rng.shuffle(orders[k])
                for i in range(len(versions)):
                    keys = list(tests)
                    rng.shuffle(keys)
                    for k in keys:
                        row = {}
                        for pos,v in enumerate(orders[k][i],1):
                            exe = work/('A' if v=='C' else v)
                            begin = time.perf_counter_ns()
                            result = run(exe,tests[k])
                            row[v] = time.perf_counter_ns()-begin
                            require(result==answers[k], f'timing output mismatch: {v} {k}')
                            w.writerow([*k,rnd,start+i+1,pos,v,row[v]])
                        rows[k].append(row)
                print(f'Round {rnd}: {start+len(versions)}/{groups} groups')
                f.flush()
    med = statistics.median
    print('L vs A | positive = less elapsed time | wins/pairs | text pattern')
    with (out/'summary.csv').open('w',newline='') as f:
        w = csv.writer(f)
        w.writerow(['text','pattern','target','test','ref','pairs','wins','ref_ms','test_ms',
                    'paired_median_pct','round1_pct','round2_pct'])
        for (s,p),data in rows.items():
            for test,ref in refs:
                diff = [100*(1-r[test]/r[ref]) for r in data]
                wins = sum(x>0 for x in diff)
                w.writerow([s,p,int(p in TAGS),test,ref,len(diff),wins,
                            med(r[ref] for r in data)/1e6,med(r[test] for r in data)/1e6,
                            med(diff),med(diff[:groups]),med(diff[groups:]) if full else ''])
                if test=='L' and ref=='A':
                    print(f'{med(diff):+7.2f}%   {wins:2}/{len(diff)}   {s!r} {p}')


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('mode',nargs='?',choices=['quick','check','full'],default='quick')
    parser.add_argument('--out',type=Path,default=Path('/tmp/results'))
    args = parser.parse_args()
    args.out.mkdir(parents=True,exist_ok=True)
    os.environ['LC_ALL'] = 'C'
    cpu = min(os.sched_getaffinity(0))
    os.sched_setaffinity(0,{cpu})
    print('Mode:',args.mode,'CPU:',cpu)
    versions = ['A','L'] if args.mode=='quick' else list(FLAGS)
    tests = tasks()
    if args.mode=='quick':
        tests = {k:tests[k] for k in QUICK}
    for cmd in tests.values():
        cmd[0] = str(SCRIPTS/cmd[0])
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp)
        rewrite(work,args.out,versions)
        answers = verify(work,versions,tests)
        if args.mode!='check':
            measure(work,args.out,tests,answers,args.mode=='full')
    print('PASS: rewrite and correctness checks. Timing is descriptive. Results:',args.out)


if __name__=='__main__':
    main()
