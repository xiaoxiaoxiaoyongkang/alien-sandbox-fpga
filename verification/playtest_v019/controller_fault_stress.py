"""Deterministic controller fault stress and frozen EXE checks; fake serial only."""
from pathlib import Path
import argparse, collections, hashlib, json, os, random, subprocess, sys, time
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[2]
parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('--snapshot',type=Path,default=ROOT/'build/playtest_v019/host_snapshot.json')
args=parser.parse_args()
meta=json.loads(args.snapshot.read_text(encoding='utf-8'))
source=Path(meta['source']);output=Path(meta['work'])/'checks'
output.mkdir(parents=True,exist_ok=True)
sys.path.insert(0,str(source/'tools'))
import controller

class Fault(OSError):pass
class Link:
    def __init__(self,rng):
        self.rng=rng;self.incoming=bytearray();self.writes=[];self.closed=False
        self.read_error=self.write_error=self.close_error=self.short_write=False
        self.tx=hashlib.sha256();self.rx=hashlib.sha256()
    def write(self,data):
        assert not self.closed
        if self.write_error:raise Fault('Injected write error')
        self.writes.append(data)
        written=len(data)//2 if self.short_write else len(data)
        self.incoming.extend(data[:written]);self.tx.update(data[:written])
        return written
    def read(self,count):
        assert not self.closed
        if self.read_error:raise Fault('Injected WinError 5 / ClearCommError')
        n=self.rng.randint(1,min(count,len(self.incoming))) if self.incoming else 0
        data=bytes(self.incoming[:n]);del self.incoming[:n];self.rx.update(data)
        return data
    def close(self):
        self.closed=True
        if self.close_error:raise Fault('Injected invalid handle during close')

def main():
    started=time.monotonic();rng=random.Random(0x20261127)
    now=[0.0];events=collections.Counter();opened=[];deny=[False]
    def record(event,**details):events[event]+=1
    def factory(*args,**kwargs):
        opened.append(args[0])
        if deny[0]:deny[0]=False;raise Fault('Injected missing COM device')
        return Link(rng)
    session=controller.SerialSession(factory,lambda:[{'device':'FAKE_ONLY'}],'FAKE_ONLY',record,(Fault,OSError))
    assert session.link is None and not opened
    healthy_bytes=0;fault_counts=collections.Counter()
    with patch.object(controller.time,'monotonic',lambda:now[0]):
        for generation in range(1000):
            assert session.connect('FAKE_ONLY')
            link=session.link;assert link.writes==[b'x?']
            before=session.sent-2
            while link.incoming:session.poll()
            for operation in range(64):
                value=''.join(rng.choice('adwjepr123456ikfx?m') for _ in range(rng.randint(1,15)))
                assert session.send(value)
                now[0]+=rng.random()*0.001
                while link.incoming:session.poll()
                assert not session.pending and session.last_rtt is not None
                assert len(session.pending)<=256
            assert link.tx.digest()==link.rx.digest(),'Healthy fragmented read changed byte stream'
            assert session.sent==session.confirmed+session.lost
            healthy_bytes+=session.sent-before
            kind=generation%5
            if kind==0:
                assert session.send('adwji');link.read_error=link.close_error=True;session.poll()
                assert session.link is None and link.closed;fault_counts['read_and_close_errors']+=1
            elif kind==1:
                link.write_error=True;assert not session.send('adwji') and session.link is None
                fault_counts['write_errors']+=1
            elif kind==2:
                link.short_write=True;assert not session.send('adwji') and session.link is None
                fault_counts['short_writes']+=1
            elif kind==3:
                lost=session.lost;confirmed=session.confirmed;unexpected=session.unexpected
                assert session.send('adwji');del link.incoming[0];link.incoming.append(0xfe)
                while link.incoming:session.poll()
                assert session.lost==lost+1 and session.confirmed==confirmed+4
                assert session.unexpected==unexpected+1 and not session.pending
                session.disconnect();fault_counts['missing_and_unexpected_echo']+=1
            else:
                lost=session.lost;assert session.send('a'*300)
                assert len(session.pending)==256 and session.lost==lost+44
                link.incoming.clear();now[0]+=1.1;session.poll()
                assert any(name=='echo_timeout' for name in events)
                session.disconnect();fault_counts['queue_bound_and_timeout']+=1
            assert session.link is None and not session.pending
            assert session.sent==session.confirmed+session.lost,'Accepted byte accounting lost a byte'
            attempts=len(opened)
            for _ in range(10):session.poll();assert not session.send('d')
            assert len(opened)==attempts,'Disconnected polling opened a port implicitly'
            if generation%11==0:
                deny[0]=True;assert not session.connect('FAKE_ONLY') and session.link is None
                fault_counts['open_errors']+=1
    probes=[]
    probe_output=output/('host_exe_'+str(time.time_ns()));probe_output.mkdir()
    child_env=os.environ.copy();child_env['PATH']=str(Path(os.environ.get('WINDIR','C:/Windows'))/'System32')
    child_env.pop('PYTHONPATH',None);child_env.pop('PYTHONHOME',None)
    exe=source/'build/controller_bin/AlienSandboxController.exe'
    state=json.loads((source/'project.json').read_text(encoding='utf-8'));assert state['version']=='0.19'
    frozen=json.loads((source/'build/reports/controller_exe_validation.json').read_text(encoding='utf-8'));assert frozen['version']=='0.19'
    output.mkdir(parents=True,exist_ok=True)
    assert hashlib.sha256(exe.read_bytes()).hexdigest()==frozen['exe_sha256']
    for index in range(5):
        for flag in ['--self-test','--ui-self-test']:
            target=probe_output/('exe_'+str(index)+'_'+flag[2:]+'.json')
            log_path=target.with_suffix('.jsonl')
            if log_path.exists():raise RuntimeError('Use a fresh probe log: '+str(log_path))
            subprocess.run([str(exe),flag,'--report',str(target),'--log',str(log_path)],cwd=source,env=child_env,check=True,timeout=60)
            result=json.loads(target.read_text(encoding='utf-8'))
            assert result['frozen'] and result['hardware_opened'] is False
            if flag=='--ui-self-test':
                assert result['passed']
                records=[json.loads(line) for line in log_path.read_text(encoding='utf-8').splitlines()]
                assert not any(r['event'] in ('connect_requested','connected','tx') for r in records)
                assert any(r['event']=='usb_monitor_started' and r.get('registered') for r in records)
            probes.append(result)
    result={'version':state['version'],'passed':True,'seed':'20261127','connection_generations':1000,
        'healthy_byte_stream_bytes':healthy_bytes,'healthy_fragmented_echo_hashes_matched':True,
        'fault_injections':dict(fault_counts),'events':dict(events),'accepted_tx':session.sent,
        'confirmed':session.confirmed,'lost_expected_due_to_injection':session.lost,
        'pending':len(session.pending),'no_implicit_reconnect':True,'exe_launches':len(probes),
        'python_removed_from_child_path':True,'exe_probe_directory':str(probe_output),'hardware_opened':False,'serial_factory':'Fake Link only',
        'seconds':round(time.monotonic()-started,3),'source_sha256':{
            'tools/controller.py':hashlib.sha256((source/'tools/controller.py').read_bytes()).hexdigest(),
            'tools/controller_support.py':hashlib.sha256((source/'tools/controller_support.py').read_bytes()).hexdigest(),
            'verification/playtest_v019/controller_fault_stress.py':hashlib.sha256(Path(__file__).read_bytes()).hexdigest()},
        'scope':'Host fault injection and frozen EXE startup, not a physical UART soak or wall-clock input-latency measurement'}
    (output/'host_pressure.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print('HOST_PRESSURE_PASS',json.dumps(result,ensure_ascii=False),flush=True)
if __name__=='__main__':main()
