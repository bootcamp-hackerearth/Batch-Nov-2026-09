import http from 'k6/http';
import { check } from 'k6';

// Read the test request and expected response
const testData = JSON.parse(open('./coupon_test_data.json'));

// Select smoke test or full performance test
const smokeTest = __ENV.SMOKE === '1';

const requestRate = smokeTest ? 5 : Number(__ENV.RATE || 200);

const durationSeconds = smokeTest
    ? 10
    : Number(__ENV.SECONDS || 300);

const duration = `${durationSeconds}s`;

const expectedRequests = requestRate * durationSeconds;

// Configure the performance test
export const options = {

    scenarios: {
        coupon_validation: {
            executor: 'constant-arrival-rate',

            rate: requestRate,

            timeUnit: '1s',

            duration: duration,

            preAllocatedVUs: smokeTest ? 5 : 100,

            maxVUs: smokeTest ? 10 : 300
        }
    },

    thresholds: {

        http_req_duration: ['p(95)<300'],

        http_req_failed: ['rate==0'],

        checks: ['rate==1'],

        dropped_iterations: ['count==0'],

        iterations: [`count>=${expectedRequests}`]
    }
};

// Execute one coupon validation request
export default function () {

    const url =
        'http://127.0.0.1:5000/api/v1/coupons/validate';

    const payload = JSON.stringify(testData.payload);

    const params = {
        headers: {
            'Content-Type': 'application/json'
        },
        redirects: 0
    };

    // Send POST request
    const response = http.post(url, payload, params);

    let body = null;

    try {
        body = response.json();
    } catch (error) {
        body = null;
    }

    // Verify the response
    check(response, {

        'HTTP status is 200': (r) =>
            r.status === 200,

        'Response contains expected values': () =>
            body !== null &&
            Object.entries(testData.expected_response)
                .every(([key, value]) =>
                    JSON.stringify(body[key]) ===
                    JSON.stringify(value)
                )
    });
}