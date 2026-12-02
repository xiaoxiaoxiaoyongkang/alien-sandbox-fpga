"""Offline replay of the supplied cache netlist using installed AMD libraries."""
from pathlib import Path
import argparse,hashlib,json,subprocess,time
ROOT=Path(__file__).resolve().parents[1]

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--vivado-root',type=Path,default=Path('D:/vivado/2023.2'))
    ap.add_argument('--record-release',action='store_true',help='Producer use: update release report; default writes build/local_checks')
    ap.add_argument('--iverilog',default='D:/iverilog/bin/iverilog.exe');ap.add_argument('--vvp',default='D:/iverilog/bin/vvp.exe')
    a=ap.parse_args();report=ROOT/'build/reports';meta=json.loads((report/'synth_cache_validation.json').read_text())
    net=report/'synth_cache/cache_netlist.v';assert hashlib.sha256(net.read_bytes()).hexdigest()==meta['netlist_sha256']
    for name,digest in meta['source_sha256'].items():assert hashlib.sha256((ROOT/name).read_bytes()).hexdigest()==digest,name
    output=report if a.record_release else ROOT/'build/local_checks'
    output.mkdir(parents=True,exist_ok=True)
    binary=output/'synth_cache_replay.vvp';start=time.monotonic()
    subprocess.run([a.iverilog,'-g2012','-y',str(a.vivado_root/'data/verilog/src/unisims'),'-s','tb_scene_cache','-s','glbl',
                    '-o',str(binary.relative_to(ROOT)),str(Path('tests/tb_scene_cache.sv')),str(Path('rtl/as_video_timing.v')),str(net.relative_to(ROOT)),
                    str(a.vivado_root/'data/verilog/src/glbl.v')],cwd=ROOT,check=True)
    run=subprocess.run([a.vvp,str(binary.relative_to(ROOT))],cwd=ROOT,capture_output=True,text=True,check=True,timeout=300)
    (output/'synth_cache_replay.log').write_text((run.stdout or '')+(run.stderr or ''))
    ok='SCENE_CACHE_PASS pixels=532480' in (run.stdout or '')
    result={'version':meta['version'],'passed':ok,'pixels_checked':532480 if ok else 0,'netlist_sha256':meta['netlist_sha256'],
            'scope':'Cache netlist only; no resynthesis, board, or complete-SoC equivalence claim','seconds':round(time.monotonic()-start,2)}
    (output/'synth_cache_replay_validation.json').write_text(json.dumps(result,indent=2));print(result)
    return 0 if ok else 1
if __name__=='__main__':raise SystemExit(main())
