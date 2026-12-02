"""Produce the opening heap by settling the production RTL material rule.
Offline asset construction only. Runtime simulation remains entirely on FPGA.
Other materials are fixed boundaries during this sand-only preparation.
"""
from pathlib import Path
import argparse,hashlib,json,shutil,subprocess
from make_assets import world,flat,ROOT,OUT

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--iverilog',default=shutil.which('iverilog') or 'D:/iverilog/bin/iverilog.exe')
    parser.add_argument('--vvp',default=shutil.which('vvp') or 'D:/iverilog/bin/vvp.exe')
    args=parser.parse_args()
    report=ROOT/'build/reports';report.mkdir(parents=True,exist_ok=True)
    cells=flat(world(False));count=0
    for y in range(17,38):
        for x in range(125,145):
            if y==17 and (x<129 or x>140):continue
            assert cells[y*160+x]==0
            cells[y*160+x]=3;count+=1
    assert count==412
    (report/'settle_input.hex').write_text(''.join(f'{v:02x}\n' for v in cells))
    binary=report/'settle_seed.vvp'
    subprocess.run([args.iverilog,'-g2012','-s','tb_settle_seed','-o',str(binary.relative_to(ROOT)),
                    'rtl/as_material.v','tests/tb_settle_seed.sv'],cwd=ROOT,check=True)
    r=subprocess.run([args.vvp,str(binary.relative_to(ROOT))],cwd=ROOT,capture_output=True,text=True,check=True,timeout=180)
    (report/'settle_seed.log').write_text(r.stdout);print(r.stdout)
    # readmemh emits comment lines; parse tokens excluding complete comments.
    data=[]
    for line in (report/'settled_seed.hex').read_text().splitlines():
        if not line.startswith('//'):data.extend(int(v,16) for v in line.split())
    assert len(data)==16640
    positions=[[i//160,i%160] for i,v in enumerate(data) if v&15==3]
    assert len(positions)==412 and all(data[r*160+c]==3 for r,c in positions)
    meta={'version':json.loads((ROOT/'project.json').read_text())['version'],'source':'production as_material RTL, sand-only settling on the real level geometry',
          'model_sha256':hashlib.sha256((ROOT/'rtl/as_material.v').read_bytes()).hexdigest(),
          'cells':positions}
    (OUT/'sand_layout.json').write_text(json.dumps(meta,indent=2)+'\n')
    print('SAND_LAYOUT_PASS grains=412 minrow='+str(min(r for r,c in positions)))
if __name__=='__main__':main()
