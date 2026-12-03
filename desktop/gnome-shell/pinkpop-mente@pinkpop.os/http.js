/* PinkPop OS — MENTE panel widget: read-only HTTP GET of the status API.
 *
 * Works with libsoup 2.4 (GNOME 42, Pop!_OS 22.04) and libsoup 3
 * (GNOME 43+). Uses only gi imports, so it also runs under plain gjs.
 */
'use strict';

const { GLib, Soup } = imports.gi;

var MAX_BODY_BYTES = 64 * 1024;

var createSession = function () {
    const session = new Soup.Session();
    session.timeout = 5;          // seconds
    session.user_agent = 'pinkpop-mente-widget';
    return session;
};

function _decode(bytes) {
    if (bytes.length > MAX_BODY_BYTES)
        throw new Error('status response too large');
    return new TextDecoder('utf-8').decode(bytes);
}

/* GET url and call callback(error, parsedJson). The callback is never
 * called after cancellable is cancelled. */
var getJson = function (session, url, cancellable, callback) {
    const message = Soup.Message.new('GET', url);
    if (message === null) {
        callback(new Error(`invalid URL: ${url}`), null);
        return;
    }

    if (Soup.MAJOR_VERSION >= 3) {
        session.send_and_read_async(message, GLib.PRIORITY_DEFAULT, cancellable, (sess, result) => {
            if (cancellable && cancellable.is_cancelled())
                return;
            try {
                const bytes = sess.send_and_read_finish(result);
                const status = message.get_status();
                if (status !== Soup.Status.OK)
                    throw new Error(`HTTP ${status}`);
                callback(null, JSON.parse(_decode(bytes.get_data())));
            } catch (e) {
                callback(e, null);
            }
        });
        return;
    }

    // libsoup 2.4
    session.queue_message(message, (_sess, msg) => {
        if (cancellable && cancellable.is_cancelled())
            return;
        try {
            if (msg.status_code !== 200)
                throw new Error(`HTTP ${msg.status_code}`);
            const body = msg.response_body.flatten().get_data();
            callback(null, JSON.parse(_decode(body)));
        } catch (e) {
            callback(e, null);
        }
    });
    if (cancellable)
        cancellable.connect(() => session.cancel_message(message, Soup.Status.CANCELLED));
};
