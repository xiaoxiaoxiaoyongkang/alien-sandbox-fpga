"""Curate a public runtime ZIP from the already verified v0.19 binaries."""
from pathlib import Path
import hashlib,json,subprocess,sys,zipfile

ROOT=Path(__file__).resolve().parents[1]

def digest(data):return hashlib.sha256(data).hexdigest()

def main():
    subprocess.run([sys.executable,str(ROOT/'tools/check_public_source.py')],cwd=ROOT,check=True)
    proof=json.loads((ROOT/'docs/evidence/v019_release.json').read_text(encoding='utf-8'))
    assert proof['version']=='0.19'
    files={}
    names=['LICENSE','THIRD_PARTY_NOTICES.md','START_HERE.md','START_CONTROLLER.cmd',
        '游戏说明书.pdf','board_measurements.template.json','requirements-runtime.lock',
        'scripts/start_controller.ps1','tools/controller.py','tools/controller_support.py',
        'tools/watch_usb.ps1','tools/summarize_session.py','tools/verify_bundle.py','assets/bgm.wav']
    names += ['docs/'+n+'.md' for n in ['GAMEPLAY','KNOWN_ISSUES','BOARD_ACCEPTANCE','BUZZER',
        'SERIAL_RECOVERY','INPUT_REPLAY','HARDWARE','ACCEPTANCE_V019','PLAYTEST_V019']]
    names += [p.relative_to(ROOT).as_posix() for p in (ROOT/'constraints').glob('*.xdc')]
    names += [p.relative_to(ROOT).as_posix() for p in (ROOT/'vendor').rglob('*') if p.is_file()]
    for name in names:files[name]=(ROOT/name).read_bytes()
    binaries={'build/bitstream/alien_sandbox_v019.bit':('build/bitstream/alien_sandbox_v019.bit','bitstream'),
              'AlienSandboxController.exe':('AlienSandboxController.exe','controller_exe'),
              '游戏说明书.pdf':('游戏说明书.pdf','manual_pdf')}
    for target,(source,key) in binaries.items():
        data=(ROOT/source).read_bytes()
        assert digest(data)==proof['artifact_sha256'][key],('Unverified binary',source)
        files[target]=data
    inputs=json.loads((ROOT/'docs/evidence/v019_source_inputs.json').read_text(encoding='utf-8'))
    state={'version':'0.19','package_role':'board','board_tested':False,
        'bitstream':'build/bitstream/alien_sandbox_v019.bit','bitstream_sha256':proof['artifact_sha256']['bitstream'],
        'source_inputs_sha256':inputs,'controller_executable':{'exe_path':'AlienSandboxController.exe','exe_sha256':proof['artifact_sha256']['controller_exe']},
        'physical_deployment':proof['physical_deployment'],
        'source_repository':'https://github.com/xiaoxiaoxiaoyongkang/alien-sandbox-fpga'}
    def add_json(name,value):files[name]=(json.dumps(value,ensure_ascii=False,indent=2)+'\n').encode('utf-8')
    add_json('PROJECT_STATE.json',state)
    add_json('ACCEPTANCE.json',{'version':'0.19','offline_verification':{'passed':True,'native':proof['native']},
        'physical_verification':{'passed':False,'status':'User reported programmed; measurements still pending'}})
    files['README.md']=('# 异星沙盒 v0.19 公开下板包\n\n'
        '先读游戏说明书.pdf与START_HERE.md。手动JTAG加载build/bitstream/alien_sandbox_v019.bit，运行AlienSandboxController.exe选择实际COM。每次上电重新下载，不写Flash。\n\n'
        'python tools/verify_bundle.py可核对全部文件。代码/自有文档采用MIT，第三方运行库保留原许可，详见THIRD_PARTY_NOTICES.md及vendor/licenses。未包含硬件手册、用户照片或私有会话。\n\n'
        '源码：https://github.com/xiaoxiaoxiaoyongkang/alien-sandbox-fpga 。已反馈下板，完整物理验收仍需逐项记录。\n').encode('utf-8')
    manifest={n:{'bytes':len(data),'sha256':digest(data)} for n,data in sorted(files.items())}
    add_json('BUNDLE_MANIFEST.json',manifest)
    output=ROOT/'build/public_release';output.mkdir(parents=True,exist_ok=True)
    archive=output/'alien_sandbox_v019_board.zip';top='alien_sandbox_v019_board/'
    with zipfile.ZipFile(archive,'w',zipfile.ZIP_DEFLATED,compresslevel=6) as z:
        for name,data in sorted(files.items()):z.writestr(top+name,data)
    with zipfile.ZipFile(archive) as z:
        assert z.testzip() is None
        for name,meta in manifest.items():assert digest(z.read(top+name))==meta['sha256'],name
    checksum=digest(archive.read_bytes())
    (output/'SHA256SUMS.txt').write_text(checksum+'  '+archive.name+'\n',encoding='ascii')
    print('PUBLIC_BOARD_PACKAGE_PASS',archive.name,archive.stat().st_size,checksum)

if __name__=='__main__':main()
