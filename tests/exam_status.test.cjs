const test = require("node:test");
const assert = require("node:assert/strict");
const path = require("node:path");

const State = require(path.join(__dirname, "..", "app", "js", "state.js"));

test("getExamStatus distinguishes upcoming, same-day before start, live, and finished in Asia/Shanghai", () => {
  // Upcoming: 2026-12-30 21:00+08:00 vs 2027-01-08 14:00-16:00 -> D-9
  const upcoming = State.getExamStatus("2027-01-08", "14:00-16:00", new Date("2026-12-30T21:00:00+08:00"));
  assert.equal(upcoming.state, "upcoming");
  assert.equal(upcoming.label, "D-9");
  assert.equal(upcoming.finished, false);

  // Same day before start: 2027-01-12 06:30+08:00 vs 08:00-10:00 -> 1h30m后
  const todayBefore = State.getExamStatus("2027-01-12", "08:00-10:00", new Date("2027-01-12T06:30:00+08:00"));
  assert.equal(todayBefore.state, "today");
  assert.equal(todayBefore.label, "1h30m后");
  assert.equal(todayBefore.finished, false);

  // Live during exam: 2027-01-12 09:00+08:00 vs 08:00-10:00 -> 考试中·10:00止
  const live = State.getExamStatus("2027-01-12", "08:00-10:00", new Date("2027-01-12T09:00:00+08:00"));
  assert.equal(live.state, "live");
  assert.equal(live.label, "考试中·10:00止");
  assert.equal(live.finished, false);

  // Finished same day: 2027-01-12 10:05+08:00 vs 08:00-10:00 -> 已结束 (never D-0!)
  const done = State.getExamStatus("2027-01-12", "08:00-10:00", new Date("2027-01-12T10:05:00+08:00"));
  assert.equal(done.state, "done");
  assert.equal(done.label, "已结束");
  assert.equal(done.finished, true);

  // Same-day sorting puts TOC (08:00) before Python (15:30)
  const py = State.getExamStatus("2027-01-12", "15:30-17:30", new Date("2027-01-12T10:05:00+08:00"));
  assert.ok(done.sortKey < py.sortKey);
  assert.equal(py.state, "today");
  assert.equal(py.finished, false);
});
