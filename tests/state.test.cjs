const test = require("node:test");
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const State = require(path.join(__dirname, "..", "app", "js", "state.js"));

const schedule = JSON.parse(fs.readFileSync(path.join(__dirname, "..", "data", "schedule.json"), "utf8"));

test("completion toggle changes task progress", () => {
  let state = State.blankState();
  const task = schedule.days[0].tasks[0];
  state = State.toggleCompletion(state, task.id, true);
  assert.equal(State.progressForDay(schedule, state, schedule.days[0].date).doneCount, 1);
  state = State.toggleCompletion(state, task.id, false);
  assert.equal(State.progressForDay(schedule, state, schedule.days[0].date).doneCount, 0);
});

test("postpone and undo restore the effective date", () => {
  let state = State.blankState();
  const task = schedule.days[0].tasks[0];
  state = State.postponeTask(state, task.id, schedule.days[0].date);
  assert.equal(State.getTasksForDate(schedule, state, schedule.days[0].date).some((item) => item.id === task.id), false);
  assert.equal(State.getTasksForDate(schedule, state, schedule.days[1].date).some((item) => item.id === task.id), true);
  state = State.undoPostpone(state, task.id);
  assert.equal(State.getTasksForDate(schedule, state, schedule.days[0].date).some((item) => item.id === task.id), true);
});

test("backlog move and restore are reversible", () => {
  let state = State.blankState();
  const task = schedule.days[0].tasks[1];
  state = State.moveToBacklog(state, task, schedule.days[0].date);
  assert.equal(State.getBacklog(schedule, state)[0].id, task.id);
  assert.equal(State.getTasksForDate(schedule, state, schedule.days[0].date).some((item) => item.id === task.id), false);
  state = State.restoreBacklog(state, task.id, schedule.days[1].date);
  assert.equal(State.getBacklog(schedule, state).length, 0);
  assert.equal(State.getTasksForDate(schedule, state, schedule.days[1].date).some((item) => item.id === task.id), true);
});

test("custom task add and delete", () => {
  let state = State.addCustomTask(State.blankState(), {
    id: "custom-test",
    date: schedule.days[0].date,
    subject: "cn",
    slot: "evening",
    hours: 1.5,
    title: "自定义回顾",
    detail: "检查错题",
  });
  assert.equal(State.getTasksForDate(schedule, state, schedule.days[0].date).some((item) => item.id === "custom-test"), true);
  state = State.deleteCustomTask(state, "custom-test");
  assert.equal(State.getTasksForDate(schedule, state, schedule.days[0].date).some((item) => item.id === "custom-test"), false);
});

test("timer logging records subject and day minutes", () => {
  let state = State.logFocus(State.blankState(), "cn", 25, schedule.days[0].date);
  state = State.logFocus(state, "cn", 10, schedule.days[0].date);
  assert.equal(state.focusMinutes.cn, 35);
  assert.equal(state.focusMinutesByDay[schedule.days[0].date].cn, 35);
});

test("reflection save keeps text", () => {
  const state = State.saveReflection(State.blankState(), schedule.days[0].date, "今天推进了 Ch1");
  assert.equal(state.reflections[schedule.days[0].date].text, "今天推进了 Ch1");
});

test("cross-device merge is deterministic and preserves independent progress", () => {
  const left = State.logFocus(State.toggleCompletion(State.blankState(), "a", true), "cn", 25, "2026-12-27");
  const right = State.logFocus(State.toggleCompletion(State.blankState(), "b", true), "cn", 40, "2026-12-27");
  const one = State.mergeStates(left, right);
  const two = State.mergeStates(right, left);
  assert.deepEqual(one, two);
  assert.equal(one.completed.a, true);
  assert.equal(one.completed.b, true);
  assert.equal(one.focusMinutes.cn, 40);
});

test("import and export validate the state contract", () => {
  const source = State.addCustomTask(State.blankState(), {
    id: "custom-roundtrip",
    date: schedule.days[0].date,
    subject: "os",
    slot: "morning",
    title: "Roundtrip",
  });
  const restored = State.importState(State.exportState(source));
  assert.equal(restored.customTasks[0].id, "custom-roundtrip");
  assert.throws(() => State.importState("{bad"), /有效 JSON/);
  assert.throws(() => State.importState(JSON.stringify({ version: 1, customTasks: [{ id: "x" }] })), /有效 id 或 date/);
  assert.throws(
    () => State.importState(JSON.stringify({
      version: 1,
      customTasks: [{
        id: "xss",
        date: "2026-12-27",
        title: "evil",
        slot: "morning",
        actions: [{ kind: "web", label: "x", url: "javascript:alert(1)" }],
      }],
    })),
    /不安全的外部链接协议/,
  );
  assert.throws(
    () => State.addCustomTask(State.blankState(), {
      date: "2026-12-27",
      title: "evil2",
      slot: "morning",
      actions: [{ kind: "web", label: "x", url: "data:text/html,<script>1</script>" }],
    }),
    /不安全的外部链接协议/,
  );
});
