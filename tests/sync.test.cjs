const test = require("node:test");
const assert = require("node:assert/strict");
const path = require("node:path");
const Sync = require(path.join(__dirname, "..", "app", "js", "sync.js"));

function response(status, payload) {
  return {
    status,
    ok: status >= 200 && status < 300,
    async json() { return payload; },
  };
}

test("private repository and format are enforced", async () => {
  const calls = [];
  const fetcher = async (url, init) => {
    calls.push({ url, init });
    if (url.endsWith("/repos/acme/secure")) return response(200, { private: false, archived: false });
    return response(404, {});
  };
  const engine = Sync.create({ fetcher, token: "token", repository: "acme/secure", read: () => ({}) });
  await assert.rejects(engine.sync(), /私有仓库/);
  assert.equal(calls.length, 1);
});

test("archived repository is rejected before contents access", async () => {
  const fetcher = async () => response(200, { private: true, archived: true });
  const engine = Sync.create({ fetcher, token: "token", repository: "acme/archive", read: () => ({}) });
  await assert.rejects(engine.sync(), /未归档/);
});

test("missing token is guarded", async () => {
  const engine = Sync.create({ fetcher: async () => response(200, {}), token: () => "", repository: "acme/secure" });
  await assert.rejects(engine.sync(), /请先连接/);
});

test("409 conflict retries and uploads merged state", async () => {
  let contentReads = 0;
  let putAttempts = 0;
  let local = { version: 1, completed: { local: true } };
  const remoteState = { version: 1, completed: { remote: true } };
  const fetcher = async (url, init = {}) => {
    if (url.endsWith("/repos/acme/secure")) return response(200, { private: true, archived: false });
    if (init.method === "PUT") {
      putAttempts += 1;
      if (putAttempts === 1) return response(409, {});
      return response(200, { content: "" });
    }
    contentReads += 1;
    if (contentReads === 1) return response(200, {
      encoding: "base64",
      content: Sync.encode({ format: Sync.FORMAT, state: remoteState }),
      sha: "sha-1",
    });
    return response(200, {
      encoding: "base64",
      content: Sync.encode({ format: Sync.FORMAT, state: remoteState }),
      sha: "sha-2",
    });
  };
  const engine = Sync.create({
    fetcher,
    token: "token",
    repository: "acme/secure",
    read: () => local,
    apply: (next) => { local = next; },
    validate: (value) => value,
    merge: (left, right) => ({ ...right, ...left, completed: { ...right.completed, ...left.completed } }),
  });
  await engine.sync();
  assert.equal(putAttempts, 2);
  assert.equal(local.completed.remote, true);
});

test("stable encode/decode roundtrip is deterministic", () => {
  const value = { z: 1, a: { y: true, x: "中文" }, list: [3, 2, 1] };
  const encodedOne = Sync.encode(value);
  const encodedTwo = Sync.encode({ list: [3, 2, 1], a: { x: "中文", y: true }, z: 1 });
  assert.equal(encodedOne, encodedTwo);
  assert.deepEqual(Sync.decode(encodedOne), value);
});
