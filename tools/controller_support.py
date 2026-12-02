"""Desktop-only support: settings, reproducible byte traces, audio, USB events."""
import ctypes
from ctypes import wintypes
import json
import os
from pathlib import Path
import time


class Preferences:
    def __init__(self, path):
        self.path=Path(path)
        try:self.data=json.loads(self.path.read_text(encoding='utf-8'))
        except (OSError,ValueError):self.data={}

    def save_port(self, port):
        self.data['last_port']=port
        try:self.path.write_text(json.dumps(self.data,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
        except OSError:pass


def load_trace(path):
    """Return host-write times, not measured FPGA receive times."""
    events=[];previous=-1
    for line in Path(path).read_text(encoding='utf-8').splitlines():
        event=json.loads(line)
        if event.get('event')!='tx':continue
        stamp=event['ms'];data=bytes.fromhex(event['hex'])
        if not isinstance(stamp,(int,float)) or stamp<previous or stamp<0 or len(data)>4096:
            raise ValueError('Invalid or unordered byte trace')
        if any(byte>127 for byte in data):raise ValueError('Only the ASCII game protocol is replayable')
        previous=stamp;events.append((float(stamp),data))
    if not events:raise ValueError('Trace contains no transmitted bytes')
    first=events[0][0]
    return [(stamp-first,data) for stamp,data in events]


def export_rtl(path, output, max_ms=None):
    events=load_trace(path);words=[]
    for ms,data in events:
        if max_ms is not None and ms>max_ms:break
        cycle=round(ms*25200)  # 25.2 MHz; host timestamps have 1 ms resolution.
        if cycle>=(1<<48):raise ValueError('Trace is too long')
        for byte in data:words.append(f'{(cycle<<8)|byte:014x}\n')
    words.append('ffffffffffffff\n')
    Path(output).write_text(''.join(words),encoding='ascii')
    return len(words)-1


class Replay:
    def __init__(self, events):self.events=events;self.index=0;self.started=time.monotonic();self.active=True
    def advance(self, send):
        elapsed=(time.monotonic()-self.started)*1000
        while self.active and self.index<len(self.events) and self.events[self.index][0]<=elapsed:
            if not send(self.events[self.index][1].decode('ascii')):self.active=False;return
            self.index+=1
        if self.index==len(self.events):self.active=False


class Music:
    def __init__(self, path):self.path=Path(path);self.enabled=False
    def set(self, enabled):
        import winsound
        if enabled:winsound.PlaySound(str(self.path),winsound.SND_FILENAME|winsound.SND_ASYNC|winsound.SND_LOOP)
        else:winsound.PlaySound(None,0)
        self.enabled=bool(enabled)


class UsbNotifications:
    """Register Windows interface notifications; no serial/JTAG handle is opened.

    The callback reports FTDI VID_0403/PID_6010 interface arrival/removal at the
    host. Generic node changes prompt a later port snapshot, not a root-cause claim.
    """
    def __init__(self, window, record, snapshot):
        self.window=window;self.record=record;self.snapshot=snapshot;self.hwnd=None;self.notification=None
        if os.name!='nt':return
        user=ctypes.WinDLL('user32',use_last_error=True);self.user=user
        longptr=ctypes.c_ssize_t
        proc=ctypes.WINFUNCTYPE(longptr,wintypes.HWND,wintypes.UINT,wintypes.WPARAM,wintypes.LPARAM)
        user.GetParent.argtypes=[wintypes.HWND];user.GetParent.restype=wintypes.HWND
        self.hwnd=user.GetParent(window.winfo_id()) or window.winfo_id()
        user.SetWindowLongPtrW.argtypes=[wintypes.HWND,ctypes.c_int,longptr];user.SetWindowLongPtrW.restype=longptr
        user.CallWindowProcW.argtypes=[longptr,wintypes.HWND,wintypes.UINT,wintypes.WPARAM,wintypes.LPARAM];user.CallWindowProcW.restype=longptr
        class Filter(ctypes.Structure):
            _fields_=[('size',wintypes.DWORD),('kind',wintypes.DWORD),('reserved',wintypes.DWORD),('guid',ctypes.c_byte*16),('name',wintypes.WCHAR*1)]
        self.filter=Filter();self.filter.size=ctypes.sizeof(Filter);self.filter.kind=5
        user.RegisterDeviceNotificationW.argtypes=[wintypes.HANDLE,ctypes.c_void_p,wintypes.DWORD];user.RegisterDeviceNotificationW.restype=wintypes.HANDLE
        user.UnregisterDeviceNotification.argtypes=[wintypes.HANDLE];user.UnregisterDeviceNotification.restype=wintypes.BOOL
        def callback(hwnd,msg,wparam,lparam):
            if msg==0x0219:
                event='arrival' if wparam==0x8000 else 'removal' if wparam==0x8004 else 'nodes_changed' if wparam==7 else None
                path=''
                if lparam and wparam in (0x8000,0x8004):
                    size=ctypes.c_uint32.from_address(lparam).value
                    kind=ctypes.c_uint32.from_address(lparam+4).value
                    if kind==5 and 28<=size<=65536:path=ctypes.wstring_at(lparam+28,(size-28)//2).rstrip('\x00')
                if event and (event=='nodes_changed' or ('vid_0403' in path.lower() and 'pid_6010' in path.lower())):
                    self.record('usb_device_event',change=event,device_path=path,event_code=int(wparam))
                    window.after(100,lambda:self.record('usb_port_snapshot',available_ports=snapshot()))
            return user.CallWindowProcW(self.previous,hwnd,msg,wparam,lparam)
        self.callback=proc(callback)
        self.previous=user.SetWindowLongPtrW(self.hwnd,-4,ctypes.cast(self.callback,ctypes.c_void_p).value)
        self.notification=user.RegisterDeviceNotificationW(self.hwnd,ctypes.byref(self.filter),4)
        record('usb_monitor_started',registered=bool(self.notification),scope='Windows device notification; no serial open')

    def close(self):
        if self.hwnd:
            self.user.SetWindowLongPtrW(self.hwnd,-4,self.previous)
            if self.notification:self.user.UnregisterDeviceNotification(self.notification)
            self.hwnd=None
