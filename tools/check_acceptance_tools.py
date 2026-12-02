"""Reject short, gapped, simulated and disconnected physical-session claims."""
from pathlib import Path
import hashlib,json,tempfile
from summarize_session import summarize
import controller,serial,sys
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1]
def main():
    events=[{'event':'session_start','is_simulation':False,'ms':0},{'event':'connected','ms':0},
      {'event':'tx','ms':1,'hex':'6564','generation':1},{'event':'rx','ms':4,'hex':'6564','generation':1},
      {'event':'session_summary','ms':1800001,'continuous_connected_seconds':1800,'disconnects':0,'lost':0,'pending':0}]
    with tempfile.TemporaryDirectory() as folder:
        p=Path(folder)/'mock.jsonl'
        def run():p.write_text(''.join(json.dumps(e)+'\n' for e in events),encoding='utf-8');return summarize(p)
        assert run()['passed']
        events[0]['is_simulation']=True;assert not run()['passed'];events[0]['is_simulation']=False
        events[-1]['continuous_connected_seconds']=1799;assert not run()['passed'];events[-1]['continuous_connected_seconds']=1800
        events[3]['hex']='65';assert not run()['passed'];events[3]['hex']='6564'
        events.append({'event':'usb_device_event','change':'removal','ms':1800002});assert not run()['passed']
        now=[0.0];links=[]
        class FakeLink:
            def __init__(self,extra):self.data=bytearray();self.extra=extra;self.resets=0
            def reset_input_buffer(self):self.resets+=1;self.data.clear()
            def write(self,data):self.data.extend(data);return len(data)
            def read(self,n):
                if self.data:r=bytes(self.data[:n]);del self.data[:n];return r
                if self.extra and now[0]>=1:return b'X'
                return b''
            def close(self):pass
        for extra in [False,True]:
            now[0]=0;link=FakeLink(extra);output=Path(folder)/'soak.json'
            argv=['controller.py','--port','FAKE','--soak-seconds','1','--report',str(output),'--log',str(Path(folder)/'mock_soak.jsonl')]
            with patch.object(sys,'argv',argv),patch.object(serial,'Serial',lambda *a,**k:link),patch.object(controller.time,'monotonic',lambda:now[0]),patch.object(controller.time,'sleep',lambda dt:now.__setitem__(0,now[0]+dt)):
                code=controller.main()
            assert code==(1 if extra else 0) and link.resets==1
            assert json.loads(output.read_text(encoding='utf-8'))['passed'] is (not extra)
    files=['tools/summarize_session.py','tools/check_acceptance_tools.py','tools/controller.py']
    result={'version':json.loads((ROOT/'project.json').read_text())['version'],'passed':True,'hardware_opened':False,'scope':'Synthetic log validation only; no 30-minute hardware run',
      'source_sha256':{n:hashlib.sha256((ROOT/n).read_bytes()).hexdigest() for n in files}}
    (ROOT/'build/reports/acceptance_tools_validation.json').write_text(json.dumps(result,indent=2));print(result)
if __name__=='__main__':main()
