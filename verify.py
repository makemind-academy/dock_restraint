#!/usr/bin/env python3
"""dock-restraint: the dock controller opens the door only with the trailer restraint engaged and keeps the restraint on while the door is open; a driver pulling away is held."""
import os
import sys
import time

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "tools"))
from appplayer import AppPlayer  # noqa: E402
from mcpclient import Server  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
SERVER = os.path.join(HERE, "dock_server")
CAP = os.path.join(HERE, "captures")
SERVER_ID = "com.makemind.sample.dock_restraint"
SHUT = "controller: refused: door stays shut, the trailer restraint is not engaged"
HELD = "controller: held: the trailer tried to pull away, the restraint holds it"
KEPT = "controller: refused: the restraint stays on while the door is open"


def until(s, test, tries=40):
    for _ in range(tries):
        st = s.call("dock.state")
        if test(st):
            return st
        time.sleep(0.1)
    raise AssertionError(st)


def logged(st, line):
    return any(l["line"] == line for l in st["log"])


# The rule, over MCP.
with Server(["dart", "run", "bin/server.dart"], cwd=SERVER) as s:
    until(s, lambda st: st["status"] == "door closed · no restraint" and st["light"] == "driver light green")
    s.call("dock.open")
    st = until(s, lambda st: logged(st, SHUT))
    assert st["status"] == "door closed · no restraint", st
    s.call("dock.hook")
    until(s, lambda st: st["status"] == "door closed · trailer restrained" and st["light"] == "driver light RED · do not leave")
    s.call("dock.open")
    until(s, lambda st: st["status"] == "DOOR OPEN · trailer restrained")
    s.call("dock.pull")
    until(s, lambda st: logged(st, HELD))
    s.call("dock.release")
    st = until(s, lambda st: logged(st, KEPT))
    assert st["status"] == "DOOR OPEN · trailer restrained", st
    s.call("dock.close")
    until(s, lambda st: st["status"] == "door closed · trailer restrained")
    s.call("dock.release")
    until(s, lambda st: st["status"] == "door closed · no restraint" and logged(st, "controller: restraint released · driver light green"))
    s.call("dock.pull")
    until(s, lambda st: logged(st, "controller: the trailer pulled away · the dock is empty")
          and st["status"] == "door closed · no trailer")
    # An empty bay: the hook finds no rear bar, so nothing can open the door onto it.
    s.call("dock.hook")
    st = until(s, lambda st: logged(st, "controller: refused: no trailer at the dock · the hook found no rear bar"))
    s.call("dock.open")
    st = until(s, lambda st: sum(1 for l in st["log"] if l["line"] == SHUT) == 2)
    assert st["status"] == "door closed · no trailer" and st["light"] == "driver light green", st
    s.call("dock.backin")
    until(s, lambda st: logged(st, "controller: a trailer backed in to the bumpers") and st["status"] == "door closed · no restraint")
    s.call("dock.hook")
    until(s, lambda st: st["status"] == "door closed · trailer restrained")

# The same on the screen, which is told at every report.
ap = AppPlayer()
ap.register_server(SERVER_ID, "Dock Restraint", server_dir=SERVER)
ap.restart()
ap.open_server(SERVER_ID)
ap.wait_text("PORTSIDE COLD STORE · LOADING DOCK 7")
ap.wait_exact("door closed · no restraint", timeout=20)
ap.tap("Open door")
ap.wait_text(SHUT, timeout=10)
ap.shot(f"{CAP}/01_door_refused_without_the_restraint.png")
ap.tap("Engage restraint")
ap.wait_exact("door closed · trailer restrained", timeout=10)
ap.tap("Open door")
ap.wait_exact("DOOR OPEN · trailer restrained", timeout=10)
ap.tap("Stand-in: driver pulls away")
ap.wait_text(HELD, timeout=10)
ap.tap("Release restraint")
ap.wait_text(KEPT, timeout=10)
ap.expect_text("driver light RED · do not leave")
ap.shot(f"{CAP}/02_trailer_held_while_the_door_is_open.png")
print("dock-restraint: the door stayed shut without the restraint; with it the door opened, a pull-away was held and a release refused while open")
