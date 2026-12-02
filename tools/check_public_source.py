"""Check the public Git inventory, frozen release inputs and local doc links."""
from pathlib import Path
import hashlib,json,re,subprocess
from urllib.parse import unquote

ROOT=Path(__file__).resolve().parents[1]

def main():
    files=subprocess.check_output(['git','ls-files','-z'],cwd=ROOT).decode('utf-8').split('\0')
    files=[name for name in files if name]
    assert files,'Stage or commit the public inventory before checking it'
    forbidden_prefixes=('build/','tmp/','references/','controller_logs/','.runtime_env/',
        '.verification_env/','.venv/','.Xil/','docs/hardware_evidence/','docs/history/')
    forbidden_names={'controller_settings.json','PROJECT_STATE.json','ACCEPTANCE.json','SOURCE_INPUTS.json','AGENTS.md'}
    forbidden_suffixes={'.exe','.bit','.dcp','.zip','.log','.jou','.pyc','.vvp'}
    secrets=[re.compile(rb'gh[pousr]_[A-Za-z0-9]{30,}'),
        re.compile(rb'github_pat_[A-Za-z0-9_]{40,}'),
        re.compile(rb'-----BEGIN (?:RSA |OPENSSH |EC )?PRIVATE KEY-----')]
    personal=re.compile(r'(?:[A-Za-z]:[/\\]Users[/\\]|/mnt/[a-z]/嵌入式项目|F:[/\\]嵌入式项目)')
    text_suffixes={'.md','.py','.json','.jsonl','.yml','.tcl','.v','.sv','.vh','.xdc','.txt','.cmd','.ps1'}
    for name in files:
        path=ROOT/name
        assert not name.startswith(forbidden_prefixes) and name not in forbidden_names,name
        assert path.suffix.lower() not in forbidden_suffixes and '__pycache__' not in path.parts,name
        assert not name.startswith('.env') or name=='.env.example',name
        assert path.stat().st_size<25_000_000,('Oversize Git object',name)
        if path.suffix.lower() in text_suffixes or path.name=='LICENSE':
            data=path.read_bytes()
            assert not any(pattern.search(data) for pattern in secrets),('Credential pattern',name)
            text=data.decode('utf-8')
            assert not personal.search(text),('Private workstation path',name)
            if path.suffix=='.md':
                for target in re.findall(r'\]\(([^)\n]+)\)',text):
                    if target.startswith(('http:','https:','#','mailto:')):continue
                    target=unquote(target.strip('<>').split('#',1)[0])
                    if not target:continue
                    resolved=(path.parent/target).resolve()
                    assert resolved==ROOT or ROOT in resolved.parents,('Escaping link',name,target)
                    assert resolved.exists(),('Broken local link',name,target)
                    relative=resolved.relative_to(ROOT).as_posix()
                    assert relative=='.' or relative in files or any(n.startswith(relative+'/') for n in files),('Unpublished link target',name,target)
    evidence=ROOT/'docs/evidence'
    inputs=json.loads((evidence/'v019_source_inputs.json').read_text(encoding='utf-8'))
    for name,digest in inputs.items():
        assert name in files,('Missing frozen input',name)
        assert hashlib.sha256((ROOT/name).read_bytes()).hexdigest()==digest,('Frozen v0.19 input changed',name)
    media=json.loads((evidence/'v019_media.json').read_text(encoding='utf-8'))
    for name,record in media['files'].items():
        assert name in files and hashlib.sha256((ROOT/name).read_bytes()).hexdigest()==record['sha256'],name
    assert json.loads((ROOT/'project.json').read_text(encoding='utf-8'))['build_stage'] is None
    assert 'MIT License' in (ROOT/'LICENSE').read_text(encoding='utf-8')
    print('PUBLIC_SOURCE_PASS',len(files),'files;',len(inputs),'frozen inputs;',len(media['files']),'RTL media assets; no devices opened')

if __name__=='__main__':main()
