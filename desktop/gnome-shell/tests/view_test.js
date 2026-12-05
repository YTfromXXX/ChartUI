/* Unit tests for view.js, run under plain gjs:
 *   gjs desktop/gnome-shell/tests/view_test.js desktop/gnome-shell/pinkpop-mente@pinkpop.os
 * Exits non-zero on failure. */
'use strict';

const System = imports.system;
imports.searchPath.unshift(ARGV[0]);
const View = imports.view;

let failures = 0;
function check(name, cond) {
    if (cond) {
        print(`ok   ${name}`);
    } else {
        failures++;
        print(`FAIL ${name}`);
    }
}
function throws(name, fn) {
    try {
        fn();
        check(name, false);
    } catch (_e) {
        check(name, true);
    }
}

const SAMPLE = {
    os_name: 'PinkPop OS',
    version: 'cure-S1-r57',
    generated_at: '2026-12-03T12:00:00+09:00',
    amagi_bonus: 0.82,
    mente: { cumulative: 0.0205, target: 1.5, progress: 0.0137, mente_const: 2.288198 },
    ibm: {
        available: true, today_seconds: 457, daily_limit_seconds: 600,
        last_session_date: '2026-11-30', last_backend: 'ibmq_tokyo',
        last_success: true, sessions_last_7: 1, simulated: true,
    },
    campaign: {
        remaining_days: 28, tasks_completed: 1, tasks_total: 10,
        next_executive: 'C.T.O', campaign_complete: false,
    },
};
const clone = () => JSON.parse(JSON.stringify(SAMPLE));

// parseStatus
const s = View.parseStatus(clone());
check('parse version', s.version === 'cure-S1-r57');
check('parse ibm seconds', s.ibm.todaySeconds === 457);
check('parse simulated', s.ibm.simulated === true);
throws('reject non-object', () => View.parseStatus(null));
throws('reject string number', () => {
    const bad = clone(); bad.mente.cumulative = '0.02'; View.parseStatus(bad);
});
throws('reject NaN-ish', () => {
    const bad = clone(); bad.amagi_bonus = Infinity; View.parseStatus(bad);
});
throws('reject fractional seconds', () => {
    const bad = clone(); bad.ibm.today_seconds = 1.5; View.parseStatus(bad);
});
throws('reject missing campaign', () => {
    const bad = clone(); delete bad.campaign; View.parseStatus(bad);
});
const over = clone(); over.mente.progress = 3;
check('progress clipped', View.parseStatus(over).mente.progress === 1);

// formatSeconds
check('seconds 457', View.formatSeconds(457) === '7:37');
check('seconds 600', View.formatSeconds(600) === '10:00');
check('seconds 0', View.formatSeconds(0) === '0:00');

// panelView
const p = View.panelView(s);
check('panel text', p.text === 'MENTE 0.021 / 1.5');
check('panel not reached', p.reached === false);
check('panel reached at 1', View.panelView(View.parseStatus(over)).reached === true);

// menuView
const m = View.menuView(s);
check('menu header', m.header === 'PinkPop OS  cure-S1-r57');
check('menu simulated label', m.sections[1].title.includes('模擬データ'));
check('menu ibm usage', m.sections[1].lines[0] === '本日 7:37 / 10:00');
check('menu campaign', m.sections[2].lines[0].includes('次: C.T.O'));
const real = clone(); real.ibm.simulated = false;
check('menu real label', !View.menuView(View.parseStatus(real)).sections[1].title.includes('模擬'));
const empty = clone();
empty.ibm = { available: false, today_seconds: 0, daily_limit_seconds: 600 };
check('menu no sessions', View.menuView(View.parseStatus(empty)).sections[1].lines[0] === 'まだ接続記録がありません');

print(failures ? `${failures} failed` : 'all passed');
System.exit(failures ? 1 : 0);
