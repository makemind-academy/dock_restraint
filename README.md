# dock-restraint

A trailer that drives off while a forklift is on its ramp drops the forklift and its driver into the gap. A rule kept on a screen fails the day someone opens the door from the wall switch. So the dock controller itself opens the door only while the trailer restraint is engaged, and keeps the restraint on while the door is open. A driver who tries to pull away is held, and the driver's light stays red while the trailer is restrained. The screen asks and shows the controller's own answers. It subscribes to `coldstore://dock-7` once and is told at every report.

There is no hardware here: `dock/dock.c` is a C stand-in for the controller, the door, the restraint and the driver's light. The pull-away button is a stand-in and is labelled as such. The screen says so.

| Step | Controller |
|---|---|
| Open door, no restraint | refused: door stays shut |
| Engage restraint | engaged · driver light red |
| Open door | door opened |
| driver pulls away | held: the restraint holds the trailer |
| Release restraint, door open | refused: stays on while the door is open |
| Close door, then Release | released · driver light green |
| driver pulls away | the trailer pulled away · the dock is empty |
| Engage restraint, no trailer | refused: the hook found no rear bar |
| Open door, no trailer | refused: door stays shut |
| a trailer backs in, Engage restraint | engaged · driver light red |

The hook engages only on a trailer's rear bar, so with no trailer at the dock there is nothing to restrain and the door cannot open onto an empty bay.

## What is here

- `dock/` — the C stand-in.
- `dock_server/` — Dart MCP server (`mcp_server` from pub.dev) that passes each command to the controller, shows the door, the restraint, the driver's light and every answer the controller reports, publishes them as a resource and notifies subscribers, and serves the app's page as a `ui://` resource.
- `dock_restraint.mbd/` — the app as a folder of JSON. No build step.
- `captures/` — screenshots taken from AppPlayer by `verify.py`.
- `verify.py`, `verify.sh` — the check.

## Open it in AppPlayer

Build the controller (`cc -O2 -o dock dock.c` in `dock/`), then add a server app with command `dart`, arguments `run <absolute path>/dock_server/bin/server.dart`. The server finds its own files from where it is, so no working folder is needed.

## Verify

```bash
bash verify.sh
```

Over MCP first, the whole table, then on the screen up to the refused release.
