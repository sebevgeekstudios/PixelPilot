"""Opens the real main screen, without a display, and goes through a boot, the news, a drive, its recap, what you can tap and the switches."""
import os, sys, time, tempfile
os.environ.update(BIG="1", SCALE="1.0", OFFSCREEN="1")
import raylib_nb as rl
from types import SimpleNamespace as NS
from unittest import mock
from openpilot.common.prefix import OpenpilotPrefix
with OpenpilotPrefix():
  rl.set_config_flags(rl.ConfigFlags.FLAG_WINDOW_HIDDEN)
  from openpilot.system.ui.lib.application import gui_app
  from openpilot.selfdrive.ui.ui_state import ui_state, device
  gui_app.init_window("p", fps=20)
  from openpilot.selfdrive.ui.sunnypilot.layouts import boot_intro
  from openpilot.selfdrive.ui.layouts import main as M
  from openpilot.selfdrive.ui.body.layouts.onroad import BodyLayout
  M.OnboardingWindow=lambda: NS(completed=True)
  real=boot_intro.time.monotonic; boot_intro.time=NS(monotonic=lambda: 40.0)
  T=[100.0]; vars(rl)["get_time"]=lambda: T[0]; vars(rl)["get_frame_time"]=lambda: .05
  main=M.MainLayout(); mem=ui_state.drive_memory; mem._path=tempfile.mktemp()
  it=gui_app.render()
  top=lambda: type(gui_app.get_active_widget()).__name__
  def run(sec):
    for _ in range(int(sec*20)): next(it); T[0]+=.05
  assert top()=="BootIntro", top(); run(2); assert top()=="BootIntro"; run(5); assert top()=="WhatsNew", top(); print("boot intro comes and goes, then what is new")
  opt=ui_state.pixel_options; mid=NS(x=1000,y=500)
  ui_state.ignition=True; run(.1); assert top()=="MainLayout"; assert opt.news_seen==0; ui_state.ignition=False; run(.2); assert top()=="WhatsNew"; print("comes back when you had no time to read it")
  gui_app.get_active_widget()._handle_mouse_release(mid); run(.2); assert top()=="MainLayout" and opt.news_seen>0; print("a tap closes it for good")
  from openpilot.selfdrive.ui.sunnypilot.layouts.parked_screens import show_boot_intro
  boot_intro.time=NS(monotonic=lambda: 4000.0); show_boot_intro(); assert top()=="MainLayout"; print("not after a restart of the interface")
  # a drive: fed to the memory straight, the screen sees started/ignition
  sm=ui_state.sm
  class LiveSM:
    def __getitem__(s,k): return NS(vEgo=20.,vEgoCluster=20.,aEgo=0.) if k=="carState" else sm[k]
    valid=dict.fromkeys(sm.data,False); recv_time=sm.recv_time; logMonoTime=sm.logMonoTime
  now=real()
  def drive():
    st=NS(sm=LiveSM(),started=True,ignition=True,params=ui_state.params,is_metric=False,status=NS(value="engaged"),received_since_started=lambda _:True)
    for i in range(601): mem.update(st, now-601+i)
    st.started=st.ignition=False; mem.update(st, now); assert not mem.failed
  drive(); main._current_mode=M.MainState.SETTINGS; run(.2); assert top()=="MainLayout"; main._current_mode=M.MainState.HOME; print("not over settings")
  run(.2); assert top()=="DriveRecap", top(); assert device.interactive_timeout==60; run(12); assert top()=="DriveRecap"; print("recap up, page", gui_app.get_active_widget()._page)
  ui_state.ignition=True; run(.1); assert top()=="MainLayout"; assert device.interactive_timeout!=60; ui_state.ignition=False; run(1); assert top()=="MainLayout"; print("closes when the car goes on, shown once")
  drive(); run(.2); assert top()=="DriveRecap"; device._awake=False; run(.1); assert top()=="MainLayout"; device._awake=True; print("closes when the screen goes dark")
  drive()
  from openpilot.selfdrive.ui.sunnypilot.layouts.drive_recap import DriveRecap
  with mock.patch.object(DriveRecap,"_draw",side_effect=RuntimeError("test")): run(.3); assert top()=="MainLayout"
  print("a broken recap closes"); 
  import datetime
  from openpilot.sunnypilot.selfdrive.ui import drive_memory
  from openpilot.sunnypilot.selfdrive.ui.pixel_options import Option
  h=main._home_layout; drive_memory.today=lambda p: datetime.date(2026,12,24); h._scene._refreshed=float("-inf")
  h._refresh=lambda: None; type(ui_state.prime_state).is_paired=lambda s: True; mem.take_finished(); run(.2)
  def tap(button):
    b=getattr(h._scene,button); assert b is not None, button; h._handle_mouse_release(NS(x=b.x+b.width/2,y=b.y+b.height/2)); run(.2)
  tap("week_button"); assert top()=="FiveWeeks", top(); run(1); assert top()=="FiveWeeks"; gui_app.get_active_widget()._handle_mouse_release(mid); run(.1); assert top()=="MainLayout"; print("five weeks open and close")
  tap("drive_button"); r=gui_app.get_active_widget(); assert top()=="DriveRecap" and r._elapsed>=4.6 and r._page==0, top(); run(8); assert top()=="DriveRecap" and r._page>0; ui_state.ignition=True; run(.1); ui_state.ignition=False; run(.1); assert top()=="MainLayout"; print("the last recap opens again, at the numbers")
  from openpilot.selfdrive.ui.widgets.offroad_alerts import AlertData
  h.offroad_alert.sorted_alerts=[AlertData("x","Update failed. Try again.",1,True)]; h.alert_count=1; run(.1); tap("alert_button"); assert h.current_state.name=="ALERTS"
  h._set_state(type(h.current_state).HOME); h.offroad_alert.sorted_alerts=[]; h.alert_count=0; print("a tap on an alert opens it")
  from openpilot.selfdrive.ui.sunnypilot.layouts.settings.settings import PanelType
  from openpilot.selfdrive.ui.sunnypilot.layouts import parked_screens as ps
  from openpilot.selfdrive.ui.sunnypilot.layouts.settings.pixelpilot import PixelPilotLayout
  def press(b): gui_app.get_active_widget()._handle_mouse_release(NS(x=b.x+b.width/2,y=b.y+b.height/2)); run(.1)
  ps.show_car_color(); run(.2); assert top()=="CarColor"; c=gui_app.get_active_widget()
  for name in list(c.swatches): press(c.swatches[name]); assert opt.car_color==name and top()=="CarColor"
  press(c.done); assert top()=="MainLayout"; print("every car color can be picked")
  ps.show_birthday(); run(.2); b=gui_app.get_active_widget(); assert top()=="Birthday"; press(b.buttons["month-"]); press(b.buttons["day-"]); press(b.buttons["save"]); assert opt.birthday==(12,31) and top()=="MainLayout"
  ps.show_birthday(); run(.2); b=gui_app.get_active_widget(); press(b.buttons["remove"]); assert opt.birthday is None and top()=="MainLayout"; print("a birthday can be given and taken back")
  from openpilot.system.ui.widgets import DialogResult
  assert mem.last is not None and os.path.exists(mem._path)
  PixelPilotLayout._ask_to_clear(); run(.1); assert top()=="ConfirmDialog"; gui_app.get_active_widget()._cancel_button_callback(); run(.1); assert mem.last is not None and os.path.exists(mem._path)
  PixelPilotLayout._ask_to_clear(); run(.1); gui_app.get_active_widget()._confirm_button_callback(); run(.2); assert top()=="MainLayout" and mem.last is None and not os.path.exists(mem._path) and ps._route is None and h._scene.week_button is None; print("drive data is erased only after you confirm")
  mem.log.total=(99*1609.344,0.0); drive(); run(.2); assert top()=="DriveRecap" and mem.recent[1].milestone.number==100; run(12); assert top()=="DriveRecap" and gui_app.get_active_widget()._page>0; ui_state.ignition=True; run(.1); ui_state.ignition=False; run(.1); print("a milestone comes up in the recap")
  st=main._layouts[M.MainState.SETTINGS]; st.set_current_panel(PanelType.PIXELPILOT); main._set_current_layout(M.MainState.SETTINGS); run(.3)
  for o in Option: st._panels[PanelType.PIXELPILOT].instance._switches[o].action_item.toggle._handle_mouse_release(mid); assert not opt.on(o), o
  run(.2); main._set_current_layout(M.MainState.HOME); run(.2); assert h._scene.week_button is None and top()=="MainLayout"
  drive(); run(.3); assert top()=="MainLayout"; assert mem.recent is not None; boot_intro.time=NS(monotonic=lambda: 40.0); show_boot_intro(); assert top()=="MainLayout"; print("every switch switches off")
  for o in Option: opt.set(o,True)
  run(.2); assert h._scene.week_button is not None; print("and on again")
  with mock.patch.object(type(h._scene),"draw_background",side_effect=RuntimeError("test")): run(.1)
  assert h._scene is None; run(.2); print("a broken scene leaves the stock home")
sys.stdout.flush(); os._exit(0)
