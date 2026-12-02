"""Make a WAV from actual simulated buzzer bits; it is not a board recording."""
from pathlib import Path
import hashlib,json,struct,subprocess,sys,wave
ROOT=Path(__file__).resolve().parents[1]
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def main():
    work=ROOT/'build/audio_demo';work.mkdir(parents=True,exist_ok=True)
    reports=ROOT/'build/reports';reports.mkdir(parents=True,exist_ok=True)
    bench=work/'tb_audio_demo.sv';binary=work/'audio_demo.vvp'
    bench.write_text('''`timescale 1ns/1ps
module tb_audio_demo;
reg clk=0;always #5 clk=~clk;reg rst=1;reg[3:0] event_id=0;
wire buzzer,active;integer id,fd;reg recording=0;
as_audio #(.CLOCK_HZ(100000)) dut(clk,rst,1'b0,1'b0,event_id,buzzer,active);
initial begin
 fd=$fopen("build/reports/fpga_sfx.u8","wb");if(!fd)$fatal(1,"cannot open PCM trace");recording=1;
 repeat(3)@(negedge clk);rst=0;
 for(id=1;id<=15;id=id+1)begin
  @(negedge clk);event_id=id;@(negedge clk);event_id=0;
  wait(!active);repeat(4000)@(negedge clk);
 end
 recording=0;$fclose(fd);$display("AUDIO_DEMO_PASS events=15");$finish;
end
always @(negedge clk)if(!rst && recording)$fwrite(fd,"%c",buzzer?8'hff:8'h00);
initial begin #6000000;$fatal(1,"audio demo watchdog");end
endmodule
''',encoding='ascii')
    subprocess.run(['D:/iverilog/bin/iverilog.exe','-g2012','-s','tb_audio_demo','-o',str(binary),
        str(ROOT/'rtl/as_audio.v'),str(bench)],cwd=ROOT,check=True)
    run=subprocess.run(['D:/iverilog/bin/vvp.exe',str(binary)],cwd=ROOT,capture_output=True,encoding='utf-8',errors='replace',timeout=120,check=True)
    assert 'AUDIO_DEMO_PASS' in run.stdout
    (reports/'audio_demo.log').write_text(run.stdout+run.stderr,encoding='utf-8')
    raw=(reports/'fpga_sfx.u8').read_bytes();assert len(raw)>342000 and set(raw)=={0,255}
    source_rate=100000;rate=44100;pcm=bytearray();previous=0.0;filtered=0.0
    for i in range(len(raw)*rate//source_rate):
        value=4000 if raw[i*source_rate//rate] else -4000
        filtered=value-previous+0.995*filtered;previous=value
        pcm.extend(struct.pack('<h',max(-32768,min(32767,round(filtered)))))
    target=reports/'fpga_sfx_demo.wav'
    with wave.open(str(target),'wb') as audio:
        audio.setparams((1,2,rate,0,'NONE','not compressed'));audio.writeframes(pcm)
    result={'version':json.loads((ROOT/'project.json').read_text())['version'],'passed':True,'hardware_opened':False,
        'scope':'Actual as_audio simulated one-bit output, clock-count scaled to 100kHz then PCM conversion; not a board/speaker recording',
        'events':list(range(1,16)),'duration_seconds':len(pcm)/2/rate,
        'wav_sha256':sha(target),'raw_bits_sha256':sha(reports/'fpga_sfx.u8'),
        'source_sha256':{n:sha(ROOT/n) for n in ['rtl/as_audio.v','tools/export_audio_demo.py']}}
    (reports/'audio_demo_validation.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
    print(result);print('AUDIO_DEMO_PASS')
if __name__=='__main__':main()
