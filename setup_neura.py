#!/usr/bin/env python3
"""NeuraWorkers Universal Setup v2. Run: python setup_neura.py [--dry-run] [--target-dir DIR] [--health-check] [--self-heal] [--force] [--platform P] [--verbose]"""
from __future__ import annotations
import argparse, atexit, hashlib, json, os, shutil, signal, sys, time
from contextlib import contextmanager
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional, Tuple

VERSION, MIN_PYTHON = "2.0.1", (3, 8)
LOCK_DIR, LOCK_TIMEOUT, AGENTS_MD_LIMIT = ".neura-setup.lock", 3600, 32000
CORE_WORKERS = ["ATHENA","THEMIS","MNEMOSYNE","HERMES","ARGUS","AEGIS","SOLON","HARMONIA","APATE","NEMESIS","URANIA","CLOTHO","ALETHEIA","TERPSICHORE","MOMUS","CHRONOS"]
EXTENDED_WORKERS = ["SEMA","LEXIS","PRAGMA","ONTOS","TESTIS","INTEGRA","FUZZ","BENCH","MUTANT","COVER","DEPLOY","CONFIG","SCALE","MONITOR","BACKUP","FAIL","PIXEL","AUDIO","MATCH","STABLE","CONSIST","ACCESS","FLOW","ERROR","LOCAL","PERF"]
ALL_WORKERS = CORE_WORKERS + EXTENDED_WORKERS
BASE_DIRS = ["NeuraWorkers/docs/handoffs","NeuraWorkers/docs/design","NeuraWorkers/docs/build","NeuraWorkers/docs/protocols","NeuraWorkers/docs/critique","NeuraWorkers/docs/verification","NeuraWorkers/scripts","NeuraWorkers/logs"]
PROTECTED = ["NeuraWorkers/setup_neura.py","NeuraWorkers/templates/","NeuraWorkers/v4plus/"]
PLATFORMS: List[tuple[str,str,list[str],float]] = [("codex","AGENTS.md",[".codex/","AGENTS.md"],0.95),("cursor",".cursorrules",[".cursorrules",".cursor/rules/"],0.90),("claude","CLAUDE.md",["CLAUDE.md",".claude/CLAUDE.md"],0.95),("kimi",".kimi/config.json",[".kimi/config.json",".kimi/"],0.95),("vscode",".github/copilot-instructions.md",[".github/copilot-instructions.md"],0.85),("generic","AGENTS.md",["AGENTS.md"],0.70)]
NW_NAMES = ["NeuroWorkers", "NeuraWorkers","neura","NEURAWORKERS","neura-workers","NeuraCore","neura-core",".neura",".NeuraWorkers"]

@dataclass
class PlatRes: primary:str;confidence:float;all:dict=field(default_factory=dict);warn:list=field(default_factory=list)
@dataclass
class HcRes: ok:bool;miss_d:list=field(default_factory=list);miss_f:list=field(default_factory=list);zero:list=field(default_factory=list);score:float=0.0;summary:str=""
@dataclass
class Op: action:str;path:Path;content:str="";src:Optional[Path]=None;reason:str=""
@dataclass
class Ctx: target:Path;nw:Path;tpl:Path;plat:str;workers:list;dry:bool=False;force:bool=False;verbose:bool=False

AGENTS_HEADER = """# Neura Core Rules
> v{version} | {plat} | {wc} workers | Full spec: NeuraWorkers/README.md

## 3-RING ARCHITECTURE
Ring 1 BUILD+CHECK: ATHENA,THEMIS,MNEMOSYNE,HERMES,ARGUS,AEGIS,SOLON,HARMONIA — Build, verify, validate
Ring 2 ADVERSARIAL: APATE,NEMESIS — Attack, red-team, find holes
Ring 3 VISION+META: URANIA,CLOTHO,ALETHEIA,TERPSICHORE,MOMUS,CHRONOS — Fidelity, UX, coherence
Extended: SEMA,LEXIS,PRAGMA,ONTOS,CHRONOS-EXT,TESTIS,INTEGRA,FUZZ,BENCH,MUTANT,COVER,DEPLOY,CONFIG,SCALE,MONITOR,BACKUP,FAIL,PIXEL,AUDIO,MATCH,STABLE,CONSIST,ACCESS,FLOW,ERROR,LOCAL,PERF

## WORKER ACTIVATION
"Be <WORKER>, check your inbox" → reads INBOX.md, executes, writes OUTPUT.md
Every worker has INBOX.md (instructions), OUTPUT.md (results), HISTORY.md (log)

## 8 HARD BLOCKS (never violate)
1. NEVER modify setup_neura.py, templates/, or scripts/ (PROTECTED)
2. NEVER write .ai-rules.md — always AGENTS.md (all platforms read it)
3. NEVER delete existing OUTPUT.md or HISTORY.md (user data sacred)
4. NEVER skip evidence standard (assumptions require justification)
5. NEVER run untrusted code without sandbox review
6. NEVER merge without all Ring-1 checks passing
7. NEVER ignore override: DESIGNER > COORDINATOR > ATHENA
8. NEVER exceed AGENTS.md 32KB — reference full spec in NeuraWorkers/

## 3-LEVEL OVERRIDE
Level 1 DESIGNER → architecture | Level 2 COORDINATOR → sequencing | Level 3 ATHENA → execution
Higher wins. Document in HISTORY.md.

## EVIDENCE STANDARD
Every claim needs source+line+quote or test result. Mark unverified [FABLE?]. List assumptions. Escalate to Ring-3 if uncertain.

## ANTI-FABLE REPLAY
State what you know (evidence), infer (assumptions), don't know (gaps). Never fabricate file contents or test results.

## TOOLING REFERENCE
assess_existing_system.py score | check_behavior.py behavioral tests | check_complexity.py cyclomatic | check_contract_coverage.py interface scan | check_security.py audit | clutter_guard.py structure | health_check.py full health | run_packet_tests.py integration

## BOUNDARIES & SECURITY
Read: codebase (.gitignore) | Write: non-protected (with backup) | Execute: NeuraWorkers/scripts/* only | Network: none
---
Generated {date} by setup_neura.py v{version}
"""

def detect_plat(target:Path, force:str|None=None)->PlatRes:
    if force: return PlatRes(force,1.0)
    d,w={},[]
    for name,_,inds,conf in PLATFORMS:
        sc=0.0
        for i in inds:
            p=target/i
            if p.exists():
                if p.is_file() and p.stat().st_size<10: sc=max(sc,0.3);w.append(f"{i} empty")
                else: sc=max(sc,conf)
        if sc>0: d[name]=sc
    if not d: return PlatRes("generic",0.0,{},["No platform detected — AGENTS.md fallback"])
    pm=max(d,key=d.get); return PlatRes(pm,d[pm],d,w)

def find_nw(start:Path,depth:int=3)->Path|None:
    for n in NW_NAMES:
        p=start/n;
        if p.is_dir() and _is_nw(p): return p.resolve()
    for d in range(1,depth+1):
        for n in NW_NAMES:
            for m in start.glob("/".join(["*"]*d)+f"/{n}"):
                if m.is_dir() and _is_nw(m): return m.resolve()
    for d in range(depth+1):
        paths=[start] if d==0 else [p for p in start.glob("/".join(["*"]*d)) if p.is_dir()]
        for sp in paths:
            try:
                for it in sp.iterdir():
                    if it.is_dir() and it.name not in NW_NAMES and _is_nw(it): return it.resolve()
            except PermissionError: pass
    cur=start
    for _ in range(3):
        pa=cur.parent
        if pa==cur: break
        for n in NW_NAMES:
            p=pa/n
            if p.is_dir() and _is_nw(p): return p.resolve()
        cur=pa
    return None

def _is_nw(p:Path)->bool:
    score=sum([(p/"setup_neura.py").is_file(),(p/"docs/handoffs").is_dir(),(p/"templates").is_dir(),(p/"scripts").is_dir(),(p/"docs/protocols").is_dir(),len(list((p/"docs/handoffs").glob("*/INBOX.md")))>0 if (p/"docs/handoffs").is_dir() else False])
    return score>=2

@contextmanager
def lock(target:Path):
    lp=target/LOCK_DIR; pid=os.getpid()
    if lp.exists():
        info=lp/"info.json"
        if info.exists():
            try:
                old=json.loads(info.read_text())
                if time.time()-old.get("time",0)>LOCK_TIMEOUT: shutil.rmtree(lp)
                else:
                    try: os.kill(old.get("pid",0),0); raise SystemExit(f"Lock held by PID {old['pid']}")
                    except (OSError,ProcessLookupError): shutil.rmtree(lp)
            except (json.JSONDecodeError,KeyError): shutil.rmtree(lp)
        else: shutil.rmtree(lp)
    lp.mkdir(parents=True); (lp/"info.json").write_text(json.dumps({"pid":pid,"time":time.time(),"v":VERSION}))
    def _c():
        try:
            if lp.exists(): shutil.rmtree(lp)
        except: pass
    atexit.register(_c)
    for s in(signal.SIGTERM,signal.SIGINT): signal.signal(s,lambda s,f:(_c(),sys.exit(128+s)))
    try: yield
    finally: _c()

def validate(ctx:Ctx)->list[str]:
    e=[]
    if sys.version_info<MIN_PYTHON: e.append(f"Python {MIN_PYTHON[0]}.{MIN_PYTHON[1]}+ required")
    try: t=ctx.target/f".nw-t-{os.getpid()}";t.touch();t.unlink()
    except OSError as ex: e.append(f"Not writable: {ex}")
    if not ctx.tpl.is_dir(): e.append(f"No templates: {ctx.tpl}")
    iv=[w for w in ctx.workers if w not in ALL_WORKERS]
    if iv: e.append(f"Bad workers: {iv}")
    if ctx.plat not in [p[0] for p in PLATFORMS]: e.append(f"Bad platform: {ctx.plat}")
    est=len(ctx.workers)*500*1024+2*1024*1024
    try:
        st=os.statvfs(ctx.target)
        if st.f_frsize*st.f_bavail<est: e.append("Disk full")
    except OSError: pass
    return e

def plan_ops(ctx:Ctx)->list[Op]:
    ops=[]; nw=ctx.nw; tpl=ctx.tpl
    for d in BASE_DIRS: ops.append(Op("mkdir",ctx.target/d,reason=f"dir:{d}"))
    for w in ctx.workers: ops.append(Op("mkdir",nw/"docs/handoffs"/w,reason=f"w:{w}"))
    td=tpl/"handoffs"
    for w in ctx.workers:
        d=nw/"docs/handoffs"/w; ip=td/f"{w}-INBOX.md" if td.is_dir() else None
        if ip and ip.exists(): ops.append(Op("copy",d/"INBOX.md",src=ip,reason=f"{w} inbox"))
        else: ops.append(Op("write",d/"INBOX.md",content=f"# INBOX — {w}\n\n## Status\nPENDING\n\n## Instructions\n[Coordinator fills]\n",reason=f"{w} inbox(gen)"))
        ops.append(Op("wim",d/"OUTPUT.md",content=f"# OUTPUT — {w}\n\n[Results]\n",reason=f"{w} out"))
        ops.append(Op("wim",d/"HISTORY.md",content=f"# HISTORY — {w}\n\n[Log]\n",reason=f"{w} hist"))
    ss=Path(__file__).parent/"scripts"; sd=nw/"scripts"
    if ss.is_dir() and ss.resolve()!=sd.resolve():
        for f in ss.iterdir():
            if f.is_file(): ops.append(Op("copy",sd/f.name,src=f,reason=f"scr:{f.name}"))
    ps=tpl/"protocols"; pd=nw/"docs/protocols"
    if ps.is_dir():
        for f in ps.iterdir():
            if f.is_file(): ops.append(Op("copy",pd/f.name,src=f,reason=f"proto:{f.name}"))
    rules=AGENTS_HEADER.format(version=VERSION,plat=ctx.plat,wc=len(ctx.workers),date=datetime.now().isoformat())
    ops.append(Op("wagents",ctx.target/"AGENTS.md",content=rules,reason=f"AGENTS.md ({ctx.plat})"))
    for n,sub in [("BUILD-PROGRESS.md","build"),("DESIGN-PROGRESS.md","design")]:
        ops.append(Op("wim",nw/"docs"/sub/n,content=f"# {n.replace('.md','')}\n\nStarted: {datetime.now().isoformat()}\n\n## Tasks\n- [x] Setup\n",reason=f"prog:{n}"))
    ops.append(Op("widx",nw/"docs/handoffs/INDEX.md",reason="index"))
    ops.append(Op("write",ctx.target/"START-HERE.md",content="# START HERE\n\n1. Open AGENTS.md\n2. Say: **'Be ATHENA, check your inbox'**\n3. Run `python NeuraWorkers/scripts/assess_existing_system.py`\n\nSee NeuraWorkers/docs/handoffs/INDEX.md\n",reason="start"))
    return ops

def exec_ops(ops:list[Op],ctx:Ctx)->Tuple[int,int,int]:
    a=u=p=0
    for op in ops:
        if ctx.dry: print(f"  [DRY] {op.action:12} {op.path}"); continue
        try:
            r=_do(op,ctx)
            if r=="a": a+=1
            elif r=="u": u+=1
            elif r=="p": p+=1
        except Exception as e: print(f"  [WARN] {op.action:12} {op.path}: {e}")
    return a,u,p

def _do(op:Op,ctx:Ctx)->str:
    if _prot(op.path): return "s"
    if op.action!="mkdir": op.path.parent.mkdir(parents=True,exist_ok=True)
    if op.action=="mkdir":
        if op.path.exists(): return "p"
        op.path.mkdir(parents=True,exist_ok=True); return "a"
    if op.action=="copy":
        if not op.src or not op.src.exists(): return "s"
        if not op.path.exists(): shutil.copy2(op.src,op.path); return "a"
        if _hash(op.src)!=_hash(op.path): _bak(op.path); shutil.copy2(op.src,op.path); return "u"
        return "p"
    if op.action=="write":
        if not op.path.exists(): op.path.write_text(op.content); return "a"
        if op.path.read_text()!=op.content: _bak(op.path); op.path.write_text(op.content); return "u"
        return "p"
    if op.action in("wim","write_if_missing"):
        if not op.path.exists(): op.path.write_text(op.content); return "a"
        return "p"
    if op.action=="wagents": return _wagents(op.path,op.content,ctx.force)
    if op.action=="widx":
        c=_idx(ctx.workers)
        if not op.path.exists(): op.path.write_text(c); return "a"
        if op.path.read_text()!=c: _bak(op.path); op.path.write_text(c); return "u"
        return "p"
    return "s"

def _wagents(p:Path,rules:str,force:bool)->str:
    mk="## NEURA CORE RULES"
    if not p.exists(): p.write_text(rules); return "a"
    ex=p.read_text()
    if mk in ex:
        i=ex.find(mk); uc=ex[:i].rstrip()+"\n\n"+rules[rules.find(mk):]
    else: uc=ex.rstrip()+"\n\n---\n\n"+rules
    if len(uc.encode("utf-8"))>AGENTS_MD_LIMIT:
        rs=uc.find(mk); up=uc[:rs].rstrip(); av=AGENTS_MD_LIMIT-len(up.encode("utf-8"))-50
        if av<500: uc=up+"\n\n---\n\n## NEURA CORE RULES\n\n**Truncated for 32KB.** See NeuraWorkers/README.md\n"
        else: uc=up+"\n\n---\n\n"+rules[:av]
    if ex==uc: return "p"
    _bak(p); p.write_text(uc); return "u"

def _idx(ws:list[str])->str:
    l=["# Handoff Index","",f"Total: {len(ws)}"]
    c=[w for w in ws if w in CORE_WORKERS]; e=[w for w in ws if w in EXTENDED_WORKERS]
    if c: l.extend(["","## Core"]+[f"- [{w}](./{w}/INBOX.md)" for w in c])
    if e: l.extend(["","## Extended"]+[f"- [{w}](./{w}/INBOX.md)" for w in e])
    l.append(""); return "\n".join(l)

def _hash(p:Path)->str|None:
    return hashlib.sha256(p.read_bytes()).hexdigest() if p.exists() else None

def _bak(p:Path)->None:
    if p.exists(): shutil.copy2(p,p.with_suffix(p.suffix+f".bak.{datetime.now():%Y%m%d%H%M%S}"))

def _prot(p:Path)->bool:
    t=p.resolve() if p.is_absolute() else (Path.cwd()/p).resolve()
    for pr in PROTECTED:
        rp=(Path.cwd()/pr).resolve()
        if t==rp: return True
        if pr.endswith("/") and str(t).startswith(str(rp)): return True
    return False

def health(ctx:Ctx)->HcRes:
    nw=ctx.nw; md,mf,zb=[],[],[]
    for d in BASE_DIRS:
        dp=ctx.target/d
        if not dp.is_dir(): md.append(dp)
    for w in ctx.workers:
        wp=nw/"docs/handoffs"/w
        for fn in("INBOX.md","OUTPUT.md","HISTORY.md"):
            fp=wp/fn
            if not fp.exists(): mf.append(fp)
            elif fp.stat().st_size==0: zb.append(fp)
    ag=ctx.target/"AGENTS.md"
    if not ag.exists(): mf.append(ag)
    elif ag.stat().st_size==0: zb.append(ag)
    sd=nw/"scripts"
    if sd.is_dir():
        for f in sd.iterdir():
            if f.is_file() and f.stat().st_size==0: zb.append(f)
    for sd in [nw/"scripts",nw/"docs/protocols"]:
        if not sd.is_dir() and sd not in md: md.append(sd)
    tot=len(md)+len(mf)+len(zb); mx=len(BASE_DIRS)+len(ctx.workers)*3+7
    sc=max(0.0,1.0-tot/mx) if mx else 1.0
    ok=tot==0
    sm=f"{'HEALTHY' if ok else 'DEGRADED'} ({sc:.0%}) — {len(md)} miss-d, {len(mf)} miss-f, {len(zb)} zero-b"
    return HcRes(ok=ok,miss_d=md,miss_f=mf,zero=zb,score=sc,summary=sm)

CONTENT_MARKERS={"INBOX.md":"## Status","OUTPUT.md":"# OUTPUT","HISTORY.md":"# HISTORY","BUILD-PROGRESS.md":"## Tasks","DESIGN-PROGRESS.md":"## Tasks","AGENTS.md":"Neura Core Rules"}

def _corrupted(fp:Path)->bool:
    if not fp.exists() or fp.stat().st_size==0: return False
    mk=CONTENT_MARKERS.get(fp.name)
    if not mk: return False
    try: return mk not in fp.read_text()
    except: return True

def heal(ctx:Ctx,check_content:bool=True)->list[Op]:
    hc=health(ctx); ops=[]
    for dp in hc.miss_d: ops.append(Op("mkdir",dp,reason="fix:miss-dir"))
    for fp in hc.miss_f+hc.zero:
        w=fp.parent.name if fp.parent.name in ALL_WORKERS else ""
        if "INBOX.md" in str(fp): ops.append(Op("write",fp,content=f"# INBOX — {w}\n\n## Status\nPENDING\n\n## Instructions\n[Coordinator fills]\n",reason=f"fix:{w} inbox"))
        elif "OUTPUT.md" in str(fp): ops.append(Op("write",fp,content=f"# OUTPUT — {w}\n\n[Results]\n",reason=f"fix:{w} out"))
        elif "HISTORY.md" in str(fp): ops.append(Op("write",fp,content=f"# HISTORY — {w}\n\n[Log]\n",reason=f"fix:{w} hist"))
        elif fp.name=="AGENTS.md": ops.append(Op("wagents",fp,content=AGENTS_HEADER.format(version=VERSION,plat=ctx.plat,wc=len(ctx.workers),date=datetime.now().isoformat()),reason="fix:agents"))
        else: ops.append(Op("write",fp,content="# [Recovered]\n",reason=f"fix:{fp.name}"))
    if check_content:
        nw=ctx.nw; bad=[]
        for w in ctx.workers:
            wp=nw/"docs/handoffs"/w
            for fn,mk in CONTENT_MARKERS.items():
                fp=wp/fn
                if _corrupted(fp): bad.append((fp,w,fn))
        for fp,w,fn in bad:
            if not ctx.dry: _bak(fp)
            if fn=="INBOX.md": ops.append(Op("write",fp,content=f"# INBOX — {w}\n\n## Status\nPENDING\n\n## Instructions\n[Coordinator fills]\n",reason=f"fix-corrupt:{w} inbox"))
            elif fn in("OUTPUT.md","HISTORY.md"): ops.append(Op("write",fp,content=f"# {fn.replace('.md','')} — {w}\n\n[{fn.replace('.md','').upper()}]\n",reason=f"fix-corrupt:{w} {fn}"))
        for fn,mk in [("BUILD-PROGRESS.md","## Tasks"),("DESIGN-PROGRESS.md","## Tasks")]:
            for sub in ("build","design"):
                fp=nw/"docs"/sub/fn
                if _corrupted(fp):
                    if not ctx.dry: _bak(fp)
                    ops.append(Op("write",fp,content=f"# {fn.replace('.md','')}\n\nStarted: {datetime.now().isoformat()}\n\n## Tasks\n- [x] Setup\n",reason=f"fix-corrupt:{fn}"))
    ss=Path(__file__).parent/"scripts"; sd=nw/"scripts"
    if ss.is_dir() and ss.resolve()!=sd.resolve() and not sd.exists(): ops.append(Op("mkdir",sd,reason="fix:scripts-dir"))
    ps=ctx.tpl/"protocols"; pd=nw/"docs/protocols"
    if ps.is_dir() and not pd.exists(): ops.append(Op("mkdir",pd,reason="fix:protocols-dir"))
    return ops

def build_parser()->argparse.ArgumentParser:
    p=argparse.ArgumentParser(prog="setup_neura.py",description="NeuraWorkers Universal Setup v2",epilog="Ex: python setup_neura.py --dry-run --workers core --platform codex")
    p.add_argument("mode",nargs="?",default="auto",choices=["install","update","auto"])
    p.add_argument("--dry-run",action="store_true",help="Preview only")
    p.add_argument("--target-dir",type=Path,default=Path.cwd())
    p.add_argument("--health-check",action="store_true")
    p.add_argument("--self-heal",action="store_true")
    p.add_argument("--force",action="store_true")
    p.add_argument("--workers",choices=["core","extended","all"],default="all")
    p.add_argument("--platform",choices=["codex","cursor","claude","kimi","vscode","generic"])
    p.add_argument("--verbose","-v",action="store_true")
    p.add_argument("--version",action="version",version=f"%(prog)s {VERSION}")
    return p

def main(argv:list[str]|None=None)->int:
    args=build_parser().parse_args(argv)
    target=args.target_dir.resolve()
    nw=find_nw(target) or target/"NeuraWorkers"
    ws={"core":CORE_WORKERS,"extended":EXTENDED_WORKERS,"all":ALL_WORKERS}[args.workers]
    pl=detect_plat(target,args.platform)
    if args.health_check:
        ctx=Ctx(target,nw,nw/"templates",pl.primary,ALL_WORKERS)
        hc=health(ctx)
        print(f"\n{'='*60}\n  NeuraWorkers v{VERSION} — Health\n{'='*60}\nTarget: {target}\n{hc.summary}")
        if hc.miss_d: print(f"\nMissing dirs ({len(hc.miss_d)}):"); [print(f"  - {d.relative_to(target)}") for d in hc.miss_d]
        if hc.miss_f: print(f"\nMissing files ({len(hc.miss_f)}):"); [print(f"  - {f.relative_to(target)}") for f in hc.miss_f]
        if hc.zero: print(f"\nZero-byte ({len(hc.zero)}):"); [print(f"  - {f.relative_to(target)}") for f in hc.zero]
        print("="*60); return 0 if hc.ok else 1
    ctx=Ctx(target,nw,nw/"templates",pl.primary,ws,args.dry_run,args.force,args.verbose)
    with lock(target):
        if args.verbose or args.dry_run:
            print(f"{'='*60}\n  NeuraWorkers v{VERSION} — {'DRY RUN' if args.dry_run else 'Setup'}\n{'='*60}\nTarget: {target}\nPlatform: {pl.primary} ({pl.confidence:.0%})\nWorkers: {len(ws)} ({args.workers})")
            [print(f"Warn: {w}") for w in pl.warn]
            print("---")
        errs=validate(ctx)
        if errs: print("VALIDATION FAILED:"); [print(f"  - {e}") for e in errs]; return 2
        ops=plan_ops(ctx)
        if args.self_heal:
            rp=heal(ctx)
            if not rp: print("\nSelf-heal: No issues."); return 0
            print(f"\nSelf-heal: {len(rp)} issues..."); ops=rp
        if args.dry_run:
            print(f"\nPlanned: {len(ops)}"); c={}
            for o in ops: c[o.action]=c.get(o.action,0)+1
            [print(f"  {a:12}: {n}") for a,n in sorted(c.items())]
            print(f"\n{'='*60}"); return 0
        print(f"\nExecuting {len(ops)} ops...")
        a,u,p=exec_ops(ops,ctx)
        hc=health(ctx)
        print(f"\n{'='*60}\n  Done!\n{'='*60}\nAdded: {a} | Updated: {u} | Preserved: {p}\n{hc.summary}\n\nNext: 'Be ATHENA, check your inbox'\n{'='*60}")
    return 0 if hc.ok else 1

if __name__=="__main__": sys.exit(main())
