const test = require("node:test");
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const State = require(path.join(__dirname, "..", "app", "js", "state.js"));

const schedule = JSON.parse(fs.readFileSync(path.join(__dirname, "..", "data", "schedule.json"), "utf8"));

test("completion toggle changes task progress", () => {
  let state = State.blankState();
  const day = schedule.days.find((item) => item.date === "2026-12-29");
  const task = day.tasks[0];
  state = State.toggleCompletion(state, task.id, true);
  assert.equal(State.progressForDay(schedule, state, day.date).doneCount, 1);
  state = State.toggleCompletion(state, task.id, false);
  assert.equal(State.progressForDay(schedule, state, day.date).doneCount, 0);
});

test("archived defaults allow explicit cancellation, including postponed tasks", () => {
  const [day, next] = schedule.days;
  let state = State.blankState();
  const before = State.progressForDay(schedule, state, day.date);
  assert.deepEqual(before.tasks.filter(t => t.completed).map(t => t.id), ["d01-cn1", "d01-mg-cls", "d01-ddl"]);
  assert.equal(before.coreDoneHours, before.coreTotalHours);
  assert.equal(Object.keys(state.completed).length, 0);
  state = State.toggleCompletion(state, "d01-cn1", false);
  assert.equal(State.progressForDay(schedule, state, day.date).doneCount, 2);
  for (const id of ["d01-cn1", "d01-ddl"]) state = State.postponeTask(state, id, day.date);
  assert.deepEqual(State.getTasksForDate(schedule, state, next.date).map(t => t.completed), [false, true]);
  state = State.toggleCompletion(state, "d01-cn1");
  assert.equal(State.progressForDay(schedule, state, next.date).doneCount, 2);

  // Two-argument unseeded toggle on a defaultCompleted task flips true -> false -> true
  let twoArg = State.toggleCompletion(State.blankState(), "d01-cn1");
  assert.equal(State.getTasksForDate(schedule, twoArg, day.date).find(t => t.id === "d01-cn1").completed, false);
  assert.equal(State.progressForDay(schedule, twoArg, day.date).doneCount, 2);
  twoArg = State.toggleCompletion(twoArg, "d01-cn1");
  assert.equal(State.getTasksForDate(schedule, twoArg, day.date).find(t => t.id === "d01-cn1").completed, true);
  assert.equal(State.progressForDay(schedule, twoArg, day.date).doneCount, 3);
});

test("cross-device merge preserves newer uncheck and undone postponement", () => {
  const [day, next] = schedule.days;
  const oldChecked = State.toggleCompletion(State.blankState(), "d01-cn1", true);
  const newUnchecked = State.toggleCompletion(oldChecked, "d01-cn1", false);
  const mergeLR = State.mergeStates(oldChecked, newUnchecked);
  const mergeRL = State.mergeStates(newUnchecked, oldChecked);
  assert.deepEqual(mergeLR, mergeRL);
  assert.equal(mergeLR.completed["d01-cn1"], false);
  assert.equal(State.getTasksForDate(schedule, mergeLR, day.date).find(t => t.id === "d01-cn1").completed, false);

  // Undoing a postponement must not be resurrected by an older postponed state
  const oldPostponed = State.postponeTask(State.blankState(), "d01-cn1", day.date);
  const newUndone = State.undoPostpone(oldPostponed, "d01-cn1");
  const undoLR = State.mergeStates(oldPostponed, newUndone);
  const undoRL = State.mergeStates(newUndone, oldPostponed);
  assert.deepEqual(undoLR, undoRL);
  assert.equal(State.getTasksForDate(schedule, undoLR, day.date).some(t => t.id === "d01-cn1"), true);
  assert.equal(State.getTasksForDate(schedule, undoLR, next.date).some(t => t.id === "d01-cn1"), false);

  // Legacy pre-upgrade archive: Device A unchecks & undoes postpone on d01-cn1,
  // while Device B (either upgraded or old-format) ONLY touches another task d01-cn2 later.
  const legacyBase = {
    version: 1,
    completed: { "d01-cn1": true },
    postponed: { "d01-cn1": next.date },
    updatedAt: "2026-12-31T00:00:00.000Z",
  };
  let devA = State.toggleCompletion(legacyBase, "d01-cn1", false);
  devA = State.undoPostpone(devA, "d01-cn1");
  const devBUpgraded = State.toggleCompletion(legacyBase, "d01-cn2", true);
  const devBLegacy = {
    version: 1,
    completed: { "d01-cn1": true, "d01-cn2": true },
    postponed: { "d01-cn1": next.date },
    updatedAt: "2099-01-01T00:00:00.000Z",
  };
  for (const devB of [devBUpgraded, devBLegacy]) {
    const ab = State.mergeStates(devA, devB);
    const ba = State.mergeStates(devB, devA);
    assert.deepEqual(ab, ba);
    assert.equal(ab.completed["d01-cn1"], false);
    assert.equal(ab.completed["d01-cn2"], true);
    assert.equal(State.getTasksForDate(schedule, ab, day.date).find(t => t.id === "d01-cn1")?.completed, false);
    assert.equal(State.getTasksForDate(schedule, ab, next.date).some(t => t.id === "d01-cn1"), false);
  }

  // Same instant expressed in different ISO timezone offsets must merge identically regardless of which side uses +08:00 vs Z
  const instantPlus8 = "2026-12-31T08:00:00.000+08:00";
  const instantUtc = "2026-12-31T00:00:00.000Z";
  const makePair = (tsA, tsB) => State.mergeStates(
    {
      version: 1,
      completed: { "d01-cn1": false },
      completedMeta: { "d01-cn1": { value: false, updatedAt: tsA } },
      scheduleOverrides: { "d01-cn1": { mode: "none", updatedAt: tsA } },
      updatedAt: tsA,
    },
    {
      version: 1,
      completed: { "d01-cn1": true },
      completedMeta: { "d01-cn1": { value: true, updatedAt: tsB } },
      postponed: { "d01-cn1": next.date },
      scheduleOverrides: { "d01-cn1": { mode: "postponed", date: next.date, updatedAt: tsB } },
      updatedAt: tsB,
    },
  );
  assert.deepEqual(makePair(instantPlus8, instantUtc), makePair(instantUtc, instantPlus8));

  // Top-level updatedAt must compare actual instant, not raw string order
  const earlierPlus8 = { version: 1, updatedAt: "2026-12-31T07:59:59.999+08:00" };
  const laterUtc = { version: 1, updatedAt: "2026-12-31T00:00:00.000Z" };
  assert.equal(State.mergeStates(earlierPlus8, laterUtc).updatedAt, "2026-12-31T00:00:00.000Z");
  assert.equal(State.mergeStates(laterUtc, earlierPlus8).updatedAt, "2026-12-31T00:00:00.000Z");
});

test("finite order is scoped to slot and falls back to time and id", () => {
  const date = "2027-01-07";
  const tasks = [
    ["z", 2], ["b", 1], ["a", 1], ["c", undefined, "08:00"], ["d", "0", "07:00"],
    ["first", 99, "09:00", "morning"],
  ].map(([id, order, time = "选刷", slot = "evening"]) => ({ id, order, time, slot, tier: "extra" }));
  const state = State.blankState();
  const ids = State.getTasksForDate({ days: [{date, tasks}] }, state, date).map(t => t.id);
  assert.deepEqual(ids, ["first", "a", "b", "z", "d", "c"]);
  const progress = State.progressForDay(schedule, state, date);
  assert.deepEqual(progress.tasks.filter(t => t.tier === "extra").map(t => t.id),
    ["d11-os-warm2", "d12-py-warm", "d10-toc6", "d08-os8", "d10-cn6-408"]);
  assert.equal(progress.allPlannedHours, progress.totalHours);
  assert.ok(Math.abs(progress.totalHours - progress.coreTotalHours - progress.extraTotalHours) < 1e-8);
});

test("January core schedule respects exam days, revision windows and clock coverage", () => {
  const mins = (value) => {
    assert.match(value, /^(?:[01]\d|2[0-3]):[0-5][05]$/);
    const [h, m] = value.split(":").map(Number);
    return 60 * h + m;
  };
  const slices = [];
  const beforeExam = new Set([7, 8, 10, 11, 14]);
  for (const day of schedule.days.slice(6)) {
    const n = Number(day.date.slice(-2));
    const core = day.tasks.filter(t => t.tier === "core");
    const limit = n <= 7 ? 142 : 136;
    const total = core.reduce((sum, t) => sum + Math.round(t.hours * 10), 0);
    assert.ok(total <= limit, day.date);
    if (n === 2) {
      assert.equal(core[0].id, "d01-os1");
      assert.equal(core[0].time, "10:35-12:35");
    }
    if (n === 12) assert.equal(total, 118);
    if (n === 13) assert.ok(total >= 135);
    if (n === 14) assert.equal(total, 121);
    if (n === 15) assert.equal(total, 48);
    if (n === 12 || n === 13) assert.equal(core.length, day.tasks.length);
    let end = 0;
    for (const task of day.tasks) {
      assert.ok(task.hours <= (n === 13 ? 3.8 : 4), task.id);
      if (task.tier === "extra" && task.time === "选刷") {
        for (const step of task.subtasks) assert.doesNotMatch(step.time, /\d+:\d+/, step.id);
        continue;
      }
      const [start, stop] = task.time.split("-").map(mins);
      assert.ok(Math.abs((stop - start) / 60 - task.hours) <= 0.09, task.id);
      let cursor = start;
      for (const step of task.subtasks) {
        const [a, b] = step.time.split("-").map(mins);
        assert.equal(a, cursor, step.id);
        assert.ok(b > a, step.id);
        cursor = b;
      }
      assert.equal(cursor, stop, task.id);
      if (task.tier === "extra") continue;
      assert.ok(start >= end, task.id);
      end = stop;
      if (task.subject === "mg" && task.tag !== "正式考试") {
        slices.push(task);
      }
    }
    assert.ok(end <= mins(beforeExam.has(n) ? "22:55" : "23:20"), day.date);
    if (n === 12) assert.ok(end <= mins("22:45"));
    if (n === 13) {
      assert.equal(core[0].id, "d17-os-launch");
      assert.ok(end <= mins("23:15"));
    }
    if (n === 14) assert.equal(core[0].time, "08:00-11:30");
    if (n === 15) assert.equal(core[0].time, "08:00-10:00");
    if (n === 8) assert.ok(mins(core[0].time.split("-")[0]) >= mins("07:00"));
    if (n === 9) assert.deepEqual(core.filter(t => t.slot === "morning").map(t => t.id),
      ["d14-mg-pre", "d14-mg-pre2"]);
  }
  assert.equal(slices.length, 18);
  assert.equal(slices.reduce((sum, t) => sum + Math.round(t.hours * 10), 0), 207);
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
  const id = "d01-cn2";
  const official = "2027-01-01";
  const find = (state, date) => State.getTasksForDate(schedule, state, date).find((t) => t.id === id);
  const day = schedule.days.find((d) => d.date === official);
  assert.ok(day.tasks.some((t) => t.id === id));

  // Old devices may still hold the previous official date or an earlier postponement.
  let state = State.blankState();
  for (const target of ["2026-12-28", "2026-12-29", "2026-12-31", official]) {
    state.postponed[id] = target;
    if (target !== official) assert.equal(find(state, target), undefined);
    assert.equal(find(state, official).postponed, false);
  }

  state = State.postponeTask(state, id, official);
  assert.equal(find(state, official), undefined);
  const next = find(state, "2027-01-02");
  assert.equal(next.postponed, true);
  assert.equal(next.postponedFrom, official);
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
  assert.throws(
    () => State.importState(JSON.stringify({
      version: 1,
      completedMeta: { "d01-cn1": { value: "false", updatedAt: "2026-12-31T00:00:00.000Z" } },
    })),
    /布尔值/,
  );
  for (const badTs of ["zzz", "2026-02-30T00:00:00Z", "9999", "12/31/2099", "2026-12-31T00:00:00", null]) {
    assert.throws(
      () => State.importState(JSON.stringify({
        version: 1,
        completedMeta: { "d01-cn1": { value: false, updatedAt: badTs } },
      })),
      /updatedAt 格式无效/,
    );
    assert.throws(
      () => State.importState(JSON.stringify({
        version: 1,
        scheduleOverrides: { "d01-cn1": { mode: "none", updatedAt: badTs } },
      })),
      /updatedAt 格式无效/,
    );
  }
  assert.throws(
    () => State.importState(JSON.stringify({
      version: 1,
      completedMeta: { "d01-cn1": { value: false, implicitToggle: "yes", updatedAt: "2026-12-31T00:00:00.000Z" } },
    })),
    /implicitToggle 格式无效/,
  );
  assert.throws(
    () => State.importState(JSON.stringify({
      version: 1,
      completedMeta: { "d01-cn1": { value: false, implicitToggle: null, updatedAt: "2026-12-31T00:00:00.000Z" } },
    })),
    /implicitToggle 格式无效/,
  );
  assert.throws(
    () => State.importState(JSON.stringify({ version: 1, updatedAt: "2026-02-30T00:00:00Z" })),
    /updatedAt 格式无效/,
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
