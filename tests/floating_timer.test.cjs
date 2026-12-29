const test = require("node:test");
const assert = require("node:assert/strict");
const timer = require("../app/js/floating-timer.js");
const state = require("../app/js/state.js");

function base(overrides = {}) {
  return {
    version: 2,
    updatedAt: 100,
    revision: 1,
    source: "hub",
    mode: "task",
    preset: 25,
    totalSeconds: 1500,
    seconds: 1500,
    running: false,
    taskId: "task-a",
    taskTitle: "线性代数",
    taskMinutes: 25,
    subject: "os",
    logDate: "2026-12-29",
    todayFocusMinutes: 10,
    dayTasks: [{ id: "task-a", title: "线性代数", minutes: 25 }],
    focusEvents: [],
    taskCompletions: [],
    ...overrides,
  };
}

test("formatClock handles minute and hour clocks", () => {
  assert.equal(timer.formatClock(0), "00:00");
  assert.equal(timer.formatClock(65), "01:05");
  assert.equal(timer.formatClock(3661), "1:01:01");
});

test("clampPosition keeps a panel inside all viewport boundaries", () => {
  assert.deepEqual(
    timer.clampPosition({ x: -80, y: -20 }, { width: 390, height: 844 }, { width: 308, height: 350 }),
    { x: 8, y: 8 },
  );
  assert.deepEqual(
    timer.clampPosition({ x: 9999, y: 9999 }, { width: 390, height: 844 }, { width: 308, height: 350 }),
    { x: 74, y: 486 },
  );
});

test("mergeSnapshots uses LWW for timer fields while retaining hub tasks", () => {
  const local = base({
    updatedAt: 200,
    revision: 3,
    seconds: 1200,
    dayTasks: [{ id: "task-a", title: "主站任务", minutes: 25 }],
    focusEvents: [{ id: "focus:old", subject: "os", date: "2026-12-29", minutes: 5, at: 200 }],
  });
  const remote = base({
    source: "cn",
    updatedAt: 300,
    revision: 1,
    seconds: 600,
    dayTasks: [],
    focusEvents: [
      { id: "focus:old", subject: "os", date: "2026-12-29", minutes: 5, at: 200 },
      { id: "focus:new", subject: "cn", date: "2026-12-29", minutes: 8, at: 300 },
    ],
    taskCompletions: [{ id: "completion:a", taskId: "task-a", completed: true, at: 300 }],
  });
  const merged = timer.mergeSnapshots(local, remote);
  assert.equal(merged.seconds, 600);
  assert.equal(merged.dayTasks[0].id, "task-a");
  assert.equal(merged.dayTasks[0].title, "主站任务");
  assert.equal(merged.focusEvents.length, 2);
  assert.equal(merged.taskCompletions.length, 1);
  assert.equal(merged.todayFocusMinutes, 10);
});

test("hub snapshot replaces stale task list and equal timestamps use revision", () => {
  const local = base({ updatedAt: 500, revision: 2, seconds: 900 });
  const remote = base({
    updatedAt: 500,
    revision: 3,
    source: "hub",
    seconds: 800,
    dayTasks: [{ id: "task-b", title: "新的任务", minutes: 40 }],
  });
  const merged = timer.mergeSnapshots(local, remote);
  assert.equal(merged.seconds, 800);
  assert.equal(merged.dayTasks[0].id, "task-b");
  assert.equal(merged.dayTasks[0].title, "新的任务");
});

test("natural completion event is deterministic and idempotent by id", () => {
  const snapshot = base({
    running: true,
    endAtMs: 100000,
    segmentStartMs: 98500,
    seconds: 1,
    totalSeconds: 1500,
  });
  const first = timer.makeCompletionEvents(snapshot, 100001);
  const second = timer.makeCompletionEvents(snapshot, 100999);
  assert.equal(first.focusEvent.id, second.focusEvent.id);
  assert.equal(first.taskCompletion.id, second.taskCompletion.id);
  assert.equal(first.focusEvent.minutes, 25);
});

test("task duration keeps fixed 25 minute fallback", () => {
  assert.equal(state.taskDurationMinutes({ hours: 0, time: "机动" }, 25), 25);
  assert.equal(state.taskDurationMinutes({ hours: 0, time: "14:00-14:40" }, 25), 40);
});

test("shanghaiToday resolves Asia/Shanghai calendar date across UTC midnight", () => {
  assert.equal(timer.shanghaiToday(new Date("2026-12-29T15:59:59Z")), "2026-12-29");
  assert.equal(timer.shanghaiToday(new Date("2026-12-29T16:00:01Z")), "2026-12-30");
  assert.equal(timer.shanghaiToday(new Date("2026-12-31T16:30:00Z")), "2027-01-01");
});

test("pause and finish accumulate elapsed focus seconds accurately without double-counting", () => {
  let fakeNow = 1_700_000_000_000;
  const realNow = Date.now;
  Date.now = () => fakeNow;
  const logged = [];
  try {
    const ctrl = timer.mount({
      role: "hub",
      source: "hub",
      onConsumeEvents: ({ focusEvents }) => logged.push(...focusEvents),
    });
    ctrl.focusTask({
      id: "t-acc",
      title: "累计测试",
      subject: "cn",
      subjectShort: "CN",
      subjectColor: "#2563eb",
      minutes: 25,
    });
    // focusTask auto-starts; run 3 minutes (180s), then pause
    fakeNow += 180_000;
    ctrl.pause();
    const afterPause = ctrl.getSnapshot();
    assert.equal(afterPause.running, false);
    assert.equal(afterPause.seconds, 1320);
    assert.equal(afterPause.accumulatedSeconds, 180);
    assert.equal(logged.length, 0);

    // Resume and run another 2 minutes (120s), then finish -> single event with exact 5m (not 8m!)
    ctrl.start();
    fakeNow += 120_000;
    ctrl.finish();
    assert.equal(logged.length, 1);
    assert.equal(logged[0].minutes, 5);
    assert.equal(logged[0].date, timer.shanghaiToday());
    ctrl.destroy();
  } finally {
    Date.now = realNow;
  }
});
