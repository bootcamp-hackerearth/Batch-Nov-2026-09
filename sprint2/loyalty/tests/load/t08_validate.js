import http from 'k6/http';
import { check } from 'k6';

export const options = {
  scenarios: {
    validate: {
      executor: 'constant-arrival-rate',
      rate: 200, timeUnit: '1s', duration: '5m',
      preAllocatedVUs: 100, maxVUs: 400,
    },
  },
  thresholds: {
    http_req_duration: ['p(95)<300'],      // the T-08 pass condition
    http_req_failed: ['rate<0.01'],
  },
};

const BASE = __ENV.BASE_URL || 'http://127.0.0.1:5000';
const MEMBER = __ENV.MEMBER_ID || '22222222-2222-2222-2222-222222222222';

export default function () {
  const res = http.post(
    `${BASE}/api/v1/coupons/validate`,
    JSON.stringify({
      code: 'LOAD10', member_id: MEMBER, basket_total_inr: 1000,
      items: [{ sku_id: 'SKU-1', qty: 2, unit_price: 500 }], other_coupons: [],
    }),
    { headers: { 'Content-Type': 'application/json' } },
  );
  check(res, {
    'status is 200': (r) => r.status === 200,
    'coupon is valid': (r) => r.json('valid') === true,
  });
}