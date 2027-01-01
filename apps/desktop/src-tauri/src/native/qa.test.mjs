import { readFileSync } from "node:fs";
import { runInNewContext } from "node:vm";
import { test } from "node:test";
import assert from "node:assert/strict";

const source = readFileSync(new URL("./qa.js", import.meta.url), "utf8");
const helper = source.slice(0, source.indexOf("// Debug-only"));
const checkWidgetControls = runInNewContext(`${helper}\ncheckWidgetControls`);
const check = (condition, name, expected, obtained) => {
  if (!condition) throw new Error(`${name}: expected ${expected}, obtained ${obtained}`);
};

test("widget refusal oracle rejects each enabled or missing control", () => {
  checkWidgetControls({ disabled: true }, { disabled: true }, check);
  assert.throws(() => checkWidgetControls({ disabled: false }, { disabled: true }, check), /widget deletion/);
  assert.throws(() => checkWidgetControls({ disabled: true }, { disabled: false }, check), /widget duplication/);
  assert.throws(() => checkWidgetControls(null, { disabled: true }, check), /widget controls/);
});
