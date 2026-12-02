"""Check every bit of the implemented Chinese ROM initialization, without JTAG."""
from pathlib import Path
import argparse,hashlib,json,subprocess
ROOT=Path(__file__).resolve().parents[1]
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
    ap=argparse.ArgumentParser();ap.add_argument('--stage',type=Path,required=True);ap.add_argument('--vivado',default='D:/vivado/2023.2/bin/vivado.bat');a=ap.parse_args()
    stage=a.stage.resolve();dcp=stage/'build/reports/native/alien_sandbox_routed.dcp';assert dcp.exists()
    script=stage/'build/help_init.tcl';dump=stage/'build/help_init.txt'
    script.write_text('''open_checkpoint {%s}
set cells [get_cells -hier -filter {NAME =~ *help_q_reg && REF_NAME =~ RAMB*}]
if {[llength $cells]!=1} {error "Expected exactly one Chinese ROM BRAM"}
set c [lindex $cells 0]
if {[get_property REF_NAME $c] ne "RAMB36E1"} {error "Expected one RAMB36E1 for the 32768-bit tile"}
set f [open {%s} w]
puts $f [get_property NAME $c]
puts $f [get_property READ_WIDTH_A $c]
puts $f [get_property READ_WIDTH_B $c]
for {set i 0} {$i<128} {incr i} {puts $f [get_property [format INIT_%%02X $i] $c]}
close $f
exit
'''%(dcp.as_posix(),dump.as_posix()),encoding='ascii')
    reports=ROOT/'build/reports'
    with (reports/'help_init.log').open('w',encoding='utf-8') as log:
        subprocess.run([a.vivado,'-mode','batch','-source',str(script)],cwd=stage,stdout=log,stderr=subprocess.STDOUT,check=True)
    lines=dump.read_text().splitlines();assert 1 in [int(lines[1]),int(lines[2])]
    bits=[]
    for line in lines[3:]:
        value=int(line.lower().split("'h")[-1],16);bits.extend((value>>i)&1 for i in range(256))
    expected=[int(v,16) for v in (ROOT/'assets/help_cn.hex').read_text().split()]
    assert bits==expected,'Implemented help bitmap bits differ from source'
    files=['rtl/as_renderer.v','assets/help_cn.hex','tools/check_help_init.py']
    report={'version':json.loads((ROOT/'project.json').read_text())['version'],'passed':True,'bits_checked':len(bits),'primitive':lines[0],
      'scope':'Implemented ROM initialization only; not complete-renderer or SoC netlist equivalence','hardware_opened':False,
      'routed_dcp_sha256':sha(dcp),'source_sha256':{p:sha(ROOT/p) for p in files}}
    (reports/'help_init_validation.json').write_text(json.dumps(report,indent=2));print(report);print('HELP_INIT_PASS')
if __name__=='__main__':main()
