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

test("stale postponements superseded by schedule rebaseline do not pull tasks backwards", () => {
  const rebaselinedDay = schedule.days.find((d) => d.date === "2026-12-29");
  assert.ok(rebaselinedDay, "expected 2026-12-29 in schedule");
  const cn2 = rebaselinedDay.tasks.find((t) => t.id === "d01-cn2");
  assert.ok(cn2, "expected d01-cn2 on 2026-12-29");

  // Simulate pre-rebaseline localStorage where user postponed d01-cn2 from 12-27 to 12-28 (or 12-29)
  let state = State.blankState();
  state.postponed["d01-cn2"] = "2026-12-28";
  assert.equal(State.getTasksForDate(schedule, state, "2026-12-28").some((t) => t.id === "d01-cn2"), false);
  const on29 = State.getTasksForDate(schedule, state, "2026-12-29").find((t) => t.id === "d01-cn2");
  assert.ok(on29, "d01-cn2 should stay on its official rebaselined date 2026-12-29");
  assert.equal(on29.postponed, false);

  // Equal targetDate === source.date is also superseded
  state.postponed["d01-cn2"] = "2026-12-29";
  const on29Equal = State.getTasksForDate(schedule, state, "2026-12-29").find((t) => t.id === "d01-cn2");
  assert.ok(on29Equal);
  assert.equal(on29Equal.postponed, false);

  // Forward postponement after rebaseline (12-29 -> 12-30) continues to work normally
  state = State.postponeTask(state, "d01-cn2", "2026-12-29");
  assert.equal(State.getTasksForDate(schedule, state, "2026-12-29").some((t) => t.id === "d01-cn2"), false);
  const on30 = State.getTasksForDate(schedule, state, "2026-12-30").find((t) => t.id === "d01-cn2");
  assert.ok(on30);
  assert.equal(on30.postponed, true);
  assert.equal(on30.postponedFrom, "2026-12-29");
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

  // Restoring a future task from backlog to an earlier date must work (and be undoable / postponable)
  const futureDay = schedule.days.find((d) => d.date === "2027-01-01");
  const futureTask = futureDay.tasks[0];
  let pullState = State.moveToBacklog(State.blankState(), futureTask, futureDay.date);
  pullState = State.restoreBacklog(pullState, futureTask.id, "2026-12-29");
  assert.equal(State.getTasksForDate(schedule, pullState, futureDay.date).some((t) => t.id === futureTask.id), false);
  const pulled = State.getTasksForDate(schedule, pullState, "2026-12-29").find((t) => t.id === futureTask.id);
  assert.ok(pulled, "future task restored from backlog to an earlier date should appear on that date");
  assert.equal(pulled.postponed, true);
  assert.equal(pulled.postponedFrom, futureDay.date);

  // Postponing a pulled-earlier task shifts it forward by 1 day cleanly
  pullState = State.postponeTask(pullState, futureTask.id, "2026-12-29");
  assert.equal(State.getTasksForDate(schedule, pullState, "2026-12-29").some((t) => t.id === futureTask.id), false);
  assert.equal(State.getTasksForDate(schedule, pullState, "2026-12-30").some((t) => t.id === futureTask.id), true);

  // Undo returns it to its original future date
  pullState = State.undoPostpone(pullState, futureTask.id);
  assert.equal(State.getTasksForDate(schedule, pullState, "2026-12-30").some((t) => t.id === futureTask.id), false);
  assert.equal(State.getTasksForDate(schedule, pullState, futureDay.date).some((t) => t.id === futureTask.id), true);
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

test("reorder task supports same-slot and cross-slot movement", () => {
  const day = schedule.days.find((d) =>
    d.tasks.filter((t) => t.slot === "morning" && t.tier !== "extra").length >= 2
    && d.tasks.filter((t) => t.slot === "evening" && t.tier !== "extra").length >= 1,
  );
  assert.ok(day, "expected a day with >=2 morning and >=1 evening core tasks");
  const date = day.date;
  const tasks = State.getTasksForDate(schedule, State.blankState(), date);
  const morning = tasks.filter((task) => task.slot === "morning" && task.tier !== "extra");
  const evening = tasks.filter((task) => task.slot === "evening" && task.tier !== "extra");
  assert.ok(morning.length >= 2);
  assert.ok(evening.length >= 1);

  let state = State.reorderTask(State.blankState(), schedule, date, morning[0].id, "morning", morning[1].id, "after");
  let reordered = State.getTasksForDate(schedule, state, date);
  assert.equal(reordered.findIndex((task) => task.id === morning[0].id), reordered.findIndex((task) => task.id === morning[1].id) + 1);
  assert.deepEqual(state.taskOrderByDate[date].order, reordered.map((task) => task.id));

  state = State.reorderTask(state, schedule, date, morning[0].id, "evening", evening[0].id, "before");
  reordered = State.getTasksForDate(schedule, state, date);
  assert.equal(reordered.find((task) => task.id === morning[0].id).slot, "evening");
  assert.equal(reordered.findIndex((task) => task.id === morning[0].id), reordered.findIndex((task) => task.id === evening[0].id) - 1);

  const beforeSelfDrop = State.getTasksForDate(schedule, state, date).map((task) => task.id);
  const afterSelfDrop = State.reorderTask(state, schedule, date, morning[0].id, "evening", morning[0].id, "end");
  assert.deepEqual(State.getTasksForDate(schedule, afterSelfDrop, date).map((task) => task.id), beforeSelfDrop);

  // Same-slot reorder after cross-slot move must preserve the overridden slot
  if (evening.length >= 1) {
    const movedWithinEvening = State.reorderTask(state, schedule, date, morning[0].id, "evening", evening[0].id, "after");
    assert.equal(State.getTasksForDate(schedule, movedWithinEvening, date).find((task) => task.id === morning[0].id).slot, "evening");
  }

  const restored = State.importState(State.exportState(state));
  assert.deepEqual(State.getTasksForDate(schedule, restored, date).map((task) => task.id), reordered.map((task) => task.id));
});

test("subtask completion uses the shared completed map", () => {
  const subtaskId = schedule.days[0].tasks[0].subtasks[0].id;
  const state = State.toggleCompletion(State.blankState(), `sub:${subtaskId}`, true);
  assert.equal(state.completed[`sub:${subtaskId}`], true);
  const restored = State.importState(State.exportState(state));
  assert.equal(restored.completed[`sub:${subtaskId}`], true);
});

test("cross-device merge is deterministic and preserves independent progress", () => {
  let left = State.logFocus(State.toggleCompletion(State.blankState(), "a", true), "cn", 25, "2026-12-27");
  let right = State.logFocus(State.toggleCompletion(State.blankState(), "b", true), "cn", 40, "2026-12-27");
  left.postponed.x = "2026-12-29";
  right.postponed.x = "2026-12-30";
  left.rescheduled.y = "2026-12-30";
  right.rescheduled.y = "2026-12-29";
  left.deletedCustom.c1 = true;
  right.deletedCustom.c1 = false;
  const one = State.mergeStates(left, right);
  const two = State.mergeStates(right, left);
  assert.deepEqual(one, two);
  assert.equal(one.completed.a, true);
  assert.equal(one.completed.b, true);
  assert.equal(one.focusMinutes.cn, 40);
  assert.equal(one.postponed.x, "2026-12-30");
  assert.equal(one.rescheduled.y, "2026-12-30");
  assert.equal(one.deletedCustom.c1, true);
});

test("invalid calendar dates are rejected in importState, restoreBacklog, and postponeTask", () => {
  assert.throws(() => State.importState({ version: 1, rescheduled: { x: "2026-02-30" } }), /非法日期/);
  assert.throws(() => State.importState({ version: 1, rescheduled: { x: "2026-12-32" } }), /非法日期/);
  assert.throws(() => State.importState({ version: 1, postponed: { x: "2026-02-30" } }), /非法日期/);
  assert.throws(() => State.restoreBacklog(State.blankState(), "d01-cn2", "2026-02-30"), /目标日期无效/);
  assert.throws(() => State.postponeTask(State.blankState(), "d01-cn2", "2026-12-29", "2026-12-32"), /延期日期无效/);
  assert.throws(() => State.postponeTask(State.blankState(), "d01-cn2", "2026-02-30"), /延期日期无效/);
});

test("cross-device merge chooses the newest order and slot records deterministically", () => {
  const date = schedule.days[0].date;
  const first = schedule.days[0].tasks[0];
  const second = schedule.days[0].tasks[1];
  const base = State.blankState();
  const older = {
    ...base,
    taskOrderByDate: { [date]: { order: [first.id, second.id], updatedAt: "2026-12-27T01:00:00.000Z" } },
    slotOverrides: { [first.id]: { slot: "morning", updatedAt: "2026-12-27T01:00:00.000Z" } },
  };
  const newer = {
    ...base,
    taskOrderByDate: { [date]: { order: [second.id, first.id], updatedAt: "2026-12-27T02:00:00.000Z" } },
    slotOverrides: { [first.id]: { slot: "evening", updatedAt: "2026-12-27T02:00:00.000Z" } },
  };
  const one = State.mergeStates(older, newer);
  const two = State.mergeStates(newer, older);
  assert.deepEqual(one, two);
  assert.deepEqual(one.taskOrderByDate[date].order, [second.id, first.id]);
  assert.equal(one.slotOverrides[first.id].slot, "evening");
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
  assert.throws(
    () => State.importState(JSON.stringify({
      version: 1,
      slotOverrides: { "task-1": { slot: "midnight", updatedAt: "2026-12-27T00:00:00.000Z" } },
    })),
    /非法 slot/,
  );
});

test("taskDurationMinutes and formatClock derive exact task durations", () => {
  assert.equal(State.taskDurationMinutes({ hours: 1.0, time: "08:00-09:00" }), 60);
  assert.equal(State.taskDurationMinutes({ hours: 2.8, time: "09:10-12:00" }), 168);
  assert.equal(State.taskDurationMinutes({ hours: 0.5, time: "22:45-23:45" }), 30);
  assert.equal(State.taskDurationMinutes({ hours: 0, time: "13:15-15:45" }), 150);
  assert.equal(State.taskDurationMinutes({ hours: 0, time: "22:50-24:00" }), 70);
  assert.equal(State.taskDurationMinutes({ hours: 0, time: "23:30-00:30" }), 60);
  assert.equal(State.taskDurationMinutes({ hours: 0, time: "07:00-64:00" }, 25), 25);
  assert.equal(State.taskDurationMinutes({ hours: 0, time: "25:00-26:00" }, 25), 25);
  assert.equal(State.taskDurationMinutes({ hours: 0, time: "机动" }, 45), 45);
  assert.equal(State.taskDurationMinutes({ hours: 10 }), 480);

  assert.equal(State.addDays("2026-12-31", 1), "2027-01-01");
  assert.equal(State.addDays("2027-01-01", -1), "2026-12-31");
  assert.equal(State.addDays("2024-02-28", 1), "2024-02-29");
  assert.throws(() => State.addDays("2026-02-30", 1), /基准日期无效/);

  assert.equal(State.formatClock(0), "00:00");
  assert.equal(State.formatClock(25 * 60), "25:00");
  assert.equal(State.formatClock(3599), "59:59");
  assert.equal(State.formatClock(3600), "1:00:00");
  assert.equal(State.formatClock(168 * 60), "2:48:00");
});

test("progressForDay separates core and extra tiers accurately", () => {
  const sample = {
    days: [
      {
        date: "2026-12-29",
        tasks: [
          { id: "c1", subject: "cn", slot: "afternoon", hours: 3.0, title: "core1", tier: "core" },
          { id: "c2", subject: "cv", slot: "evening", hours: 2.5, title: "core2" },
          { id: "e1", subject: "cn", slot: "evening", hours: 1.5, title: "extra1", tier: "extra" },
        ],
      },
    ],
  };
  let s = State.blankState();
  s = State.toggleCompletion(s, "c1", true);
  s = State.addCustomTask(s, { date: "2026-12-29", subject: "os", slot: "evening", tier: "extra", hours: 1.0, title: "extra2" });
  const p = State.progressForDay(sample, s, "2026-12-29");
  assert.equal(p.coreTotalCount, 2);
  assert.equal(p.coreDoneCount, 1);
  assert.equal(p.coreTotalHours, 5.5);
  assert.equal(p.coreDoneHours, 3.0);
  assert.equal(p.extraTotalCount, 2);
  assert.equal(p.extraDoneCount, 0);
  assert.equal(p.extraTotalHours, 2.5);
  assert.equal(p.totalCount, 4);
  assert.equal(p.doneCount, 1);
});
