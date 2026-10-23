import { test } from 'node:test';
import assert from 'node:assert/strict';
import { chuSoGiay } from '../so-giay.js';

test('số giây chờ chốt câu: tròn thì số nguyên, không tròn thì 1 chữ số thập phân dấu phẩy', () => {
  assert.equal(chuSoGiay(1500), '1,5');
  assert.equal(chuSoGiay(2000), '2');
  assert.equal(chuSoGiay(5000), '5');
  assert.equal(chuSoGiay(700), '0,7');
  assert.equal(chuSoGiay(12000), '12');
});
