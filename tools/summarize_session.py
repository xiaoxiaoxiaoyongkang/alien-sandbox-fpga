"""Audit the full byte stream and duration of a recorded controller session."""
from pathlib import Path
import argparse,json

def summarize(path,min_seconds=1800):
    events=[json.loads(line) for line in Path(path).read_text(encoding='utf-8').splitlines()]
    groups={};errors=[];summary=None
    for event in events:
        if event['event'] in ('tx','rx'):
            streams=groups.setdefault(event.get('generation',0),{'tx':bytearray(),'rx':bytearray()})
            streams[event['event']].extend(bytes.fromhex(event['hex']))
        if event['event'] in ('read_error','write_error','open_error','echo_timeout'):errors.append(event['event'])
        if event['event']=='usb_device_event' and event.get('change')=='removal':errors.append('usb_removal')
        if event['event']=='session_summary':summary=event
    actual=not events[0].get('is_simulation',True) and any(e['event']=='connected' for e in events)
    byte_match=bool(groups) and all(s['tx']==s['rx'] for s in groups.values())
    duration=(summary or {}).get('continuous_connected_seconds',0)
    passed=actual and summary is not None and duration>=min_seconds and byte_match and not errors and not summary['disconnects'] and not summary['lost'] and not summary['pending']
    return {'version':'0.13','passed':passed,'evidence_level':'Actual host transport log' if actual else 'Not physical evidence',
        'duration_seconds':duration,'required_seconds':min_seconds,'exact_byte_match':byte_match,'errors':errors,
        'sent_bytes':sum(len(s['tx']) for s in groups.values()),'received_bytes':sum(len(s['rx']) for s in groups.values()),
        'scope':'UART/USB transport only; no VGA latency, temperature, or gameplay acceptance implied'}

if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('log',type=Path);ap.add_argument('--report',type=Path);ap.add_argument('--min-seconds',type=int,default=1800)
    a=ap.parse_args();result=summarize(a.log,a.min_seconds)
    if a.report:a.report.write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps(result,ensure_ascii=False,indent=2));raise SystemExit(0 if result['passed'] else 1)
