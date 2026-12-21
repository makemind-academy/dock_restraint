import 'dart:async';
import 'dart:convert';
import 'dart:io';

import 'package:mcp_server/mcp_server.dart';

import 'serve_bundle.dart';

/// dock_server — dock 7 of a cold store.
///
/// A trailer that drives off while a forklift is on its ramp drops the
/// forklift and its driver into the gap. A rule kept on a screen fails the
/// day someone opens the door from the wall switch. So the dock controller
/// itself opens the door only while the trailer restraint is engaged, and
/// keeps the restraint on while the door is open; a driver pulling away is
/// held. The screen asks and shows the controller's own answers. The
/// controller is `../dock/dock`, a C stand-in — there is no hardware.
void main(List<String> args) async {
  // Relative paths below are the server folder's, wherever the server is started from.
  Directory.current = File.fromUri(Platform.script).parent.parent;
  const config = McpServerConfig(
    name: 'Dock Restraint',
    version: '1.0.0',
    capabilities: ServerCapabilities(
      tools: ToolsCapability(listChanged: true),
      resources: ResourcesCapability(listChanged: true, subscribe: true),
    ),
  );
  final server = McpServer.createServer(config);
  final dock = DockServer(server)..register();
  registerBundleUi(server, '../dock_restraint.mbd');
  final transport = McpServer.createStdioTransport().get();
  server.connect(transport);
  await dock.start('../dock/dock');
  // A stdio server lives as long as its client: when the client closes
  // the connection, the process ends with it.
  await transport.onClose;
  exit(0);
}

class DockServer {
  DockServer(this.server);

  final Server server;

  static const _uri = 'coldstore://dock-7';

  late Process _proc;
  bool? _hooked;
  var _open = false;
  var _trailer = true;
  final _log = <String>[];

  Future<void> start(String path) async {
    _proc = await Process.start(path, const []);
    _proc.stdout.transform(utf8.decoder).transform(const LineSplitter()).listen((line) {
      final m = jsonDecode(line) as Map;
      if (m.containsKey('event')) {
        _log.add('controller: ${m['event']}');
      } else {
        _hooked = m['hooked'] as bool;
        _open = m['door'] == 'open';
        _trailer = m['trailer'] as bool;
      }
      server.notifyResourceUpdated(_uri);
    });
  }

  Map<String, Object> state() => {
        'status': _hooked == null
            ? 'waiting for the controller'
            : '${_open ? 'DOOR OPEN' : 'door closed'} · '
                '${!_trailer ? 'no trailer' : _hooked! ? 'trailer restrained' : 'no restraint'}',
        'hooked': _hooked == true,
        'light': _hooked == null ? '' : 'driver light ${_hooked! ? 'RED · do not leave' : 'green'}',
        'log': [for (final l in _log) {'line': l}],
        'source': 'C stand-in dock controller, door and restraint, no hardware',
      };

  void register() {
    server.addResource(
      uri: _uri,
      name: 'Dock 7',
      description: 'Door, trailer restraint, driver light and the controller log',
      mimeType: 'application/json',
      handler: (uri, params) async => ReadResourceResult(contents: [
        ResourceContentInfo(uri: _uri, mimeType: 'application/json', text: jsonEncode(state())),
      ]),
    );
    void command(String name, String description, String line) {
      server.addTool(
        name: name,
        description: description,
        inputSchema: const {'type': 'object', 'properties': {}},
        handler: (args) async {
          if (line.isNotEmpty) _proc.stdin.writeln(line);
          return CallToolResult(content: [TextContent(text: jsonEncode(state()))]);
        },
      );
    }

    command('dock.state', 'Dock 7, as the resource shows it', '');
    command('dock.hook', 'Engage the trailer restraint', 'hook');
    command('dock.release', 'Release the trailer restraint', 'release');
    command('dock.open', 'Ask the controller to open the door', 'open');
    command('dock.close', 'Close the door', 'close');
    command('dock.pull', 'Stand-in: the driver tries to pull away', 'pull');
    command('dock.backin', 'Stand-in: a trailer backs in to the bumpers', 'backin');
  }
}
