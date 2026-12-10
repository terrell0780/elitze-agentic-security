#!/usr/bin/env python3
"""Local-first API/secrets integration audit. Values never enter reports."""
from __future__ import annotations
import argparse, getpass, json, os, re, subprocess, sys, tempfile
from pathlib import Path

SKIP_DIRS={".git",".next","node_modules","vendor","dist","build",".venv","__pycache__"}
CONFIG_SUFFIXES={".yaml",".yml",".json",".toml",".ini",".cfg",".js",".jsx",".ts",".tsx",".mjs",".cjs",".py",".go",".rs",".java",".rb",".php",".sh",".bash",".tf",".hcl",".properties",".conf"}
SECRET_FILE=re.compile(r"(^|/)(\.env(\..*)?|.*\.(pem|key|p12|pfx|jks|keystore)|credentials\.(json|ya?ml|toml|env)|secrets\.(json|ya?ml|toml|env))$",re.I)
PLACEHOLDER=re.compile(r"^(|changeme|change-me|replace[-_ ]?me|your[-_ ].*|example|placeholder|todo|null|none)$",re.I)
REF_PATTERNS=[
 re.compile(r"""process\.env(?:\.([A-Za-z_][A-Za-z0-9_]*)|\[['"]([A-Za-z_][A-Za-z0-9_]*)['"]\])"""),
 re.compile(r"""(?:os\.getenv|os\.environ\.get|os\.environ)\s*\(\s*['"]([A-Za-z_][A-Za-z0-9_]*)['"]"""),
 re.compile(r"""\$\{([A-Za-z_][A-Za-z0-9_]*)\}"""),
 re.compile(r"""(?<!\$)\$([A-Z][A-Z0-9_]{2,})\b"""),
 re.compile(r"""secrets\.([A-Z][A-Z0-9_]{2,})"""),
]
SECRET_VALUE_PATTERNS=[
 re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----"),
 re.compile(r"\bAKIA[0-9A-Z]{16}\b"),
 re.compile(r"\bgh[pousr]_[A-Za-z0-9_]{20,}\b"),
 re.compile(r"\bsk-[A-Za-z0-9_-]{20,}\b"),
 re.compile(r"(?i)(?:api[_-]?key|access[_-]?token|client[_-]?secret|password)\s*[:=]\s*['\"]?[A-Za-z0-9_./+=-]{16,}"),
]

def git(root,*args,timeout=12):
 return subprocess.run(["git",*args],cwd=root,text=True,capture_output=True,timeout=timeout)

def project_files(root):
 for base,dirs,names in os.walk(root):
  dirs[:]=[d for d in dirs if d not in SKIP_DIRS]
  for name in names:
   p=Path(base)/name; rel=p.relative_to(root).as_posix()
   if p.is_symlink(): continue
   if name.startswith(".env") or p.suffix.lower() in CONFIG_SUFFIXES or name in {"Dockerfile","Containerfile"} or rel.startswith(".github/workflows/"):
    yield p,rel

def env_pairs(text):
 out={}
 for line in text.splitlines():
  m=re.match(r"^\s*(?:export\s+)?([A-Za-z_][A-Za-z0-9_]*)\s*=\s*(.*?)\s*$",line)
  if m: out[m.group(1)]=m.group(2).strip().strip("'\"")
 return out

def audit(root):
 refs,values,findings=set(),{},[]
 scanned=0
 for path,rel in project_files(root):
  try:
   if path.stat().st_size>1_000_000: continue
   data=path.read_text(encoding="utf-8",errors="replace")
  except OSError: continue
  scanned+=1
  if path.name.startswith(".env"): values.update(env_pairs(data))
  for pattern in REF_PATTERNS:
   for match in pattern.findall(data):
    name=next((v for v in match if v),"") if isinstance(match,tuple) else match
    if name and name == name.upper() and len(name) >= 3 and name not in {"NODE_ENV","HOME","PATH","PWD","CI","PORT"}: refs.add(name)
  if any(p.search(data) for p in SECRET_VALUE_PATTERNS):
   findings.append({"type":"possible_exposed_secret","file":rel,"detail":"Credential-like value detected; value suppressed."})
 statuses={}
 for name in sorted(refs):
  value=values.get(name)
  status="missing" if value is None else "placeholder" if PLACEHOLDER.match(value) or value.startswith("replace-with-") or value.startswith("postgresql://USER:") else "present_unverified"
  statuses[name]=status
  if status!="present_unverified": findings.append({"type":"environment_variable","name":name,"status":status})
 try:
  tracked=git(root,"ls-files","-z")
  if tracked.returncode==0:
   for rel in tracked.stdout.split("\0"):
    if rel and SECRET_FILE.search(rel) and not rel.endswith(".env.example"):
     findings.append({"type":"tracked_sensitive_file","file":rel,"detail":"Sensitive filename is tracked by Git."})
  grep=git(root,"grep","-Il","-E","(-----BEGIN .*PRIVATE KEY-----|AKIA[0-9A-Z]{16}|gh[pousr]_[A-Za-z0-9_]{20,}|sk-[A-Za-z0-9_-]{20,})","--",".")
  if grep.returncode==0:
   for rel in sorted(set(grep.stdout.splitlines())):
    findings.append({"type":"tracked_secret_candidate","file":rel,"detail":"Tracked file contains a credential signature; value suppressed."})
 except (OSError,subprocess.TimeoutExpired):
  findings.append({"type":"git_scan_incomplete","detail":"Git scan timed out or was unavailable."})
 try: ignore_ok=git(root,"check-ignore","-q",".env").returncode==0
 except (OSError,subprocess.TimeoutExpired): ignore_ok=False
 return {"schema_version":1,"files_scanned":scanned,"detected_environment_variables":sorted(refs),"environment_status":statuses,"gitignore_excludes_env":ignore_ok,"findings":findings,"security_note":"Values are not included. present_unverified means a non-placeholder value exists; it is not provider validation."}

def write_template(report,output,force=False):
 if output.exists() and not force: raise FileExistsError(f"{output} exists; explicit --force is required to overwrite.")
 output.parent.mkdir(parents=True,exist_ok=True)
 lines=["# Generated from project references. Add real values only to a local secret store.","# No credential values belong in this template."]
 lines.extend(f"{name}=" for name in report["detected_environment_variables"])
 output.write_text("\n".join(lines)+"\n",encoding="utf-8")
 try: output.chmod(0o600)
 except OSError: pass


def configure_secret(root,name,target,value):
    """Write one secret to an ignored local dotenv file after explicit CLI confirmation."""
    if not re.fullmatch(r"[A-Z][A-Z0-9_]{2,}",name) or name.startswith("NEXT_PUBLIC_"):
        raise ValueError("Only uppercase server-side variable names are accepted.")
    candidate=root/target
    if candidate.is_symlink(): raise ValueError("Target is a symlink.")
    destination=candidate.resolve()
    if not destination.is_relative_to(root):
        raise ValueError("Target escapes project root or is a symlink.")
    rel=destination.relative_to(root).as_posix()
    ignored=git(root,"check-ignore","-q",rel)
    if ignored.returncode!=0:
        raise ValueError("Target is not excluded by .gitignore.")
    tracked=git(root,"ls-files","--error-unmatch",rel)
    if tracked.returncode==0:
        raise ValueError("Target is already tracked by Git.")
    if not value or "\n" in value or "\r" in value:
        raise ValueError("Credential must be non-empty and single-line.")
    existing=destination.read_text(encoding="utf-8") if destination.exists() else ""
    encoded=value if re.fullmatch(r"[A-Za-z0-9_./:@+-]+",value) else json.dumps(value)
    replacement=f"{name}={encoded}"
    output=[]; replaced=False
    for line in existing.splitlines():
        if re.match(rf"^\s*(?:export\s+)?{re.escape(name)}\s*=",line):
            if not replaced: output.append(replacement); replaced=True
        else: output.append(line)
    if not replaced: output.append(replacement)
    destination.parent.mkdir(parents=True,exist_ok=True)
    temp_path=None
    try:
        with tempfile.NamedTemporaryFile("w",encoding="utf-8",dir=destination.parent,delete=False) as handle:
            temp_path=Path(handle.name); handle.write("\n".join(output)+"\n")
        os.chmod(temp_path,0o600)
        os.replace(temp_path,destination)
        os.chmod(destination,0o600)
    finally:
        if temp_path and temp_path.exists(): temp_path.unlink()

def staged_guard(root):
 try: diff=git(root,"diff","--cached","--no-ext-diff","--unified=0")
 except (OSError,subprocess.TimeoutExpired): return False,["Unable to inspect staged changes."]
 if diff.returncode: return False,["Unable to inspect staged changes."]
 for line in diff.stdout.splitlines():
  if line.startswith("+") and not line.startswith("+++") and any(p.search(line) for p in SECRET_VALUE_PATTERNS):
   return False,["Credential-like content detected in staged changes; line content suppressed."]
 return True,[]

def main():
 parser=argparse.ArgumentParser(description="Universal API and secrets integration agent")
 parser.add_argument("command",choices=["audit","template","guard","configure"])
 parser.add_argument("--name"); parser.add_argument("--target",default=".env.local")
 parser.add_argument("--root",default="."); parser.add_argument("--output",default=".env.example"); parser.add_argument("--force",action="store_true")
 args=parser.parse_args(); root=Path(args.root).resolve()
 if args.command=="guard":
  ok,issues=staged_guard(root); print(json.dumps({"ok":ok,"findings":issues},indent=2)); return 0 if ok else 2
 if args.command=="configure":
  if not args.name or not re.fullmatch(r"[A-Z][A-Z0-9_]{2,}",args.name) or args.name.startswith("NEXT_PUBLIC_"):
   print("Provide a valid server-side variable name with --name.",file=sys.stderr); return 2
  target=Path(args.target)
  if target.is_absolute() or not target.name.startswith(".env.") or not target.name.endswith(".local") or ".." in target.parts:
   print("Target must be a local dotenv file such as .env.local or .env.development.local.",file=sys.stderr); return 2
  try:
   if input(f"Store {args.name} in {target.as_posix()}? Type SET to continue: ").strip()!="SET": return 2
   value=getpass.getpass("Enter credential (input hidden): ")
   configure_secret(root,args.name,target,value)
  except (OSError,ValueError,subprocess.TimeoutExpired) as error:
   print(f"Configuration refused: {error}",file=sys.stderr); return 2
  print(json.dumps({"configured":args.name,"target":target.as_posix(),"value":"redacted","permissions":"0600"})); return 0
 report=audit(root)
 if args.command=="template":
  try: write_template(report,root/args.output,args.force)
  except (OSError,FileExistsError) as error: print(str(error),file=sys.stderr); return 2
  report["template_written"]=args.output
 print(json.dumps(report,indent=2))
 return 0  # Audit findings are informational; staged guard blocks credential-shaped additions.

if __name__=="__main__": raise SystemExit(main())
