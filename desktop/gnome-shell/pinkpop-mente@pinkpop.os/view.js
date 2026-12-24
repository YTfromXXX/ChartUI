/* PinkPop OS — MENTE panel widget: pure formatting helpers.
 *
 * No GNOME imports here, so the same file runs inside GNOME Shell
 * (Me.imports.view), under plain gjs, and in the repo's tests.
 * Legacy-module style: top-level `var`s are the module's exports.
 */
'use strict';

var PANEL_OFFLINE_TEXT = 'MENTE --';

function _num(value, name) {
    if (typeof value !== 'number' || !Number.isFinite(value))
        throw new Error(`status.${name} is not a number`);
    return value;
}

function _int(value, name) {
    const n = _num(value, name);
    if (!Number.isInteger(n))
        throw new Error(`status.${name} is not an integer`);
    return n;
}

function _str(value, name) {
    if (typeof value !== 'string')
        throw new Error(`status.${name} is not a string`);
    return value;
}

function _optStr(value, name) {
    return value === null || value === undefined ? null : _str(value, name);
}

/* Check the /api/v1/pinkpop/status payload and return a normalised copy.
 * Throws on anything unexpected, so the widget shows the offline state
 * instead of half-rendered or injected values. */
var parseStatus = function (obj) {
    if (obj === null || typeof obj !== 'object')
        throw new Error('status is not an object');
    const mente = obj.mente || {};
    const ibm = obj.ibm || {};
    const campaign = obj.campaign || {};
    return {
        version: _str(obj.version, 'version'),
        amagiBonus: _num(obj.amagi_bonus, 'amagi_bonus'),
        mente: {
            cumulative: _num(mente.cumulative, 'mente.cumulative'),
            target: _num(mente.target, 'mente.target'),
            progress: Math.min(Math.max(_num(mente.progress, 'mente.progress'), 0), 1),
        },
        ibm: {
            available: ibm.available === true,
            simulated: ibm.simulated !== false,
            todaySeconds: _int(ibm.today_seconds, 'ibm.today_seconds'),
            dailyLimitSeconds: _int(ibm.daily_limit_seconds, 'ibm.daily_limit_seconds'),
            lastSessionDate: _optStr(ibm.last_session_date, 'ibm.last_session_date'),
            lastBackend: _optStr(ibm.last_backend, 'ibm.last_backend'),
            lastSuccess: ibm.last_success === true ? true : ibm.last_success === false ? false : null,
            sessionsLast7: _int(ibm.sessions_last_7 ?? 0, 'ibm.sessions_last_7'),
        },
        campaign: {
            remainingDays: _int(campaign.remaining_days, 'campaign.remaining_days'),
            tasksCompleted: _int(campaign.tasks_completed, 'campaign.tasks_completed'),
            tasksTotal: _int(campaign.tasks_total, 'campaign.tasks_total'),
            nextExecutive: _str(campaign.next_executive, 'campaign.next_executive'),
            complete: campaign.campaign_complete === true,
        },
    };
};

/* 457 -> "7:37" */
var formatSeconds = function (seconds) {
    const s = Math.max(0, Math.floor(seconds));
    return `${Math.floor(s / 60)}:${String(s % 60).padStart(2, '0')}`;
};

/* Text and bar state for the top panel. */
var panelView = function (status) {
    const { cumulative, target, progress } = status.mente;
    return {
        text: `MENTE ${cumulative.toFixed(3)} / ${target}`,
        progress,
        reached: progress >= 1,
    };
};

/* Lines for the drop-down menu, grouped into sections. */
var menuView = function (status) {
    const { mente, ibm, campaign } = status;
    const ibmTitle = ibm.simulated ? 'IBM Quantum 接続ログ（模擬データ）' : 'IBM Quantum 接続ログ';
    const ibmLines = ibm.available
        ? [
            `本日 ${formatSeconds(ibm.todaySeconds)} / ${formatSeconds(ibm.dailyLimitSeconds)}`,
            `最終 ${ibm.lastSessionDate ?? '—'}  ${ibm.lastBackend ?? '—'}  ${
                ibm.lastSuccess === null ? '—' : ibm.lastSuccess ? '成功' : '未達'}`,
            `直近7件中 ${ibm.sessionsLast7} セッション`,
        ]
        : ['まだ接続記録がありません'];
    return {
        header: `PinkPop OS  ${status.version}`,
        sections: [
            {
                title: 'MENTE',
                lines: [
                    `累計 ${mente.cumulative.toFixed(4)} / 目標 ${mente.target}（${(mente.progress * 100).toFixed(1)}%）`,
                    `AMAGI ボーナス ×${status.amagiBonus.toFixed(3)}`,
                ],
            },
            { title: ibmTitle, lines: ibmLines },
            {
                title: 'キャンペーン',
                lines: [
                    campaign.complete
                        ? `完了（${campaign.tasksCompleted} / ${campaign.tasksTotal} タスク）`
                        : `${campaign.tasksCompleted} / ${campaign.tasksTotal} タスク  次: ${campaign.nextExecutive}`,
                    `残り ${campaign.remainingDays} 日`,
                ],
            },
        ],
    };
};
