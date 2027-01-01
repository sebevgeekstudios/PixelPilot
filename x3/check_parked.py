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
  present,frames=rl.end_drawing,[0]  # showing the hidden window is slow on a computer. All is drawn, and one in ten is shown
  def end_drawing():
    frames[0]+=1
    if frames[0]%10==0: present()
  vars(rl)["end_drawing"]=end_drawing
  main=M.MainLayout(); mem=ui_state.drive_memory; mem._path=tempfile.mktemp()
  it=gui_app.render()
  top=lambda: type(gui_app.get_active_widget()).__name__
  def run(sec):
    for _ in range(int(sec*20)): next(it); T[0]+=.05
  assert top()=="BootIntro", top(); run(2); assert top()=="BootIntro"; run(5); assert top()=="WhatsNew", top(); print("boot intro comes and goes, then what is new")
  opt=ui_state.pixel_options; mid=NS(x=1000,y=500)
  ui_state.ignition=ui_state.started=True; run(.05); assert top()=="MainLayout"; assert opt.news_seen==0; ui_state.ignition=ui_state.started=False; run(.2); assert top()=="WhatsNew"; print("comes back when you had no time to read it")
  gui_app.get_active_widget()._handle_mouse_release(mid); run(.2); assert top()=="MainLayout" and opt.news_seen>0; print("a tap closes it for good")
  from openpilot.selfdrive.ui.sunnypilot.layouts.parked_screens import show_boot_intro
  boot_intro.time=NS(monotonic=lambda: 4000.0); show_boot_intro(); assert top()=="MainLayout"; print("not after a restart of the interface")
  # a drive: fed to the memory straight, the screen sees started/ignition
  sm=ui_state.sm
  class LiveSM:
    def __getitem__(s,k): return NS(vEgo=20.,vEgoCluster=20.,aEgo=0.) if k=="carState" else sm[k]
    valid=dict.fromkeys(sm.data,False); recv_time=sm.recv_time; logMonoTime=sm.logMonoTime
  now=real()
  def skip(sec):  # as run, in bigger steps
    for _ in range(int(sec*2)): next(it); T[0]+=.5
  def drive():
    now=real()  # a recap only comes up right after the drive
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
  tap("drive_button"); r=gui_app.get_active_widget(); assert top()=="DriveRecap" and r._elapsed>=4.6 and r._page==0, top(); run(8); assert top()=="DriveRecap" and r._page>0; ui_state.started=True; run(.05); ui_state.started=False; run(.1); assert top()=="MainLayout"; print("the last recap opens again, at the numbers")
  from openpilot.selfdrive.ui.widgets.offroad_alerts import AlertData
  h.offroad_alert.sorted_alerts=[AlertData("x","Update failed. Try again.",1,True)]; h.alert_count=1; run(.1); tap("alert_button"); assert h.current_state.name=="ALERTS"
  h._set_state(type(h.current_state).HOME); h.offroad_alert.sorted_alerts=[]; h.alert_count=0; print("a tap on an alert opens it")
  # an update that is ready: the prompt and the settings tell what is in it, and not what sunnypilot's changelog says
  from openpilot.sunnypilot.selfdrive.ui import update_notes as un
  up=tempfile.mkdtemp(); os.environ["UPDATER_STAGING_ROOT"]=up; os.makedirs(os.path.dirname(f"{up}/finalized/{un.HERE}"))
  open(f"{up}/finalized/{un.HERE}","w").write(f"NOTES = ({un.NOTES[0][0]+1}, ('Something new',)),\n")
  P=ui_state.params
  for k,v in (("UpdaterCurrentDescription","2026.003.000 / pixelpilot / 1111111 / Dec 25"),("UpdaterNewDescription","2026.003.000 / pixelpilot / 2222222 / Dec 26"),("UpdaterNewReleaseNotes",b"<h1>sunnypilot Version 2026.002.000</h1>"),("UpdateAvailable",True)): P.put(k,v,block=True)
  assert h.update_alert.refresh(); h.update_available=True; h._set_state(type(h.current_state).UPDATE); run(.3)
  words=[e.content for e in h.update_alert._html_renderer.elements]; assert words[0]=="PixelPilot update" and any("Something new" in w for w in words) and not any("2026.002" in w for w in words), words
  h._set_state(type(h.current_state).HOME); P.put_bool("UpdateAvailable",False,block=True); h.update_available=False; run(.1); print("the update prompt tells what is in the update")
  from openpilot.selfdrive.ui.sunnypilot.layouts.settings.settings import PanelType
  from openpilot.selfdrive.ui.sunnypilot.layouts import parked_screens as ps
  from openpilot.selfdrive.ui.sunnypilot.layouts.settings.pixelpilot import PixelPilotLayout
  def press(b): gui_app.get_active_widget()._handle_mouse_release(NS(x=b.x+b.width/2,y=b.y+b.height/2)); run(.1)
  # the car is on and sunnypilot has not started, as after an install with the car on: what you tap has to stay open until a drive starts
  ui_state.ignition=True
  for show,name in ((ps.show_car_color,"CarColor"),(ps.show_birthday,"Birthday"),(ps.show_whats_new,"WhatsNew"),(ps.show_five_weeks,"FiveWeeks"),(ps.show_last_recap,"DriveRecap")):
    show(); run(1); assert top()==name, f"{name} did not stay open with the car on: {top()}"
    ui_state.started=True; run(.05); assert top()=="MainLayout", f"{name} stayed open on a drive"; ui_state.started=False
  ui_state.ignition=False; run(.1); print("what you open stays open with the car on, and closes when a drive starts")
  # the car is on and in park: home stays, and so do the boot scene and the news. The button at the bottom left or leaving park brings the camera
  from openpilot.selfdrive.ui.layouts.sidebar import HOME_BTN
  pw=ui_state.park_wait; button=NS(x=HOME_BTN.x+HOME_BTN.width/2,y=HOME_BTN.y+HOME_BTN.height/2); road=type(main._layouts[M.MainState.ONROAD])
  with mock.patch.object(road,"_render"):
    def leave_park(): pw.show_driving(); run(.1)
    for leave in (leave_park, lambda: (main._sidebar._handle_mouse_release(button), run(.1))):
      ui_state.ignition=ui_state.started=pw.waiting=True; run(.3); assert main._current_mode==M.MainState.HOME and main._sidebar.is_visible
      boot_intro.time=NS(monotonic=lambda: 40.0); show_boot_intro(); run(1); assert top()=="BootIntro"; run(6); assert top()=="MainLayout"; boot_intro.time=NS(monotonic=lambda: 4000.0)
      seen,opt.news_seen=opt.news_seen,0; run(.1); assert top()=="WhatsNew"; gui_app.get_active_widget()._handle_mouse_release(mid); run(.1); assert top()=="MainLayout" and opt.news_seen==seen
      ps.show_five_weeks(); run(1); assert top()=="FiveWeeks"
      if leave is not leave_park: gui_app.get_active_widget()._handle_mouse_release(mid); run(.1)
      leave(); assert top()=="MainLayout" and main._current_mode==M.MainState.ONROAD and not main._sidebar.is_visible and not pw.waiting
      ui_state.ignition=ui_state.started=False; run(.1); assert main._current_mode==M.MainState.HOME
  print("home stays up until you leave park")
  # back in park during a drive: the recap comes up by itself, once, and leaves with the first thing you have to see
  onroad=lambda: main._current_mode==M.MainState.ONROAD
  st=NS(sm=LiveSM(),started=True,ignition=True,params=P,is_metric=False,status=NS(value="engaged"),received_since_started=lambda _:True); clock=[now+5000]
  def go():
    for i in range(601): clock[0]+=1; mem.update(st,clock[0])
  parked=mock.patch.object(type(pw),"parked_for",side_effect=lambda: 0. if pw.waiting else parked_since[0])
  with mock.patch.object(road,"_render"), parked:
    ui_state.ignition=ui_state.started=True; pw.waiting=False; parked_since=[29.]; go(); run(.2); assert top()=="MainLayout" and onroad()
    parked_since[0]=31.; opt.set(Option.PARK_RECAP,False); run(.2); assert top()=="MainLayout" and onroad(); opt.set(Option.PARK_RECAP,True)
    main._current_mode=M.MainState.SETTINGS; run(.2); assert top()=="MainLayout"; main._current_mode=M.MainState.ONROAD
    run(.1); assert top()=="DriveRecap" and pw.waiting, top(); r=gui_app.get_active_widget(); run(8); assert top()=="DriveRecap"
    pw.show_driving(); run(.1); assert top()=="MainLayout" and onroad(); run(1); assert top()=="MainLayout"  # you left park
    go(); run(.1); assert top()=="DriveRecap"; skip(60); assert top()=="MainLayout" and main._current_mode==M.MainState.HOME and pw.waiting; pw.show_driving(); run(.2); assert onroad()
    go()
    with mock.patch.object(ps,"DriveRecap",side_effect=RuntimeError("test")): run(.2); assert top()=="MainLayout" and onroad() and not pw.waiting
    go(); run(.1); assert top()=="DriveRecap"  # the car goes off while it plays: it plays on, and does not come again
    ui_state.ignition=ui_state.started=st.started=st.ignition=False; pw.waiting=False; mem.update(st,clock[0]+1); run(8); assert top()=="DriveRecap"; skip(50); assert top()=="MainLayout" and not onroad(); run(.2); assert top()=="MainLayout"
  print("a recap in park with the car on, then home until you leave park")
  # nobody touches it: the last page leaves by itself, and what is open is gone before the screensaver
  timeout=lambda: ([f() for f in device._interactive_timeout_callbacks], run(.1))
  drive(); run(.2); assert top()=="DriveRecap"; skip(60); assert top()=="MainLayout"; print("the recap closes by itself")
  for show,name in ((ps.show_five_weeks,"FiveWeeks"),(ps.show_last_recap,"DriveRecap"),(ps.show_whats_new,"WhatsNew")):
    show(); run(.2); ui_state.ignition=True; run(.1); timeout(); assert top()==name,(name,top()); ui_state.ignition=False; run(.1); timeout(); assert top()=="MainLayout",(name,top())
  timeout(); assert top()=="MainLayout"; print("nothing waits behind the screensaver")
  ps.show_car_color(); run(.2); assert top()=="CarColor"; c=gui_app.get_active_widget()
  for name in list(c.swatches): press(c.swatches[name]); assert opt.car_color==name and top()=="CarColor"
  press(c.done); assert top()=="MainLayout"; print("every car color can be picked")
  ps.show_birthday(); run(.2); b=gui_app.get_active_widget(); assert top()=="Birthday"; press(b.buttons["month-"]); press(b.buttons["day-"]); press(b.buttons["save"]); assert opt.birthday==(12,31) and top()=="MainLayout"
  ps.show_birthday(); run(.2); b=gui_app.get_active_widget(); press(b.buttons["remove"]); assert opt.birthday is None and top()=="MainLayout"; print("a birthday can be given and taken back")
  from openpilot.system.ui.widgets import DialogResult
  assert mem.last is not None and os.path.exists(mem._path)
  PixelPilotLayout._ask_to_clear(); run(.1); assert top()=="ConfirmDialog"; gui_app.get_active_widget()._cancel_button_callback(); run(.1); assert mem.last is not None and os.path.exists(mem._path)
  PixelPilotLayout._ask_to_clear(); run(.1); gui_app.get_active_widget()._confirm_button_callback(); run(.2); assert top()=="MainLayout" and mem.last is None and not os.path.exists(mem._path) and ps._route is None and h._scene.week_button is None; print("drive data is erased only after you confirm")
  for _ in range(2): drive()
  h._scene._refreshed=float("-inf"); mem.take_finished(); run(.2); assert h._scene.trip_button is None
  drive(); run(.2); assert top()=="DriveRecap"; r=gui_app.get_active_widget(); pages=len(r._pages); skip(60); assert top()=="MainLayout" and mem.recent[1].trip.stops==2
  tap("trip_button"); assert top()=="TripView",top(); run(1); assert top()=="TripView"; gui_app.get_active_widget()._handle_mouse_release(mid); run(.1); assert top()=="MainLayout"
  tap("drive_button"); r=gui_app.get_active_widget(); assert len(r._pages)==pages and r._saved.trip.stops==2; ui_state.started=True; run(.05); ui_state.started=False; run(.1)
  days,drive_memory.today=drive_memory.today,lambda p: datetime.date(2026,12,25); h._scene._refreshed=float("-inf"); run(.2); assert h._scene.trip_button is None and h._scene.week_button is not None; drive_memory.today=days
  assert mem.clear(); h._scene._refreshed=float("-inf"); run(.1); assert h._scene.trip_button is None; print("a day with several stops is a trip, until the next day")
  mem.log.total=(99*1609.344,0.0); drive(); run(.2); assert top()=="DriveRecap" and mem.recent[1].milestone.number==100; run(12); assert top()=="DriveRecap" and gui_app.get_active_widget()._page>0; ui_state.ignition=True; run(.1); ui_state.ignition=False; run(.1); print("a milestone comes up in the recap")
  st=main._layouts[M.MainState.SETTINGS]; st.set_current_panel(PanelType.PIXELPILOT); main._set_current_layout(M.MainState.SETTINGS); run(.3)
  for o in Option: st._panels[PanelType.PIXELPILOT].instance._switches[o].action_item.toggle._handle_mouse_release(mid); assert not opt.on(o), o
  run(.2); main._set_current_layout(M.MainState.HOME); run(.2); assert h._scene.week_button is None and top()=="MainLayout"
  drive(); run(.3); assert top()=="MainLayout"; assert mem.recent is not None; boot_intro.time=NS(monotonic=lambda: 40.0); show_boot_intro(); assert top()=="MainLayout"; print("every switch switches off")
  for o in Option: opt.set(o,True)
  run(.2); assert h._scene.week_button is not None; print("and on again")
  # the screensaver, and the pages of a first boot
  sv=ui_state.screensaver; assert type(sv).__name__=="PixelScreenSaver"; ui_state.screensaver_enabled=True; ui_state.boot_offroad_mode=0
  sv.x,sv.vx,sides=1300.,130.,set(); device._set_awake(False); run(.1); assert top()=="PixelScreenSaver"
  for _ in range(8): run(1); sides.add(sv.vx>0); assert not sv._broken and 0<=sv.x<=gui_app.width-sv.logo_width and 0<=sv.y<=gui_app.height-sv.logo_height
  assert sides=={True,False}; sv.x,sv.vx=60.,-130.; run(2); assert sv.vx>0; sv._handle_mouse_release(mid); run(.1); assert top()=="MainLayout"
  device._set_awake(False); run(.1)
  with mock.patch.object(type(sv),"_draw",side_effect=RuntimeError("test")): run(.2)
  assert sv._broken and top()=="PixelScreenSaver"; run(1); sv._handle_mouse_release(mid); run(.1); assert top()=="MainLayout"; print("the screensaver drives about, and a broken one is the stock one")
  coming=lambda until: mock.patch.object(boot_intro.BootIntro,"_clock_is_coming",side_effect=lambda: T[0]-t0<until)
  for until,shown,gone in ((0,5,6),(8,8,9),(99,9.5,10.5)):
    t0=T[0]
    with coming(until):
      gui_app.push_widget(boot_intro.BootIntro()); run(shown); assert top()=="BootIntro",(until,shown); run(gone-shown); assert top()=="MainLayout",(until,gone)
  print("the boot scene waits for the clock, but not for long")
  from openpilot.selfdrive.ui.layouts.onboarding import OnboardingWindow, OnboardingState
  w=OnboardingWindow(); gui_app.push_widget(w); run(.2); assert w._state==OnboardingState.TERMS; w._terms._on_accept(); run(.2); assert w._state==OnboardingState.SUNNYLINK_CONSENT
  w._sunnylink.consent_page._handle_choice("disable"); run(.2); assert w._state==OnboardingState.ONBOARDING; gui_app.pop_widget(); run(.1); print("the pages of a first boot come up")
  # a charge, as trip_charge.py writes it, on the real home screen. Then a damaged file, and one that is old
  import json
  from openpilot.sunnypilot.selfdrive.ui.charge_view import ChargeView
  file=tempfile.mktemp(); h._scene._charges=ChargeView(file); wall=datetime.datetime.now().timestamp(); said={}
  def charge(**more):
    with open(file,"w") as f: json.dump({"active":True,"start":wall-3000,"end":wall,"from":60.,"to":70.,"kwh":7.5,"last":{"kw":10.5}}|more,f)
    os.utime(file,(wall,wall+len(said))); said[len(said)]=1; h._scene._refreshed=float("-inf"); run(.2); return h._scene._charge
  awake=device._awake; assert charge() is not None and h._scene._charge.goal==80; assert charge(active=False) is None; assert charge(last=None) is None; assert charge(end=wall-900) is None; assert charge() is not None
  ui_state.ignition=True; h._scene._refreshed=float("-inf"); run(.2); assert h._scene is not None and h._scene._charge is None; ui_state.ignition=False; os.remove(file); h._scene._refreshed=float("-inf"); run(.2)
  assert h._scene is not None and h._scene._charge is None and device._awake==awake; print("the home screen shows a charge, and only a real one")
  with mock.patch.object(type(h._scene),"draw_background",side_effect=RuntimeError("test")): run(.1)
  assert h._scene is None; run(.2); print("a broken scene leaves the stock home")
sys.stdout.flush(); os._exit(0)
