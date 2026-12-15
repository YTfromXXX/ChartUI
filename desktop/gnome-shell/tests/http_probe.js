/* Fetch the status API with http.js and print the panel/menu view as JSON.
 *   gjs desktop/gnome-shell/tests/http_probe.js <extension dir> <status url>
 * Exits 0 and prints {"panel":…,"menu":…} on success, exits 1 with
 * {"error":…} otherwise. */
'use strict';

const { GLib } = imports.gi;
const System = imports.system;
imports.searchPath.unshift(ARGV[0]);
const Http = imports.http;
const View = imports.view;

const loop = new GLib.MainLoop(null, false);
let code = 1;

Http.getJson(Http.createSession(), ARGV[1], null, (error, json) => {
    try {
        if (error)
            throw error;
        const status = View.parseStatus(json);
        print(JSON.stringify({ panel: View.panelView(status), menu: View.menuView(status) }));
        code = 0;
    } catch (e) {
        print(JSON.stringify({ error: e.message }));
    }
    loop.quit();
});

GLib.timeout_add_seconds(GLib.PRIORITY_DEFAULT, 10, () => {
    print(JSON.stringify({ error: 'timeout' }));
    loop.quit();
    return GLib.SOURCE_REMOVE;
});
loop.run();
System.exit(code);
