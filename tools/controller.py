"""Explicit serial keyboard input with recoverable connection state; no game rules."""
import argparse
import collections
from datetime import datetime
import importlib.metadata
import json
import os
from pathlib import Path
import sys
import time
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from controller_support import Preferences, Replay, Music, UsbNotifications, load_trace, export_rtl

ROOT = Path(sys.executable).resolve().parent if getattr(sys,'frozen',False) else Path(__file__).resolve().parents[1]
RESOURCES = Path(getattr(sys,'_MEIPASS',ROOT))


class Diagnostics:
    def __init__(self, path):
        self.path = Path(path)
        self.failed = False
        self.started = time.monotonic()

    def __call__(self, event, **details):
        try:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            record = {'time': datetime.now().astimezone().isoformat(), 'ms':round((time.monotonic()-self.started)*1000), 'event': event, **details}
            with self.path.open('a', encoding='utf-8') as stream:
                stream.write(json.dumps(record, ensure_ascii=False) + '\n')
        except OSError:
            self.failed = True


def port_details(list_ports):
    return [{name: getattr(port, name, None) for name in
             ('device', 'description', 'hwid', 'vid', 'pid', 'serial_number', 'location')}
            for port in list_ports.comports()]


class SerialSession:
    """No implicit open/retry. Connect is called only for explicit user actions."""
    def __init__(self, factory, enumerate_ports, port, record, errors):
        self.factory = factory
        self.enumerate_ports = enumerate_ports
        self.port = port
        self.record = record
        self.errors = errors
        self.link = None
        self.pending = collections.deque()
        self.sent = self.confirmed = self.lost = self.unexpected = 0
        self.last_rtt = None
        self.last_probe = 0.0
        self.last_error = ''
        self.generation = 0
        self.disconnects = 0
        self.connected_since = None

    def ports(self):
        try:
            return self.enumerate_ports()
        except OSError as error:
            self.record('port_enumeration_error', error=repr(error))
            return []

    def disconnect(self, reason='closed', error=None):
        link, self.link = self.link, None
        self.connected_since = None
        self.lost += len(self.pending)
        self.pending.clear()
        self.last_rtt = None
        if link is not None:
            try:
                link.close()
            except self.errors as close_error:
                self.record('close_error', error=repr(close_error))
        if error is not None:
            self.last_error = str(error)
            self.disconnects += 1
        self.record(reason, port=self.port, error=repr(error) if error is not None else None,
                    sent=self.sent, confirmed=self.confirmed, lost=self.lost,
                    available_ports=self.ports())

    def connect(self, port):
        if self.link is not None:
            self.disconnect('manual_reconnect')
        self.port = port
        self.last_error = ''
        self.record('connect_requested', port=port, available_ports=self.ports())
        try:
            self.link = self.factory(port, 115200, timeout=0, write_timeout=0.05)
        except self.errors as error:
            self.disconnect('open_error', error)
            return False
        self.generation += 1
        self.connected_since=time.monotonic()
        self.last_probe = time.monotonic()
        self.record('connected', port=port, generation=self.generation)
        return self.send('x?')  # Stop the old direction; never replay held keys.

    def send(self, value):
        if self.link is None:
            return False
        raw = value.encode('ascii')
        try:
            written = self.link.write(raw)
            if written != len(raw):
                raise OSError(f'Short serial write: {written}/{len(raw)} bytes')
        except self.errors as error:
            self.disconnect('write_error', error)
            return False
        stamp = time.monotonic()
        self.sent += len(raw)
        self.record('tx', hex=raw.hex(), bytes=len(raw), generation=self.generation)
        for byte in raw:
            self.pending.append((byte, stamp))
        while len(self.pending) > 256:
            self.pending.popleft()
            self.lost += 1
        return True

    def poll(self):
        if self.link is None:
            return
        try:
            # Nonblocking read already queries the Win32 queue. Avoid querying
            # in_waiting and reading the same queue a second time.
            data = self.link.read(256)
        except self.errors as error:
            self.disconnect('read_error', error)
            return
        now = time.monotonic()
        if data:self.record('rx',hex=data.hex(),bytes=len(data),generation=self.generation)
        for value in data:
            match = next((i for i, item in enumerate(self.pending) if item[0] == value), None)
            if match is None:
                self.unexpected += 1
                continue
            for _ in range(match):
                self.pending.popleft()
                self.lost += 1
            _, stamp = self.pending.popleft()
            self.confirmed += 1
            self.last_rtt = (now - stamp) * 1000
        expired = 0
        while self.pending and now - self.pending[0][1] > 1.0:
            self.pending.popleft()
            expired += 1
        if expired:
            self.lost += expired
            self.last_rtt = None
            self.record('echo_timeout', port=self.port, expired=expired)
        if now - self.last_probe >= 1.0:
            self.last_probe = now
            self.send('?')  # Ignored by game; detects idle/reset link failures.

    def status(self):
        if self.link is None:
            if self.generation==0 and not self.last_error:
                return '尚未连接：请从下拉列表选择板卡 COM，再点“重新连接”。列表为空时先检查供电和 USB 枚举。'
            return '串口已断开，按键已清空。检查 USB 后点击“重新连接”。\n' + self.last_error
        delay = f'{self.last_rtt:.1f}ms' if self.last_rtt is not None else '--'
        note = '链路已回显' if self.last_rtt is not None else '等待回显，请确认已下载新版位流'
        return (f'{self.port} | 发送 {self.sent} / 回显 {self.confirmed} / 未确认 {self.lost} | '
                f'主机往返 {delay}\n{note}；重连后需松开并重新按键。')


def probe_link(link, count, timeout=5.0, reset_input=True):
    if not 1 <= count <= 4096:
        raise ValueError('count must be 1..4096')
    payload = (b'?~{}[]' * ((count + 5) // 6))[:count]
    if reset_input and hasattr(link, 'reset_input_buffer'):
        link.reset_input_buffer()
    started = time.monotonic()
    written = link.write(payload)
    if written != count:
        raise OSError(f'Short serial write: {written}/{count} bytes')
    received = bytearray()
    while len(received) < count and time.monotonic() - started < timeout:
        received.extend(link.read(max(1, min(4096, count - len(received)))))
        if len(received) < count:
            time.sleep(0.001)
    return {'test': 'UART echo', 'passed': bytes(received) == payload, 'sent_bytes': count,
            'received_bytes': len(received), 'elapsed_host_ms': round((time.monotonic() - started) * 1000, 3),
            'evidence_level': 'Actual host UART round trip; does not measure VGA or physical clock frequency',
            'physical_hz_measured': None, 'hardware_opened': True}


def run_window(session, log_path, *, autoconnect=True, preferences=None, music_path=None, usb_monitor=False, ui_self_test=False):
    win = tk.Tk()
    win.title('异星沙盒 · Minisys 游戏控制器 v0.19')
    win.geometry('960x680')
    pressed, oneshot, repeated, blocked = set(), set(), set(), set()
    last_sent = {}
    last_direction = ''
    closed = False
    replay = None
    music = Music(music_path) if music_path else None
    monitor = None
    text = ('游戏画面显示在板卡 VGA 显示器上，本窗口用于键盘控制。\n\n'
            'A / D 移动，W / 空格 跳跃 / 爬梯，J 单次使用工具\n'
            '1–6 选择工具（储备4份解锁6岩浆），I / K / F 瞄准\n'
            'E：左上基地/中部营地存入并补给；右下飞船仅供撤离；P 暂停\n'
            'M 板卡静音；标题L换地图；BANK 8开始90秒撤离\n'
            '随身C最多4，负重减速；救援罐保留在安全落脚点，危险时转营地/基地\n'
            '失败R保留世界重试；游玩/暂停双击R清空任务重开\n\n'
            '点击此窗口后操作，保持 VGA 显示器连接。\n'
            '断线后先松开按键，再重新连接；不会自动换端口或恢复旧动作。\n'
            '串口回显确认收到字节，动作结果请看 VGA。')
    ttk.Label(win, text=text, justify='left', padding=18, font=('Microsoft YaHei UI', 12)).pack(anchor='w')
    controls = ttk.Frame(win, padding=10)
    controls.pack(anchor='w')
    last_port=session.port or (preferences.data.get('last_port','') if preferences else '')
    port_var = tk.StringVar(value=last_port)
    port_box = ttk.Combobox(controls, textvariable=port_var, width=24, state='readonly')
    port_box.pack(side='left', padx=5)
    def open_manual():
        guide = ROOT / '游戏说明书.pdf'
        if not guide.is_file():
            messagebox.showinfo('游戏说明书', '请将完整下板包解压到同一目录，说明书与控制器EXE放在一起。')
            return
        os.startfile(str(guide))
    ttk.Button(controls, text='游戏说明书', command=open_manual).pack(side='left', padx=5)
    status = ttk.Label(win, text='', padding=12, wraplength=860)
    status.pack(anchor='w')

    def clear_keys(block_held=True):
        nonlocal last_direction
        if block_held:
            blocked.update(pressed | oneshot)
        pressed.clear()
        oneshot.clear()
        repeated.clear()
        last_sent.clear()
        last_direction = ''

    def send(value):
        if not session.send(value):
            clear_keys()
            return False
        return True

    def refresh():
        ports=session.ports();port_box.configure(values=[item['device'] for item in ports])
        if not autoconnect and port_var.get() not in [item['device'] for item in ports]:port_var.set('')

    def reconnect():
        clear_keys()
        selected = port_var.get().strip().upper()
        if not (selected.startswith('COM') and selected[3:].isdigit()):
            status.configure(text='请明确选择 COM 端口，例如 COM26。')
            return
        if session.connect(selected) and preferences:preferences.save_port(selected)
        status.configure(text=session.status())
        win.focus_set()

    ttk.Button(controls, text='刷新端口', command=refresh, takefocus=False).pack(side='left', padx=5)
    ttk.Button(controls, text='重新连接', command=reconnect, takefocus=False).pack(side='left', padx=5)
    if music:
        music_on=tk.BooleanVar(value=False)
        def change_music():
            try:music.set(music_on.get())
            except (OSError,RuntimeError) as error:
                music_on.set(False);session.record('audio_error',error=repr(error));status.configure(text='本机音频不可用，键盘控制仍可使用。')
        ttk.Checkbutton(controls,text='本机背景音乐',variable=music_on,command=change_music,takefocus=False).pack(side='left',padx=6)
    extra=ttk.Frame(win,padding=10);extra.pack(anchor='w')
    def stop_replay():
        nonlocal replay
        if replay:replay.active=False
        replay=None;clear_keys();send('x')
    def begin_replay():
        nonlocal replay
        if session.link is None:status.configure(text='先选端口并连接，再回放。');return
        path=filedialog.askopenfilename(title='选择控制器 JSONL 字节录制',filetypes=[('录制日志','*.jsonl')])
        if not path:return
        try:events=load_trace(path)
        except (OSError,ValueError) as error:messagebox.showerror('录制无效',str(error));return
        if messagebox.askyesno('回放按键','回放会发送录制的游戏按键。请确认 FPGA 处于与录制相同的初始状态。'):
            clear_keys();replay=Replay(events)
    def new_campaign():
        if session.link is not None and messagebox.askyesno('新任务','清除世界、储备、营地、救援罐和本次统计，开始新任务？'):
            clear_keys();send('nn')
    ttk.Button(extra,text='回放录制',command=begin_replay,takefocus=False).pack(side='left',padx=5)
    ttk.Button(extra,text='停止回放',command=stop_replay,takefocus=False).pack(side='left',padx=5)
    ttk.Button(extra,text='新任务（清进度）',command=new_campaign,takefocus=False).pack(side='left',padx=5)
    ttk.Label(win, text='诊断日志：' + str(log_path), padding=12, wraplength=860).pack(anchor='w')

    def keydown(event):
        if getattr(event, 'widget', None) is port_box:
            return
        key = event.keysym.lower()
        if key in blocked:
            return
        if replay and replay.active:
            if key=='escape':stop_replay()
            return
        if session.link is None:
            blocked.add(key)
            return
        if key in ('a', 'd', 'w'):
            if key not in pressed:
                pressed.add(key)
                repeated.discard(key)
                if send(key):
                    last_sent[key] = time.monotonic()
        elif key not in oneshot:
            oneshot.add(key)
            mapping = {'space': 'w', 'e': 'e', 'return': 'e', 'p': 'p', 'r': 'r', 'm':'m',
                       'j':'j', 'l':'l', 'i': 'i', 'k': 'k', 'f': 'f', **{str(i): str(i) for i in range(1, 7)}}
            if key in mapping:
                send(mapping[key])

    def keyup(event):
        key = event.keysym.lower()
        pressed.discard(key)
        oneshot.discard(key)
        blocked.discard(key)

    def focusout(event):
        def check_focus():
            if not closed and win.focus_displayof() is None:
                clear_keys()
                send('x')
        win.after_idle(check_focus)

    def heartbeat():
        nonlocal last_direction
        if closed:
            return
        session.poll()
        if session.link is None:
            clear_keys()
        else:
            now = time.monotonic()
            if replay and replay.active:replay.advance(send)
            direction = 'd' if 'd' in pressed else 'a' if 'a' in pressed else ''
            if direction:
                if now - last_sent.get(direction, now) >= 0.025 and send(direction):
                    last_sent[direction] = now
                    repeated.add(direction)
            elif last_direction in repeated:
                send('x')
            for key in ('w',):
                if key in pressed and now - last_sent.get(key, now) >= 0.025 and send(key):
                    last_sent[key] = now
                    repeated.add(key)
            last_direction = direction
            repeated.intersection_update(pressed)
        status.configure(text=session.status()+(' | 正在回放；Esc停止' if replay and replay.active else ''))
        win.after(10, heartbeat)

    def close():
        nonlocal closed
        closed = True
        send('x')
        deadline=time.monotonic()+0.2
        while session.link is not None and session.pending and time.monotonic()<deadline:
            session.poll()
            if session.pending:time.sleep(0.001)
        if music and music.enabled:
            try:music.set(False)
            except (OSError,RuntimeError) as error:session.record('audio_error',error=repr(error))
        if monitor:monitor.close()
        session.record('session_summary',sent=session.sent,confirmed=session.confirmed,lost=session.lost,
                       unexpected=session.unexpected,pending=len(session.pending),disconnects=session.disconnects,
                       continuous_connected_seconds=round(time.monotonic()-session.connected_since,3) if session.connected_since is not None else 0)
        session.disconnect('window_closed')
        win.destroy()

    win.bind('<KeyPress>', keydown)
    win.bind('<KeyRelease>', keyup)
    win.bind('<FocusOut>', focusout)
    win.protocol('WM_DELETE_WINDOW', close)
    refresh()
    if autoconnect:reconnect()
    else:status.configure(text='从下拉列表选择板卡串口，点击“重新连接”。启动不会自动打开串口。')
    if usb_monitor:
        try:monitor=UsbNotifications(win,session.record,session.ports)
        except (OSError,AttributeError) as error:session.record('usb_monitor_error',error=repr(error))
    if ui_self_test:
        win.withdraw();win.after(250,close)
    win.after(10, heartbeat)
    win.mainloop()
    return 0


def main():
    ap = argparse.ArgumentParser(description='Minisys FPGA game keyboard controller')
    ap.add_argument('--port','-Port', help='Explicit Windows COM name, e.g. COM26')
    ap.add_argument('--self-test','-SelfTest', action='store_true', help='Check dependencies; do not open hardware')
    ap.add_argument('--ui-self-test',action='store_true',help='Build a hidden GUI, close it, and never open hardware')
    ap.add_argument('--export-rtl',type=Path,help='Export recorded TX bytes for the RTL replay test; no hardware')
    ap.add_argument('--trace',type=Path,help='Input JSONL recording for --export-rtl')
    ap.add_argument('--max-ms',type=float)
    ap.add_argument('--soak-seconds',type=int,help='Explicit selected-port transport soak; sends ignored probe bytes only')
    ap.add_argument('--probe','-Probe', action='store_true', help='Explicit UART echo test; requires --port')
    ap.add_argument('--count', type=int, default=256)
    ap.add_argument('--report', type=Path)
    ap.add_argument('--log', type=Path, help='JSONL diagnostics; defaults to controller_logs/')
    ap.add_argument('--list','-List', action='store_true', help='List ports only; do not open one')
    ap.add_argument('port_name',nargs='?',help='Legacy -Probe COM26 explicit selection')
    args = ap.parse_args()
    if args.port is None:args.port=args.port_name
    if args.export_rtl:
        if not args.trace:ap.error('--export-rtl needs --trace')
        count=export_rtl(args.trace,args.export_rtl,args.max_ms)
        if sys.stdout:print('EXPORTED_RTL_BYTES',count)
        return 0
    try:
        import serial
        from serial.tools import list_ports
    except ImportError:
        print('缺少 pyserial。请运行 START_CONTROLLER.cmd。')
        return 2
    if args.self_test:
        result={'python':sys.executable,'pyserial':importlib.metadata.version('pyserial'),'hardware_opened':False,'frozen':bool(getattr(sys,'frozen',False)),'version':'0.19'}
        if args.report:args.report.write_text(json.dumps(result,ensure_ascii=False),encoding='utf-8')
        if sys.stdout:print(json.dumps(result,ensure_ascii=False))
        return 0
    if args.list:
        for port in list_ports.comports():
            print(port.device, port.description)
        return 0
    log_path = args.log or ROOT / 'controller_logs' / (datetime.now().strftime('%Y%m%d_%H%M%S_') + str(os.getpid()) + '.jsonl')
    record = Diagnostics(log_path)
    record('session_start', version='0.19', python=sys.executable, pid=os.getpid(),
           pyserial=importlib.metadata.version('pyserial'), port=args.port,is_simulation=args.ui_self_test)
    errors = (serial.SerialException, OSError)
    if args.probe or args.soak_seconds:
        if not args.port:ap.error('Explicit --port is required for a probe/soak')
        if args.soak_seconds is not None and not 1<=args.soak_seconds<=86400:ap.error('soak seconds must be 1..86400')
        link = None
        try:
            link = serial.Serial(args.port, 115200, timeout=0, write_timeout=0.2)
            if args.soak_seconds:
                started=time.monotonic();sent=received=rounds=0;ok=True
                link.reset_input_buffer()
                while time.monotonic()-started<args.soak_seconds:
                    sample=probe_link(link,args.count,reset_input=False);sent+=sample['sent_bytes'];received+=sample['received_bytes'];rounds+=1
                    record('soak_sample',**sample)
                    if not sample['passed']:ok=False;break
                    time.sleep(0.05)
                time.sleep(0.05)
                extra=link.read(4096)
                if extra:received+=len(extra);ok=False;record('soak_extra_bytes',hex=extra.hex())
                result={'test':'UART transport soak, ignored bytes only','passed':ok and sent==received,'sent_bytes':sent,'received_bytes':received,'rounds':rounds,'duration_seconds':round(time.monotonic()-started,3),'hardware_opened':True,'physical_hz_measured':None}
            else:result = probe_link(link, args.count)
            result.update(port=args.port, python=sys.executable)
        except errors as error:
            record('probe_error', error=repr(error), available_ports=port_details(list_ports))
            result = {'test': 'UART echo', 'passed': False, 'error': str(error), 'port': args.port,
                      'hardware_opened': link is not None}
        finally:
            if link is not None:
                try:
                    link.close()
                except errors as error:
                    record('close_error', error=repr(error))
        if args.report:
            args.report.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding='utf-8')
        if sys.stdout:print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0 if result['passed'] else 1
    if args.ui_self_test:
        def forbidden(*a,**k):raise AssertionError('UI self-test attempted to open serial')
        session=SerialSession(forbidden,lambda:[], '',record,errors)
    else:session = SerialSession(serial.Serial, lambda: port_details(list_ports), args.port or '', record, errors)
    result=run_window(session,log_path,autoconnect=bool(args.port) and not args.ui_self_test,
        preferences=Preferences(ROOT/'controller_settings.json'),music_path=RESOURCES/'assets/bgm.wav',usb_monitor=True,ui_self_test=args.ui_self_test)
    if args.ui_self_test and args.report:args.report.write_text(json.dumps({'passed':result==0,'version':'0.19','hardware_opened':False,'frozen':bool(getattr(sys,'frozen',False))}),encoding='utf-8')
    return result


if __name__ == '__main__':
    sys.exit(main())
