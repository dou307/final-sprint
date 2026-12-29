const test = require("node:test");
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");

const State = require(path.join(__dirname, "..", "app", "js", "state.js"));
const ICS = require(path.join(__dirname, "..", "app", "js", "ics.js"));

const schedule = JSON.parse(fs.readFileSync(path.join(__dirname, "..", "data", "schedule.json"), "utf8"));
const staticIcs = fs.readFileSync(path.join(__dirname, "..", "data", "finals-2026-public.ics"), "utf8");

function parseEvents(icsText) {
  const unfolded = icsText.replace(/\r\n /g, "");
  const blocks = unfolded.split("BEGIN:VEVENT").slice(1).map((part) => part.split("END:VEVENT")[0]);
  return blocks.map((block) => {
    const get = (key) => {
      const m = block.match(new RegExp(`^${key}(?:;[^:]*)?:(.*)$`, "m"));
      return m ? m[1].trim() : "";
    };
    const triggerMatch = block.match(/^TRIGGER:([^\r\n]+)$/m);
    return {
      uid: get("UID"),
      dtstart: get("DTSTART"),
      dtend: get("DTEND"),
      summary: get("SUMMARY"),
      location: get("LOCATION"),
      trigger: triggerMatch ? triggerMatch[1].trim() : "",
    };
  });
}

test("dynamic public ICS matches static public ICS in UIDs, event count, alarms, CRLF, and zero LOCATION", () => {
  const dynamicIcs = ICS.generate(schedule, State.blankState(), {
    tasksForDate: State.getTasksForDate,
    privateExams: {},
  });

  // RFC 5545 CRLF-only and ends with CRLF
  assert.ok(dynamicIcs.endsWith("\r\n"));
  assert.equal(dynamicIcs.replace(/\r\n/g, "").includes("\n"), false);
  assert.equal(dynamicIcs.replace(/\r\n/g, "").includes("\r"), false);
  assert.equal(dynamicIcs.includes("\nLOCATION:"), false);

  const staticEvents = parseEvents(staticIcs);
  const dynamicEvents = parseEvents(dynamicIcs);
  assert.equal(dynamicEvents.length, staticEvents.length);

  const staticByUid = new Map(staticEvents.map((ev) => [ev.uid, ev]));
  const dynamicByUid = new Map(dynamicEvents.map((ev) => [ev.uid, ev]));
  assert.deepEqual([...dynamicByUid.keys()].sort(), [...staticByUid.keys()].sort());

  for (const [uid, sev] of staticByUid.entries()) {
    const dev = dynamicByUid.get(uid);
    assert.ok(dev, `missing UID ${uid}`);
    assert.equal(dev.trigger, sev.trigger, `alarm trigger mismatch for ${uid}`);
    assert.equal(dev.location, "", `public dynamic ICS must not emit LOCATION for ${uid}`);
    assert.equal(dev.summary, sev.summary, `summary mismatch for ${uid}`);
  }
});

test("dynamic ICS excludes tier=extra tasks from rhythm kickoffs and handles midnight wrap", () => {
  const customSchedule = {
    subjects: [
      { id: "cv", name: "测试科", credits: 2.0, examDate: "2027-01-08", examTime: "23:30-00:30", format: "闭卷" },
    ],
    milestones: [
      { id: "ms-exam-cv", date: "2027-01-08", time: "23:30", subject: "cv", type: "exam", title: "测试考试" },
    ],
    days: [
      {
        date: "2027-01-08",
        tasks: [
          { id: "only-extra", subject: "cv", slot: "evening", time: "选刷", hours: 2.0, title: "仅选刷任务", tier: "extra" },
        ],
      },
    ],
  };

  const out = ICS.generate(customSchedule, State.blankState(), { tasksForDate: State.getTasksForDate });
  const events = parseEvents(out);
  const exam = events.find((ev) => ev.uid === "exam-cv@final-sprint");
  assert.ok(exam, "expected exam-cv event");
  // 2027-01-08 23:30 +08:00 = 20270108T153000Z; 2027-01-09 00:30 +08:00 = 20270108T163000Z
  assert.equal(exam.dtstart, "20270108T153000Z");
  assert.equal(exam.dtend, "20270108T163000Z");
  // Evening slot only had tier=extra task, so no rhythm-2027-01-08-evening event should be emitted
  assert.equal(events.some((ev) => ev.uid === "rhythm-2027-01-08-evening@final-sprint"), false);
});
