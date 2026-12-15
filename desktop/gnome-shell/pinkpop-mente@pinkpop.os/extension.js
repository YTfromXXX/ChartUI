/* PinkPop OS — MENTE panel widget (GNOME Shell 42–44, legacy imports).
 *
 * Shows the cure-oracle MENTE score in the top panel and, in its menu,
 * the IBM Quantum connection log and campaign status. Reads only
 * GET http://127.0.0.1:8739/api/v1/pinkpop/status (no token needed).
 */
'use strict';

const { Clutter, Gio, GLib, GObject, St } = imports.gi;
const Main = imports.ui.main;
const PanelMenu = imports.ui.panelMenu;
const PopupMenu = imports.ui.popupMenu;
const ExtensionUtils = imports.misc.extensionUtils;

const Me = ExtensionUtils.getCurrentExtension();
const View = Me.imports.view;
const Http = Me.imports.http;

const STATUS_URL = 'http://127.0.0.1:8739/api/v1/pinkpop/status';
const REFRESH_SECONDS = 30;
const BAR_WIDTH = 40;   // px, matches .pinkpop-bar-track in stylesheet.css

const PinkPopIndicator = GObject.registerClass(
class PinkPopIndicator extends PanelMenu.Button {
    _init() {
        super._init(0.0, 'PinkPop MENTE');

        this._session = Http.createSession();
        this._cancellable = new Gio.Cancellable();
        this._timerId = 0;

        // ── panel: label + progress bar ─────────────────────────────────
        const box = new St.BoxLayout({ style_class: 'pinkpop-panel-box' });
        this._label = new St.Label({
            text: View.PANEL_OFFLINE_TEXT,
            style_class: 'pinkpop-panel-label pinkpop-offline',
            y_align: Clutter.ActorAlign.CENTER,
        });
        const track = new St.Widget({
            style_class: 'pinkpop-bar-track',
            y_align: Clutter.ActorAlign.CENTER,
        });
        this._fill = new St.Widget({ style_class: 'pinkpop-bar-fill' });
        this._fill.set_width(0);
        track.add_child(this._fill);
        box.add_child(this._label);
        box.add_child(track);
        this.add_child(box);

        // ── menu: rebuilt on every update ───────────────────────────────
        this._content = new PopupMenu.PopupMenuSection();
        this.menu.addMenuItem(this._content);
        this.menu.addMenuItem(new PopupMenu.PopupSeparatorMenuItem());
        this._footer = this._staticItem('', 'pinkpop-menu-footer');
        this.menu.addMenuItem(this._footer);
        const refresh = new PopupMenu.PopupMenuItem('今すぐ更新');
        refresh.connect('activate', () => this._refresh());
        this.menu.addMenuItem(refresh);

        this._showOffline('接続中…');
        this._refresh();
        this._timerId = GLib.timeout_add_seconds(GLib.PRIORITY_DEFAULT, REFRESH_SECONDS, () => {
            this._refresh();
            return GLib.SOURCE_CONTINUE;
        });
    }

    _staticItem(text, styleClass) {
        const item = new PopupMenu.PopupMenuItem(text, { reactive: false, can_focus: false });
        if (styleClass)
            item.label.add_style_class_name(styleClass);
        return item;
    }

    _refresh() {
        Http.getJson(this._session, STATUS_URL, this._cancellable, (error, json) => {
            if (error) {
                this._showOffline(`cure-oracle に接続できません（${error.message}）`);
                return;
            }
            let status;
            try {
                status = View.parseStatus(json);
            } catch (e) {
                this._showOffline(`応答を読めません（${e.message}）`);
                return;
            }
            this._showStatus(status);
        });
    }

    _showStatus(status) {
        const panel = View.panelView(status);
        this._label.set_text(panel.text);
        this._label.remove_style_class_name('pinkpop-offline');
        this._fill.set_width(Math.round(BAR_WIDTH * panel.progress));
        if (panel.reached)
            this._fill.add_style_class_name('pinkpop-bar-reached');
        else
            this._fill.remove_style_class_name('pinkpop-bar-reached');

        const view = View.menuView(status);
        this._content.removeAll();
        this._content.addMenuItem(this._staticItem(view.header, 'pinkpop-menu-header'));
        for (const section of view.sections) {
            this._content.addMenuItem(new PopupMenu.PopupSeparatorMenuItem());
            this._content.addMenuItem(this._staticItem(section.title, 'pinkpop-menu-title'));
            for (const line of section.lines)
                this._content.addMenuItem(this._staticItem(line, null));
        }
        const now = GLib.DateTime.new_now_local().format('%H:%M:%S');
        this._footer.label.set_text(`最終更新 ${now}`);
    }

    _showOffline(reason) {
        this._label.set_text(View.PANEL_OFFLINE_TEXT);
        this._label.add_style_class_name('pinkpop-offline');
        this._fill.set_width(0);
        this._content.removeAll();
        this._content.addMenuItem(this._staticItem('PinkPop OS', 'pinkpop-menu-header'));
        this._content.addMenuItem(this._staticItem(reason, null));
        this._footer.label.set_text('systemctl status cure-oracle で状態を確認できます');
    }

    destroy() {
        if (this._timerId) {
            GLib.source_remove(this._timerId);
            this._timerId = 0;
        }
        this._cancellable.cancel();
        this._session.abort();
        super.destroy();
    }
});

class Extension {
    enable() {
        this._indicator = new PinkPopIndicator();
        Main.panel.addToStatusArea(Me.metadata.uuid, this._indicator);
    }

    disable() {
        if (this._indicator) {
            this._indicator.destroy();
            this._indicator = null;
        }
    }
}

function init() {
    return new Extension();
}
