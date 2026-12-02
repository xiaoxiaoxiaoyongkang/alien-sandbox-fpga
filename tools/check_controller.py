"""Fault injection for keyboard/reconnect callbacks. Never open a real COM port."""
import hashlib
import json
from pathlib import Path
import tempfile
import types
from unittest.mock import patch
import controller
from controller_support import Preferences, Replay, load_trace, export_rtl


class LinkError(OSError):
    pass


class Link:
    def __init__(self):
        self.incoming = bytearray()
        self.writes = []
        self.read_error = self.write_error = self.close_error = False
        self.closed = False
        self.short_write = False

    def write(self, data):
        if self.write_error:
            raise LinkError('WriteFile failed: access denied')
        self.writes.append(data)
        self.incoming.extend(data)
        return 0 if self.short_write else len(data)

    def read(self, count):
        if self.read_error:
            raise LinkError("ClearCommError failed (PermissionError(13, '拒绝访问。', None, 5))")
        data = bytes(self.incoming[:count])
        del self.incoming[:count]
        return data

    def close(self):
        self.closed = True
        if self.close_error:
            raise LinkError('Invalid handle during close')


def check():
    now = [0.0]
    events, opened = [], []

    def record(event, **details):
        events.append((event, details))

    def factory(*args, **kwargs):
        link = Link()
        opened.append((args[0], link))
        return link

    def session():
        return controller.SerialSession(factory, lambda: [{'device': 'FAKE'}], 'FAKE', record, (LinkError, OSError))

    with patch.object(controller.time, 'monotonic', lambda: now[0]):
        s = session()
        assert s.link is None and not opened  # Construction must not open a port.
        assert s.connect('FAKE')
        first = s.link
        s.poll()
        assert s.confirmed == 2 and not s.pending
        first.read_error = first.close_error = True
        s.poll()
        assert s.link is None and first.closed and not s.pending
        for _ in range(20):
            s.poll()
            assert not s.send('d')
        assert len(opened) == 1  # No retry loop and no writes on invalid handles.
        assert s.connect('FAKE')
        assert s.link.writes == [b'x?']
        s.link.write_error = True
        assert not s.send('j') and s.link is None
        assert s.connect('FAKE')
        s.link.short_write = True
        assert not s.send('d') and s.link is None
        assert s.connect('FAKE')
        s.poll()
        s.send('adj')
        del s.link.incoming[0]  # One missing byte must not poison every later echo.
        before = s.confirmed
        s.poll()
        assert s.confirmed == before + 2 and not s.pending and s.lost > 0
        s.send('d')
        s.link.incoming.clear()
        now[0] = 1.2
        s.poll()
        assert any(e[0] == 'echo_timeout' for e in events)
        s.poll()
        assert s.last_rtt is not None
        for _ in range(400):
            s.send('a')
        assert len(s.pending) == 256
        s.disconnect()
        denied = controller.SerialSession(lambda *a, **k: (_ for _ in ()).throw(LinkError('Port is busy')),
                                          lambda: [], 'FAKE', record, (LinkError, OSError))
        assert not denied.connect('FAKE') and denied.link is None
        assert controller.probe_link(Link(), 256)['passed']

        # Exercise the real window callbacks using fake widgets/links.
        commands, boxes = {}, []

        class Widget:
            def __init__(self, *args, **kwargs):
                self.options = kwargs
                if 'command' in kwargs:
                    commands[kwargs['text']] = kwargs['command']

            def pack(self, **kwargs):
                pass

            def configure(self, **kwargs):
                self.options.update(kwargs)

        class Combo(Widget):
            def __init__(self, *args, **kwargs):
                super().__init__(*args, **kwargs)
                boxes.append(self)

        class Var:
            def __init__(self, value):
                self.value = value

            def get(self):
                return self.value
            def set(self,value):self.value=value

        class Window:
            def __init__(self):
                self.callbacks = {}
                self.focused = True

            def title(self, *args):pass
            def geometry(self, *args):pass
            def focus_set(self):self.focused = True
            def focus_displayof(self):return self if self.focused else None
            def after_idle(self, callback):callback()
            def bind(self, name, callback):self.callbacks[name] = callback
            def protocol(self, name, callback):self.callbacks[name] = callback
            def after(self, delay, callback):self.timer = callback
            def destroy(self):pass

            def mainloop(self):
                def key(kind, name, widget=None):
                    self.callbacks[kind](types.SimpleNamespace(keysym=name, widget=widget))

                first = gui.link
                for name in ('d', 'a', 'w', 'j'):
                    key('<KeyPress>', name)
                    key('<KeyPress>', name)
                    self.timer()
                    key('<KeyRelease>', name)
                    self.timer()
                assert first.writes == [b'x?', b'd', b'a', b'w', b'j']
                key('<KeyPress>', 'd')
                now[0] = 0.024
                self.timer()
                assert first.writes[-2:] == [b'j', b'd']
                now[0] = 0.025
                self.timer()
                key('<KeyRelease>', 'd')
                self.timer()
                assert first.writes[-3:] == [b'd', b'd', b'x']
                key('<KeyPress>', 'd')
                first.read_error = True
                self.timer()
                assert gui.link is None and first.closed
                key('<KeyPress>', 'd')  # Auto-repeat from held key during outage.
                commands['重新连接']()
                second = gui.link
                for _ in range(10):
                    now[0] += 0.05
                    self.timer()
                key('<KeyPress>', 'd')
                assert second.writes == [b'x?'], 'Held direction replayed after reconnect'
                key('<KeyRelease>', 'd')
                key('<KeyPress>', 'd')
                assert second.writes[-1] == b'd'
                key('<KeyRelease>', 'd')
                count = len(second.writes)
                key('<KeyPress>', '2', boxes[0])
                key('<KeyRelease>', '2', boxes[0])
                assert len(second.writes) == count, 'Editing port name sent a tool command'
                for name in ('6','m','l'):
                    key('<KeyPress>',name);key('<KeyRelease>',name)
                assert second.writes[-3:]==[b'6',b'm',b'l'], 'New board controls not forwarded'
                key('<KeyPress>','j');key('<KeyPress>','j')
                count=len(second.writes)
                for _ in range(5):now[0]+=0.05;self.timer()
                assert len(second.writes)==count, 'Held J repeated a stroke'
                key('<KeyRelease>','j')
                key('<KeyPress>', 'd')
                second.write_error = True
                now[0] += 0.06
                self.timer()
                assert gui.link is None
                commands['重新连接']()
                third = gui.link
                self.focused = False
                self.callbacks['<FocusOut>'](None)
                assert third.writes[-1] == b'x'
                self.callbacks['WM_DELETE_WINDOW']()
                assert third.closed

        gui = controller.SerialSession(factory, lambda: [{'device': 'COM26'}], 'COM26', record, (LinkError, OSError))
        now[0] = 0.0
        with patch.object(controller.tk, 'Tk', Window), patch.object(controller.tk, 'StringVar', Var), \
             patch.object(controller.ttk, 'Label', Widget), patch.object(controller.ttk, 'Frame', Widget), \
             patch.object(controller.ttk, 'Button', Widget), patch.object(controller.ttk, 'Combobox', Combo):
            assert controller.run_window(gui, Path('mock.jsonl')) == 0

    with tempfile.TemporaryDirectory() as directory:
        log = Path(directory) / 'session.jsonl'
        writer = controller.Diagnostics(log)
        writer('read_error', port='FAKE', error='拒绝访问')
        assert json.loads(log.read_text(encoding='utf-8'))['port'] == 'FAKE'
        assert not writer.failed
        writer('tx',hex='6564',bytes=2)
        writer('rx',hex='6564',bytes=2)
        trace=load_trace(log);assert trace==[(0.0,b'ed')]
        target=Path(directory)/'trace.hex';assert export_rtl(log,target)==2
        assert target.read_text().splitlines()==['00000000000065','00000000000064','ffffffffffffff']
        values=[]
        player=Replay(trace);player.advance(lambda data:values.append(data) or True)
        assert values==['ed'] and not player.active
        prefs=Preferences(Path(directory)/'prefs.json');prefs.save_port('COM26')
        assert Preferences(prefs.path).data['last_port']=='COM26'
    assert any(e[0] == 'close_error' for e in events)
    return {'passed': True, 'hardware_opened': False, 'echo_probe_mocked': True,
            'quick_taps_between_heartbeat_samples': 4, 'hold_renewal_at_25ms': True,'ui_heartbeat_ms':10,
            'host_repeat_suppressed': True, 'read_write_close_open_short_write_errors': True,
            'window_survives_disconnect': True, 'manual_reconnect_no_held_key_replay': True,
            'no_automatic_port_open_or_retry': True, 'missing_echo_resynchronizes': True,
            'pending_queue_bounded': 256, 'diagnostic_jsonl_validated': True,'byte_ms_recording_and_rtl_export':True,'last_port_preferences':True}


if __name__ == '__main__':
    root = Path(__file__).resolve().parents[1]
    result = check()
    result['version'] = json.loads((root / 'project.json').read_text(encoding='utf-8'))['version']
    result['source_sha256'] = {name: hashlib.sha256((root / name).read_bytes()).hexdigest()
                              for name in ['tools/controller.py', 'tools/controller_support.py','tools/check_controller.py']}
    (root / 'build/reports').mkdir(parents=True, exist_ok=True)
    (root / 'build/reports/controller_validation.json').write_text(json.dumps(result, indent=2), encoding='utf-8')
    print(result)
    print('CONTROLLER_PASS')
