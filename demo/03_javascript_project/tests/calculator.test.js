import assert from 'node:assert/strict';
import test from 'node:test';
import { multiply } from '../calculator.js';

test('multiply works', () => {
  assert.equal(multiply(3, 4), 12);
});
